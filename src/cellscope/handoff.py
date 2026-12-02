"""Versioned internal handoff with one keyed original-space embedding table."""

import hashlib
import io
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from cellscope.core_features import molecule_features, reference_profiles
from cellscope.preprocessing import phase05_batches

REFERENCE_URL = ("https://raw.githubusercontent.com/recursionpharma/EFAAR_benchmarking/"
                 "master/efaar_benchmarking/benchmark_annotations/compound_gene_interactions.csv")
REFERENCE_DIGEST = "7d34ef38abf665e5e243e8c0c307641f53dc080731a9aaf6c2f289527b089c71"
EXPECTED_MORPHOLOGY_DIM = 384
OBSERVED_SPLIT = {"train": [36674, 1118], "validation": [7734, 239], "test": [7974, 239]}


def write_handoff_json(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def next_handoff_version(root):
    root.mkdir(parents=True, exist_ok=True)
    for version in range(1, 10000):
        destination = root / f"V{version:02d}"
        try:
            destination.mkdir()
        except FileExistsError:
            continue
        return destination
    raise RuntimeError("No available handoff version.")


def write_handoff_morphology(path, selected, destination, batch_rows):
    seen = set()
    with pq.ParquetFile(path) as pq_file:
        names = [name for name in pq_file.schema_arrow.names if name.startswith("feature_")]
    if len(names) != EXPECTED_MORPHOLOGY_DIM:
        raise ValueError("Morphology dimension differs from the reported source.")
    schema = pa.schema([("well_id", pa.string()), ("embedding", pa.list_(pa.float32(), len(names)))])
    with pq.ParquetWriter(destination, schema) as writer:
        for keys, values in phase05_batches(path, selected, batch_rows):
            if seen.intersection(keys) or len(set(keys)) != len(keys):
                raise ValueError("Duplicate morphology key.")
            if values.shape[1] != len(names):
                raise ValueError("Unexpected morphology dimensions.")
            seen.update(keys)
            writer.write_table(pa.Table.from_arrays([
                pa.array(keys, type=pa.string()),
                pa.FixedSizeListArray.from_arrays(pa.array(values.astype(np.float32).ravel()), len(names)),
            ], schema=schema))
        if seen != selected:
            raise ValueError("Morphology keys do not exactly cover the requested wells.")
    return names


def handoff_references(destination, source_root, splits, known_genes):
    """Use only an approved provider artifact and reviewed exact crosswalks."""
    coverage = {"source": REFERENCE_URL, "expected_sha256": REFERENCE_DIGEST,
                "status": "blocked", "mapped_pairs_by_split": None}
    if splits is None or splits.empty:
        coverage["blocker"] = "An approved nonempty query split is required for coverage."
        return coverage
    approval = source_root / "reference_approval.json"
    if not approval.is_file():
        coverage["blocker"] = "Missing internal reuse approval and reviewed compound/gene crosswalks."
        return coverage
    authorization = json.loads(approval.read_text())
    if authorization.get("internal_reuse_approved") is not True or not authorization.get("evidence"):
        coverage["blocker"] = "Internal reuse terms and approval evidence have not been recorded."
        return coverage
    crosswalks = [source_root / name for name in ("compound_crosswalk.csv", "gene_crosswalk.csv")]
    if not all(path.is_file() for path in crosswalks) or not known_genes:
        coverage["blocker"] = "Require reviewed compound and gene crosswalks and verified gene profiles."
        return coverage
    from urllib.request import urlopen

    with urlopen(REFERENCE_URL, timeout=25) as stream:
        raw = stream.read(1024**2 + 1)
    if hashlib.sha256(raw).hexdigest() != REFERENCE_DIGEST:
        raise ValueError("Official annotation digest changed; review the new revision before mapping.")
    annotations = pd.read_csv(io.BytesIO(raw), dtype="string")
    compound, gene = [pd.read_csv(path, dtype="string") for path in crosswalks]
    mapping_records = []
    for domain, mapping, source, target in (
        ("compound", compound, "treatment", "structural_group"),
        ("gene", gene, "gene_symbol", "reported_gene"),
    ):
        columns = [source, target, "evidence"]
        if set(columns) - set(mapping.columns) or mapping[columns].isna().any().any():
            raise ValueError(f"Reviewed {domain} crosswalk requires exact keys and evidence per row.")
        for row in mapping[columns].drop_duplicates().itertuples(index=False, name=None):
            mapping_records.append((domain, *row))
    for mapping, source, target, domain in (
        (compound, "treatment", "structural_group", "compound"),
        (gene, "gene_symbol", "reported_gene", "gene"),
    ):
        ambiguous = mapping.groupby(source)[target].nunique().gt(1)
        coverage[f"ambiguous_{domain}_identifiers"] = int(ambiguous.sum())
        mapping.drop(mapping[mapping[source].isin(ambiguous[ambiguous].index)].index, inplace=True)
    mapped = annotations.merge(compound[["treatment", "structural_group"]].drop_duplicates(),
                               on="treatment", how="left", validate="many_to_one")
    mapped = mapped.merge(gene[["gene_symbol", "reported_gene"]].drop_duplicates(),
                          on="gene_symbol", how="left", validate="many_to_one")
    groups = splits[["structural_group", "split"]].drop_duplicates()
    mapped = mapped.merge(groups, on="structural_group", how="left", validate="many_to_one")
    compound_match = mapped["split"].notna()
    gene_match = mapped["reported_gene"].isin(known_genes)
    retained = mapped.loc[compound_match & gene_match].copy()
    retained["annotation_status"] = "provider_measurement_requires_endpoint_review"
    coverage.update({
        "status": "mapped", "provider_rows": len(annotations), "mapped_rows": len(retained),
        "rows_without_query_group": int((~compound_match).sum()),
        "rows_without_reference_gene": int((~gene_match).sum()),
        "mapped_pairs_by_split": {
            split: len(retained.loc[retained.split.eq(split), ["structural_group", "reported_gene"]].drop_duplicates())
            for split in ("train", "validation", "test")
        },
        "approval_evidence": authorization["evidence"],
    })
    (destination / "compound_gene_interactions.csv").write_bytes(raw)
    pd.DataFrame(mapping_records, columns=["domain", "provider_id", "local_id", "evidence"]).to_csv(
        destination / "identifier_mapping.csv", index=False
    )
    if not retained.empty:
        retained.to_parquet(destination / "mapped_interactions.parquet", index=False)
    return coverage


def export_handoff(root, parquet, frame, compounds, gene, genes_verified, fitted, reports_root,
                   documents, pins, timestamp, provenance, batch_rows=1024):
    root = Path(root)
    destination = next_handoff_version(root)
    for name in ("01_Research", "02_Data_Documentation", "03_Processed_Data",
                 "04_Engineered_Features", "05_Reference_Data", "06_Data_Splits",
                 "07_Preprocessing", "08_Reports", "09_Modeling_Instructions"):
        (destination / name).mkdir()
    for name, text in documents.items():
        (destination / name).write_text(text, encoding="utf-8")
    (destination / "requirements.txt").write_text("\n".join(pins) + "\n", encoding="utf-8")
    target_files = [
        "03_Processed_Data/processed_compounds.parquet", "03_Processed_Data/processed_crispr.parquet",
        "04_Engineered_Features/morphology_features.parquet", "04_Engineered_Features/molecular_features.parquet",
        "04_Engineered_Features/gene_reference_profiles.parquet", "04_Engineered_Features/dose_features.parquet",
        "05_Reference_Data/compound_gene_interactions.csv", "05_Reference_Data/mapped_interactions.parquet",
        "05_Reference_Data/identifier_mapping.csv", "06_Data_Splits/data_splits.csv",
        "06_Data_Splits/split_summary.json", "06_Data_Splits/scaffold_groups.csv",
        "07_Preprocessing/preprocessing_parameters.json",
    ]
    blockers = {}
    crispr = frame.loc[frame["cohort"].eq("crispr")]
    selected = set(crispr["well_id"])
    if not crispr.empty:
        cols = ["well_id", "treatment", "experiment_name", "experiment_plate"] + ([gene] if gene else [])
        crispr[cols].to_parquet(destination / target_files[1], index=False)
    else:
        blockers[target_files[1]] = "No aligned CRISPR query-guide wells."
    split_blocker = "Approved reproducible query split and fitted preprocessing are required."
    comparison = "Original assignment file unavailable. Matching counts do not verify every assignment."
    if compounds is not None and not compounds.empty:
        if compounds.groupby("structural_group")["split"].nunique().gt(1).any():
            raise ValueError("Compound split overlaps structural groups.")
        split_summary = {
            str(split): [len(rows), int(rows["structural_group"].nunique())]
            for split, rows in compounds.groupby("split")
        }
        original = root / "_approved_inputs/data_splits.csv"
        if original.is_file():
            fields = ["well_id", "structural_group", "split"]
            saved = pd.read_csv(original, dtype="string")[fields].sort_values("well_id").reset_index(drop=True)
            current = compounds[fields].astype("string").sort_values("well_id").reset_index(drop=True)
            if saved.equals(current):
                comparison = "Exact per-well assignment matches the supplied original."
            else:
                split_blocker = "Reconstructed assignments differ from the supplied original."
                compounds = None
        if split_summary != OBSERVED_SPLIT:
            split_blocker = "Reconstructed split totals differ from the approved run."
            compounds = None
    if compounds is not None and not compounds.empty:
        selected.update(compounds["well_id"])
        cols = ["well_id", "treatment", "structural_group", "canonical_structure", "split",
                "experiment_plate", "experiment_name", "concentration", "dose_status"]
        compounds[cols].to_parquet(destination / target_files[0], index=False)
        compounds[["well_id", "structural_group", "split"]].to_csv(destination / target_files[9], index=False)
        write_handoff_json(destination / target_files[10], {
            "wells_and_groups": split_summary, "structural_overlap": 0,
            "status": "reconstructed_deterministically_matching_reported_counts",
            "wells": int(len(compounds)),
            "historical_assignment_comparison": comparison,
        })
        compounds[["structural_group", "scaffold"]].drop_duplicates().to_csv(
            destination / target_files[11], index=False
        )
        chemistry = molecule_features(compounds["canonical_structure"].dropna())
        descriptors = np.array([item[0] for item in chemistry.values()])
        bits = np.stack([item[1] for item in chemistry.values()]).astype(np.uint8)
        molecular = pa.table({
            "canonical_structure": list(chemistry), "molecular_weight": descriptors[:, 0],
            "logp": descriptors[:, 1], "tpsa": descriptors[:, 2],
            "h_donors": descriptors[:, 3].astype(np.int32),
            "h_acceptors": descriptors[:, 4].astype(np.int32),
            "morgan_2048": pa.FixedSizeListArray.from_arrays(pa.array(bits.ravel()), 2048),
        })
        pq.write_table(molecular, destination / target_files[3])
        compounds[["well_id", "concentration", "dose_status", "log10_dose_um"]].to_parquet(
            destination / target_files[5], index=False
        )
        if fitted:
            write_handoff_json(destination / target_files[12], fitted)
    else:
        for index in (0, 3, 5, 9, 10, 11, 12):
            blockers[target_files[index]] = split_blocker
    features = write_handoff_morphology(parquet, selected, destination / target_files[2], batch_rows) if selected else []
    if not features:
        blockers[target_files[2]] = "No eligible aligned wells."
    genes = {}
    if genes_verified and gene and not crispr.empty:
        pairs = crispr[["treatment", gene]].dropna().drop_duplicates()
        ambiguous = pairs.groupby("treatment")[gene].nunique().loc[lambda count: count.gt(1)].index
        genes = reference_profiles(parquet, crispr.loc[~crispr["treatment"].isin(ambiguous)], gene, batch_rows)
        if genes:
            values = np.stack([item[0] for item in genes.values()]).astype(np.float32)
            pq.write_table(pa.table({
                "reported_gene": list(genes),
                "embedding": pa.FixedSizeListArray.from_arrays(pa.array(values.ravel()), len(features)),
                "reference_wells": [item[1] for item in genes.values()],
            }), destination / target_files[4])
    if not genes:
        blockers[target_files[4]] = "Gene namespace and guide mapping require documented local verification."
    reference_dir = destination / "05_Reference_Data"
    try:
        coverage = handoff_references(reference_dir, root / "_approved_inputs", compounds, set(genes))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        coverage = {"status": "blocked", "source": REFERENCE_URL, "blocker": str(exc)}
    write_handoff_json(reference_dir / "reference_coverage.json", coverage)
    for index in (6, 7, 8):
        blockers[target_files[index]] = coverage.get("blocker", "No eligible mapped interactions.")
    dictionary = {"morphology_order": features, "morphology_dtype": "float32",
                  "well_join": "well_id", "chemistry_join": "canonical_structure",
                  "morgan_radius": 2, "morgan_bits": 2048,
                  "reference_space": "original OpenPhenom order shared with morphology_features",
                  "dose": "Concentration retained verbatim; log10 µM populated only when verified."}
    write_handoff_json(destination / "04_Engineered_Features/feature_dictionary.json", dictionary)
    prior = {
        part: [str(path) for path in sorted(reports_root.glob(f"{part}*")) if path.is_dir()]
        for part in ("Part_01_Data_Audit", "Part_02_Advanced_EDA", "Part_03_Scientific_EDA_Completion")
    }
    write_handoff_json(destination / "02_Data_Documentation/Data_Quality_Summary.json", {
        "inputs": provenance, "retained_crispr_wells": len(crispr), "retained_morphology_wells": len(selected),
        "morphology_dimensions": len(features), "original_eda_report_directories": prior,
    })
    artifacts = sorted(str(path.relative_to(destination)) for path in destination.rglob("*") if path.is_file())
    missing = {name: blockers.get(name, "Prerequisite unavailable.") for name in target_files if name not in artifacts}
    write_handoff_json(destination / "handoff_manifest.json", {
        "created_utc": timestamp, "internal_use_only": True, "artifacts": artifacts,
        "missing_artifacts": missing, "ready_for_supervised_training": False,
        "supervision_status": "Requires mapped evidence, endpoint and protocol review.",
        "original_eda_report_directories": prior,
    })
    return destination, missing
