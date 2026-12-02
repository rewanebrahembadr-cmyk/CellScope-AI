"""Verify the original advanced archive and produce a private metadata-only catalog artifact."""

import argparse
import hashlib
import io
import json
import os
import re
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from research import Artifact

MODELS = {"gnn": "GNN", "gated_fusion": "Adaptive gated fusion"}
LINEAR = {
    "atom": (64, 7), "morph.0": (128, 384), "morph.3": (64, 128),
    "fp.0": (128, 2048), "fp.3": (64, 128), "gene.0": (128, 384),
    "gene.2": (64, 128), "gate": (3, 192),
    **{f"msg.{index}": (64, 67) for index in range(3)},
    **{f"up.{index}": (64, 128) for index in range(3)},
}
SHAPES = {"norm.weight": (64,), "norm.bias": (64,)}
for name, (output, inputs) in LINEAR.items():
    SHAPES[f"{name}.weight"] = (output, inputs)
    SHAPES[f"{name}.bias"] = (output,)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verified_entries(archive):
    manifest_path = "MANIFEST_SHA256.json"
    with ZipFile(archive) as zip_file:
        names = zip_file.namelist()
        if len(set(names)) != len(names) or sum(item.file_size for item in zip_file.infolist()) > 30_000_000:
            raise ValueError("Duplicate ZIP members or archive exceeds size budget.")
        manifest = json.loads(zip_file.read(manifest_path))["entries"]
        expected = {"README_INTERNAL.md", "RUN_EVIDENCE.json", "advanced_validation.json"} | {
            f"checkpoints/{model}-{seed}.npz" for model in MODELS for seed in range(3)
        }
        if set(manifest) != expected or set(names) != expected | {manifest_path}:
            raise ValueError("Archive entries do not match the expected manifest.")
        entries = {}
        for name, record in manifest.items():
            data = zip_file.read(name)
            if len(data) != record["size_bytes"] or digest(data) != record["sha256"]:
                raise ValueError(f"Archive integrity check failed for {name}.")
            entries[name] = data
    return entries


def validate_checkpoint(data, sample):
    with ZipFile(io.BytesIO(data)) as zip_file:
        names = zip_file.namelist()
        expected = {f"{key}.npy" for key in SHAPES}
        if len(names) != len(expected) or set(names) != expected or sum(
            entry.file_size for entry in zip_file.infolist()
        ) > 3_000_000:
            raise ValueError(f"Invalid NPZ entries for {sample}.")
    with np.load(io.BytesIO(data), allow_pickle=False) as checkpoint:
        for key, shape in SHAPES.items():
            arr = checkpoint[key]
            if arr.dtype != np.float32 or arr.shape != shape or not np.isfinite(arr).all():
                raise ValueError(f"Unexpected tensor dtype, shape or numeric values in {sample}: {key}.")


def build(archive, frozen_summary):
    files = verified_entries(archive)
    evidence = json.loads(files["RUN_EVIDENCE.json"])
    validation = json.loads(files["advanced_validation.json"])
    revision = validation["revision"]
    for name in ("data_splits_sha256", "package_manifest_sha256", "source_version"):
        if evidence[name] != revision[name]:
            raise ValueError(f"Run evidence and validation report disagree on {name}.")
    if evidence["data_splits_sha256"] != frozen_summary["split_sha256"] or evidence["source_version"] != frozen_summary["source_version"]:
        raise ValueError("Archive does not match the platform's frozen validation cohort.")
    if not re.fullmatch(r"[0-9]+", evidence["original_mlflow_experiment_id"]):
        raise ValueError("Invalid supplied experiment identifier.")
    records, seen, scores = [], set(), {model: [] for model in MODELS}
    expected = {f"{model}-{seed}" for model in MODELS for seed in range(3)}
    for sample in evidence["run_records"]:
        name = sample["run_name"]
        run_id = sample["original_mlflow_run_id"]
        if name not in expected or not re.fullmatch(r"[0-9a-f]{32}", run_id) or run_id in seen:
            raise ValueError("Unexpected or duplicate model/seed or run reference.")
        expected.remove(name)
        seen.add(run_id)
        model, seed = name.rsplit("-", 1)
        file = f"{name}.npz"
        checkpoint = files[f"checkpoints/{file}"]
        hash_value = digest(checkpoint)
        source = f"CellScope_AI_Final_Verification/{frozen_summary['run']}/{file}"
        if (sample["checkpoint_filename"] != file or sample["checkpoint_source"] != source
                or sample["checkpoint_sha256"] != hash_value or sample["checkpoint_bytes"] != len(checkpoint)
                or sample["checkpoint_array_count"] != len(SHAPES)):
            raise ValueError(f"Checkpoint metadata mismatch for {name}.")
        validate_checkpoint(checkpoint, name)
        metric, epoch = sample["logged_validation_ap"], sample["recorded_best_epoch"]
        if sample["log_metric_name"] != "validation_ap" or not 0 <= metric <= 1 or type(epoch) is not int or epoch <= 0:
            raise ValueError(f"Invalid logged metric or epoch for {name}.")
        scores[model].append(metric)
        records.append({
            "id": run_id, "mlflow_run_id": run_id, "model": MODELS[model] + f" · seed {seed}",
            "purpose": "Historical IC50 validation; no advanced test evaluation",
            "source_kind": "checkpoint_archive", "mlflow_experiment_id": evidence["original_mlflow_experiment_id"],
            "split_revision": evidence["data_splits_sha256"], "dataset_revision": evidence["source_version"],
            "logged_metrics": {"validation_ap": metric},
            "parameters": {"recorded_best_epoch": str(epoch), **{
                f"summary_{key}": str(value) for key, value in validation["models"][model]["config"].items()
            }},
            "artifact_paths": [source], "checkpoint_sha256": {source: hash_value},
        })
    if expected:
        raise ValueError("The original six runs are required.")
    for model, values in scores.items():
        result = validation["models"][model]
        platform_result = next(row for row in frozen_summary["models"] if row["id"] == model)
        if (result["n_compounds"] != frozen_summary["n"] or result["n_seeds"] != 3
                or not np.allclose([np.mean(values), np.std(values), result["macro_ap"]],
                                   [result["macro_ap"], result["macro_ap_seed_std"], platform_result["ap"]],
                                   atol=1e-12, rtol=0)):
            raise ValueError(f"Logged AP values do not reproduce the recorded seed aggregates for {model}.")
    hashes = {name: digest(files[name]) for name in ("RUN_EVIDENCE.json", "advanced_validation.json")}
    return Artifact(id="advanced-original-evidence", revision=hashes["RUN_EVIDENCE.json"][:16],
                    validation_status="schema_validated", source="Manifest-verified original advanced checkpoint archive",
                    source_files=hashes, runs=records)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    summary = json.loads((Path(__file__).parents[1] / "research" / "advanced_validation_summary.json").read_text())
    artifact = build(args.archive, summary)
    with os.fdopen(os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as stream:
        stream.write(artifact.model_dump_json())
    print(f"Verified 9 manifest entries and {len(artifact.runs)} original checkpoint references.")


if __name__ == "__main__":
    main()
