"""Build a private Experiment History import from an authorized local MLflow file store."""

import argparse
import hashlib
import json
import os
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit


def build(store, run_id):
    from mlflow import MlflowClient

    if not re.fullmatch(r"[a-f0-9]{32}", run_id):
        raise ValueError("Use an actual MLflow run ID.")
    run = MlflowClient(tracking_uri=store.resolve().as_uri()).get_run(run_id)
    uri = urlsplit(run.info.artifact_uri)
    root = Path(unquote(uri.path))
    if uri.scheme != "file" or uri.netloc:
        raise ValueError("This importer accepts local MLflow artifact stores.")
    if not root.resolve().is_relative_to(store.resolve()) or not root.is_dir():
        root = store / run.info.experiment_id / run_id / "artifacts"
    if not root.resolve().is_relative_to(store.resolve()) or not root.is_dir():
        raise ValueError("The local artifact directory is missing from the authorized store.")
    tags = run.data.tags
    params = run.data.params
    split_candidates = (
        tags.get("split_sha256"),
        tags.get("split_data_splits_sha256"),
        params.get("split_sha256"),
        params.get("data_splits_sha256"),
    )
    valid_splits = {value for value in split_candidates if value and re.fullmatch(r"[a-f0-9]{64}", value)}
    if len(valid_splits) != 1:
        raise ValueError("The MLflow run must contain exactly one consistent frozen split SHA-256 in tags or parameters.")
    split = valid_splits.pop()
    paths, checkpoints = [], {}
    for path in sorted(root.rglob("*")):
        if path.is_symlink() or not path.is_file():
            continue
        name = path.relative_to(root).as_posix()
        paths.append(name)
        if path.suffix.lower() in {".npz", ".pt", ".pth", ".ckpt", ".safetensors", ".onnx"}:
            with path.open("rb") as file:
                checkpoints[name] = hashlib.file_digest(file, "sha256").hexdigest()
    if len(paths) > 40:
        raise ValueError("The run exceeds the supported artifact inventory size.")
    record = {"id": run_id, "model": tags.get("model", run.info.run_name or run_id),
              "purpose": "Original MLflow record · " + run.info.status,
              "split_revision": split, "dataset_revision": tags.get("dataset_revision") or tags.get("split_source_version"),
              "mlflow_run_id": run_id, "parameters": run.data.params, "logged_metrics": run.data.metrics,
              "artifact_paths": paths, "checkpoint_sha256": checkpoints}
    digest = hashlib.sha256(json.dumps(record, sort_keys=True, allow_nan=False).encode()).hexdigest()
    return {"id": "mlflow-" + run_id, "revision": digest[:16], "source": "Authorized MLflow file-store export",
            "validation_status": "schema_validated", "source_files": {"mlflow_run_record": digest}, "runs": [record]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("store", type=Path)
    parser.add_argument("run_id")
    parser.add_argument("output", type=Path)
    options = parser.parse_args()
    payload = build(options.store, options.run_id)
    with os.fdopen(os.open(options.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as stream:
        json.dump(payload, stream, allow_nan=False)


if __name__ == "__main__":
    main()
