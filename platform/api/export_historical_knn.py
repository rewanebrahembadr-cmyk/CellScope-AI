"""Replay the manifest-verified internal Member 04 archive without executing its notebook."""

import argparse
import hashlib
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np
import pandas as pd
from chemical_knn import historical_tanimoto, validate_arrays
from research import Artifact


def unpack_verified(archive, root):
    with ZipFile(archive) as bundle:
        manifest = json.loads(bundle.read("SHA256_MANIFEST.json"))
        names = bundle.namelist()
        if len(names) != len(set(names)) or set(names) != set(manifest) | {"README_INTERNAL.md", "SHA256_MANIFEST.json"}:
            raise ValueError("Unexpected or duplicate ZIP entries.")
        if sum(item.file_size for item in bundle.infolist()) > 32_000_000:
            raise ValueError("Archive size exceeds the replay budget.")
        for name, declaration in manifest.items():
            path = root / name
            if not path.resolve().is_relative_to(root.resolve()):
                raise ValueError("Unsafe archive path.")
            data = bundle.read(name)
            if len(data) != declaration["size_bytes"] or hashlib.sha256(data).hexdigest() != declaration["sha256"]:
                raise ValueError(f"SHA-256 or size mismatch for {name}.")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
    return {name: value["sha256"] for name, value in manifest.items()}


def cohort(queries, annotations, genes, split):
    rows = queries.loc[queries.split.eq(split)]
    grouped = rows.groupby("structural_group", sort=True)
    ids = grouped.size().index
    fingerprints = pd.DataFrame(np.stack(rows.morgan_2048), index=rows.structural_group).groupby(level=0).mean().reindex(ids)
    measurements = annotations.loc[annotations.split.eq(split) &
                                   annotations.structural_group.isin(ids) &
                                   annotations.reported_gene.isin(genes)].copy()
    nm = pd.to_numeric(measurements.nM_value, errors="coerce")
    measurements["candidate"] = (measurements.measurement_type.str.strip().str.lower().eq("ic50")
                                 & nm.gt(0) & nm.le(1000)
                                 & pd.to_numeric(measurements.candidate_ic50_positive, errors="coerce").fillna(0).eq(1))
    labels = measurements.groupby(["structural_group", "reported_gene"]).candidate.agg(["any", "all"])
    index = pd.MultiIndex.from_product([ids, genes])
    positive = labels["all"].reindex(index, fill_value=False).to_numpy().reshape(len(ids), len(genes))
    ignored = (labels["any"] & ~labels["all"]).reindex(index, fill_value=False).to_numpy().reshape(positive.shape)
    eligible = np.isfinite(fingerprints).all(axis=1).to_numpy() & positive.any(1)
    selected = ids[eligible]
    structures = grouped.canonical_structure.first().loc[selected]
    return selected, structures, fingerprints.to_numpy()[eligible] > 0, positive[eligible], ignored[eligible]


def historical_metrics(scores, positive, ignored):
    masked = np.where(ignored, -np.inf, scores)
    order = np.lexsort((np.random.default_rng(0).random(masked.shape), -masked), axis=1)
    ranked = np.take_along_axis(positive, order, axis=1)
    denominator = positive.sum(1)
    cumulative = ranked.cumsum(1)
    metrics = {
        "macro_ap": ((cumulative / np.arange(1, masked.shape[1] + 1)) * ranked).sum(1) / denominator,
        "recall_at_5": cumulative[:, 4] / denominator,
        "recall_at_10": cumulative[:, 9] / denominator,
        "mrr": 1 / (ranked.argmax(1) + 1),
    }
    out = {"n_compounds": len(scores), "n_seeds": 1, "macro_ap_seed_std": 0.0}
    boot = np.random.default_rng(0).integers(0, len(scores), (2000, len(scores)))
    for name, values in metrics.items():
        out[name] = float(values.mean())
        out[f"{name}_ci_low"], out[f"{name}_ci_high"] = np.percentile(values[boot].mean(1), [2.5, 97.5]).tolist()
    return out, masked


def replay(root, fingerprints):
    checkpoint = "checkpoint/chem_knn_seed0.npz"
    scorer = "source/01_Modeling.ipynb"
    report = "replay/CellScope-KNN-Replay.json"
    split_file = "v03/data_splits.csv"
    label_file = "v03/mapped_interactions.parquet"
    saved_file = "original_results/test_top10_predictions_chem_knn.csv"
    archived = json.loads((root / report).read_text())
    run = json.loads((root / "original_results/run_manifest.json").read_text())
    if (archived["revision"] != run["split_revision"]
            or run["split_revision"]["data_splits_sha256"] != fingerprints[split_file]
            or run["selected"]["chem_knn"]["config"]["k"] != 10):
        raise ValueError("Saved run and split lineage disagree.")
    splits = pd.read_csv(root / split_file, dtype=str)[["well_id", "structural_group", "split"]]
    compounds = pd.read_parquet(root / "v03/processed_compounds.parquet")
    join_fields = ["well_id", "structural_group", "split"]
    if (splits.isna().any().any() or not splits.well_id.is_unique
            or splits.groupby("structural_group").split.nunique().ne(1).any()
            or not splits.astype("string").set_index("well_id").sort_index().equals(compounds[join_fields].astype("string").set_index("well_id").sort_index())):
        raise ValueError("Archived well-to-group splits do not match processed compounds.")
    chemistry = pd.read_parquet(root / "v03/molecular_features.parquet")
    queries = compounds.merge(chemistry[["canonical_structure", "morgan_2048"]], on="canonical_structure",
                              how="left", validate="many_to_one")
    # Missing chemistry is an exclusion, as in the original notebook.
    queries["morgan_2048"] = queries.morgan_2048.map(
        lambda row: row if isinstance(row, np.ndarray) else np.full(2048, np.nan))
    genes = sorted(pd.read_parquet(root / "v03/gene_reference_profiles.parquet")["reported_gene"])
    annotations = pd.read_parquet(root / label_file)
    with np.load(root / checkpoint, allow_pickle=False) as saved:
        bank, labels = saved["train_fingerprints"], saved["train_positives"]
    validate_arrays(bank, labels)
    train_ids, train_structures, train_fp, train_labels, _ = cohort(queries, annotations, genes, "train")
    if not np.array_equal(train_fp, bank) or not np.array_equal(train_labels, labels):
        raise ValueError("Archived training fingerprints or candidate label axes failed exact checkpoint parity.")

    query_records, catalog, metrics = {}, [], {}
    max_score_error = 0.0
    host_tie_order_differences = 0
    for split in ("validation", "test"):
        ids, structures, query_fp, positives, ignored = cohort(queries, annotations, genes, split)
        scores, _ = historical_tanimoto(query_fp, bank, labels)
        result, masked = historical_metrics(scores, positives, ignored)
        expected = archived["metrics"][split]
        if set(result) != set(expected) or any(not np.isclose(value, expected[key], atol=1e-12, rtol=0)
                                               for key, value in result.items()):
            raise ValueError(f"{split} metric or interval parity failed.")
        order = np.argsort(-masked, axis=1)[:, :10]
        if split == "test":
            predictions = pd.read_csv(root / saved_file, float_precision="round_trip")
            if (predictions.compound_group.tolist() != np.repeat(ids.to_numpy(), 10).tolist()
                    or predictions["rank"].tolist() != list(range(1, 11)) * len(ids)):
                raise ValueError("Saved test top-ten query identity or rank coverage failed.")
            gene_index = {gene: i for i, gene in enumerate(genes)}
            saved_order = np.array([gene_index[gene] for gene in predictions.gene]).reshape(-1, 10)
            ranked_scores = np.take_along_axis(masked, order, axis=1)
            saved_scores = np.take_along_axis(masked, saved_order, axis=1)
            if (any(len(set(row)) != 10 for row in saved_order)
                    or not np.isfinite(saved_scores).all()
                    or not np.allclose(saved_scores, ranked_scores, atol=1e-12, rtol=0)
                    or predictions.reviewed_candidate_positive.tolist() != np.take_along_axis(positives, saved_order, axis=1).ravel().tolist()):
                raise ValueError("Saved test order contains a non-tie rank mismatch, invalid target, or label mismatch.")
            max_score_error = float(np.max(np.abs(predictions.score.to_numpy() - saved_scores.ravel())))
            if max_score_error > 1e-12:
                raise ValueError("Saved test top-ten score parity failed.")
            host_tie_order_differences = int(np.count_nonzero(order != saved_order))
        metrics[split] = result
        for i, group in enumerate(ids):
            # API scoring uses the exact batch shape too, protecting ties from BLAS summation changes.
            key = group if len(group) <= 128 else "hist-" + hashlib.sha256(group.encode()).hexdigest()
            query_records[key] = {"fingerprint": np.packbits(query_fp[i]).tobytes().hex(),
                                    "ignored_columns": np.flatnonzero(ignored[i]).tolist(), "split": split, "ordinal": i,
                                    "archived_top10_columns": saved_order[i].tolist() if split == "test" else []}
            catalog.append({"id": key, "label": group, "smiles": structures.loc[group]})

    hashes = {"checkpoint": fingerprints[checkpoint], "scorer_source": fingerprints[scorer],
              "splits": fingerprints[split_file], "historical_labels": fingerprints[label_file], "replay": fingerprints[report]}
    artifact = Artifact(
        id="historical-chemical-knn", revision=hashes["replay"][:16],
        source="Original Member 04 checkpoint. Historical IC50 candidate replay, with independent assay review pending.",
        validation_status="schema_validated", source_files=hashes, compounds=catalog, demonstration_compound=catalog[0]["id"],
        historical_knn_bank=dict(
            checkpoint_sha256=hashes["checkpoint"], scorer_source_sha256=hashes["scorer_source"],
            splits_sha256=hashes["splits"], historical_labels_sha256=hashes["historical_labels"], replay_sha256=hashes["replay"],
            parity_validation=True, parity_test=True, parity_saved_test_top10=True,
            k=10, weighting="similarity_sum", tie_break="include_kth_ties", chirality=False, radius=2, fp_size=2048,
            label_policy="historical_rule_based_ic50", gene_tie_break="numpy_argsort",
            gene_ids=genes, train_rows=[{"structural_group": group, "canonical_structure": train_structures.loc[group]} for group in train_ids],
            fingerprints=[np.packbits(row).tobytes().hex() for row in bank],
            positives=labels.astype(int).tolist(), queries=query_records,
        ),
    )
    return artifact, {"manifest_members": len(fingerprints), "checkpoint_shape": list(bank.shape),
                      "candidate_label_shape": list(labels.shape), "metrics": metrics,
                      "saved_test_top10_rows": len(predictions), "saved_score_max_absolute_error": max_score_error,
                      "host_argsort_tied_position_differences": host_tie_order_differences,
                      "test_order_policy": "Original archived order after score-equivalent tie validation."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory() as directory:
        root = Path(directory)
        artifact, summary = replay(root, unpack_verified(args.archive, root))
    with os.fdopen(os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as stream:
        stream.write(artifact.model_dump_json())
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
