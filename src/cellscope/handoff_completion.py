"""Targeted V02 completion from authorized V01 tables."""

import hashlib
import io
import json
import shutil
import tempfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from cellscope.handoff import REFERENCE_DIGEST, REFERENCE_URL, write_handoff_json


def complete_gene_profiles(source, destination, dimension):
    """Aggregate unambiguous reported query-guide identifiers in raw feature space."""
    references = pd.read_parquet(source / "03_Processed_Data/processed_crispr.parquet")
    gene = next((name for name in references if name.casefold() in {"gene", "reported_gene"}), None)
    if not gene or references["well_id"].isna().any() or not references["well_id"].is_unique:
        raise ValueError("V01 needs an identifiable reported gene field and unique CRISPR well keys.")
    guides = references[["well_id", "treatment", gene]].dropna().copy()
    guides = guides[guides["treatment"].str.strip().ne("") & guides[gene].str.strip().ne("")]
    guides = guides[~guides["treatment"].str.contains("_control", case=False, regex=False)]
    ambiguous = guides.groupby("treatment")[gene].nunique().loc[lambda counts: counts.gt(1)].index
    guides = guides.loc[~guides["treatment"].isin(ambiguous)]
    targets = guides.set_index("well_id")[gene].to_dict()
    sums = {}
    counts = Counter()
    seen = set()
    with pq.ParquetFile(source / "04_Engineered_Features/morphology_features.parquet") as table:
        field = table.schema_arrow.field("embedding")
        if not pa.types.is_fixed_size_list(field.type) or field.type.list_size != dimension:
            raise ValueError("V01 morphology features have an unexpected embedding dimension.")
        for batch in table.iter_batches(batch_size=1024, columns=["well_id", "embedding"]):
            keys = batch.column(0).to_pylist()
            selected = [(index, key) for index, key in enumerate(keys) if key in targets]
            if not selected:
                continue
            vectors = batch.column(1).flatten().to_numpy(zero_copy_only=False).reshape(-1, dimension)
            for index, key in selected:
                if key in seen or not np.isfinite(vectors[index]).all():
                    raise ValueError("Duplicate CRISPR embedding key or invalid reference vector.")
                seen.add(key)
                identifier = targets[key]
                sums[identifier] = sums.get(identifier, 0.0) + vectors[index].astype(np.float64)
                counts[identifier] += 1
    if not seen or seen != set(targets):
        raise ValueError("V01 does not have complete embedding coverage for eligible CRISPR wells.")
    names = sorted(counts)
    matrix = np.asarray([sums[name] / counts[name] for name in names], dtype=np.float32)
    pq.write_table(pa.table({
        "reported_gene": names, "reference_wells": [counts[name] for name in names],
        "embedding": pa.FixedSizeListArray.from_arrays(pa.array(matrix.ravel()), dimension),
    }), destination / "04_Engineered_Features/gene_reference_profiles.parquet")
    return set(names), {
        "source_reference_wells": len(references), "retained_reference_wells": len(seen),
        "excluded_reference_wells": len(references) - len(seen), "ambiguous_guide_treatments": len(ambiguous),
        "reported_gene_profiles": len(names), "gene_field": gene,
        "namespace_scope": "Literal provider-reported identifiers, not synonym-expanded.",
        "embedding_space": "Original OpenPhenom feature order shared with V01 compound wells.",
    }


def match_official_reference(annotations, compounds, genes):
    """Match exact names and independently consistent provider-prefix aliases."""
    membership = compounds[["structural_group", "split"]].drop_duplicates()
    if membership["structural_group"].duplicated().any():
        raise ValueError("A structural group appears in multiple V01 splits.")
    source = compounds[["treatment", "structural_group"]].dropna().drop_duplicates()
    exact = source.groupby("treatment")["structural_group"].agg(set).to_dict()
    source["provider_alias"] = source["treatment"].str.split("_", n=1).str[0]
    aliases = source.groupby("provider_alias")["structural_group"].agg(set).to_dict()
    records = []
    for name in sorted(annotations["treatment"].dropna().unique()):
        observed = exact.get(name, set()) | aliases.get(name, set())
        method = "ambiguous" if len(observed) > 1 else (
            "exact" if exact.get(name) else "provider_prefix_unique" if observed else "unmatched"
        )
        records.append(("compound", name, next(iter(observed)) if len(observed) == 1 else None, method))
    for name in sorted(annotations["gene_symbol"].dropna().unique()):
        records.append(("gene", name, name if name in genes else None,
                        "exact_reported_symbol" if name in genes else "unmatched"))
    mapping = pd.DataFrame(records, columns=["domain", "provider_id", "local_id", "status"])
    compound_map = mapping.loc[mapping.domain.eq("compound")].set_index("provider_id")["local_id"]
    gene_map = mapping.loc[mapping.domain.eq("gene")].set_index("provider_id")["local_id"]
    linked = annotations.copy()
    linked["structural_group"] = linked["treatment"].map(compound_map)
    linked["reported_gene"] = linked["gene_symbol"].map(gene_map)
    linked = linked.merge(membership, on="structural_group", how="left", validate="many_to_one")
    mapped = linked.dropna(subset=["split", "reported_gene"]).copy()
    values = pd.to_numeric(mapped["nM_value"], errors="coerce")
    endpoint = mapped["measurement_type"].str.strip().str.casefold()
    mapped["candidate_ic50_positive"] = (values.gt(0) & values.le(1000) & endpoint.eq("ic50")).fillna(False)
    mapped["annotation_status"] = "observed_measurement_review_assay_before_supervision"
    coverage = {
        "status": "mapped", "provider_rows": len(annotations), "mapped_rows": len(mapped),
        "unmatched_rows_to_compound_split": int(linked["split"].isna().sum()),
        "unmatched_rows_to_reference_gene": int(linked["reported_gene"].isna().sum()),
        "rows_without_joint_match": len(annotations) - len(mapped),
        "identifier_status": mapping.groupby(["domain", "status"]).size().unstack(fill_value=0).to_dict(orient="index"),
        "mapped_pairs_by_split": {
            split: len(mapped.loc[mapped.split.eq(split), ["structural_group", "reported_gene"]].drop_duplicates())
            for split in ("train", "validation", "test")
        },
        "by_split": {},
        "candidate_rule": "Single IC50, 0 < nM_value <= 1000. Assay and target evidence require review.",
    }
    for split in ("train", "validation", "test"):
        rows = mapped.loc[mapped.split.eq(split)]
        split_groups = set(membership.loc[membership.split.eq(split), "structural_group"])
        hit_groups = set(rows["structural_group"])
        hit_genes = set(rows["reported_gene"])
        coverage["by_split"][split] = {
            "local_groups": len(split_groups), "mapped_groups": len(hit_groups),
            "local_groups_without_mapped_pairs": len(split_groups - hit_groups),
            "reference_genes": len(genes), "genes_with_mapped_pairs": len(hit_genes),
            "reference_genes_without_mapped_pairs": len(genes - hit_genes),
            "candidate_ic50_positive_pairs": len(rows.loc[rows["candidate_ic50_positive"],
                                                          ["structural_group", "reported_gene"]].drop_duplicates()),
        }
    return mapping, mapped, coverage


def complete_handoff_v02(root, starter_text):
    """Copy V01 once, complete supported artifacts, and retry reference additions safely."""
    source = root / "V01"
    destination = root / "V02"
    manifest = json.loads((source / "handoff_manifest.json").read_text())
    paths = {
        "profiles": "04_Engineered_Features/gene_reference_profiles.parquet",
        "raw": "05_Reference_Data/compound_gene_interactions.csv",
        "mapped": "05_Reference_Data/mapped_interactions.parquet",
        "mapping": "05_Reference_Data/identifier_mapping.csv",
    }
    if not destination.exists():
        with tempfile.TemporaryDirectory(dir=root) as temporary:
            clone = Path(temporary) / "V02"
            shutil.copytree(source, clone)
            (clone / "handoff_manifest.json").unlink()
            (clone / ".v01_source_sha256").write_text(
                hashlib.sha256((source / "handoff_manifest.json").read_bytes()).hexdigest()
            )
            clone.rename(destination)
    marker = destination / ".v01_source_sha256"
    source_digest = hashlib.sha256((source / "handoff_manifest.json").read_bytes()).hexdigest()
    if not marker.is_file() or marker.read_text() != source_digest:
        raise ValueError("Existing V02 does not match this V01. Preserve it and review its provenance.")
    feature_dict = json.loads((source / "04_Engineered_Features/feature_dictionary.json").read_text())
    dimension = len(feature_dict["morphology_order"])
    if dimension != 384:
        raise ValueError("V01 feature dictionary does not contain the expected 384 dimensions.")
    missing = dict(manifest["missing_artifacts"])
    approval = root / "_approved_inputs/reference_approval.json"
    try:
        conditions = json.loads(approval.read_text()) if approval.is_file() else {}
    except (ValueError, OSError):
        conditions = {}
    if not isinstance(conditions, dict):
        conditions = {}
    prior_path = destination / "05_Reference_Data/reference_coverage.json"
    prior = json.loads(prior_path.read_text()) if prior_path.is_file() else {}
    profile_path = destination / paths["profiles"]
    coverage = {
        "status": "blocked", "source": REFERENCE_URL, "expected_sha256": REFERENCE_DIGEST,
        "mapped_pairs_by_split": None,
        "blocker": "Document applicable EFAAR CSV reuse terms and internal redistribution permission.",
    }
    try:
        if profile_path.is_file() and prior.get("gene_profile_evidence"):
            cached = pq.read_table(profile_path, columns=["reported_gene", "embedding"])
            genes = set(cached.column("reported_gene").to_pylist())
            gene_summary = prior["gene_profile_evidence"]
            if (cached.schema.field("embedding").type != pa.list_(pa.float32(), dimension)
                    or None in genes or len(genes) != cached.num_rows
                    or len(genes) != gene_summary["reported_gene_profiles"]):
                raise ValueError("Existing V02 gene profile evidence is inconsistent.")
        else:
            genes, gene_summary = complete_gene_profiles(source, destination, dimension)
        coverage["gene_profile_evidence"] = gene_summary
        missing.pop(paths["profiles"], None)
    except (ValueError, KeyError, OSError) as exc:
        genes = set()
        missing[paths["profiles"]] = str(exc)
        coverage["blocker"] = "Eligible original-space CRISPR gene profiles are required."
    if genes and conditions.get("internal_reuse_approved") is True and conditions.get("evidence"):
        from urllib.request import urlopen

        try:
            with urlopen(REFERENCE_URL, timeout=25) as stream:
                raw = stream.read(1024**2 + 1)
            if hashlib.sha256(raw).hexdigest() != REFERENCE_DIGEST:
                raise ValueError("Provider annotation digest changed. Review the new asset before use.")
            annotations = pd.read_csv(io.BytesIO(raw), dtype="string")
            compounds = pd.read_parquet(source / "03_Processed_Data/processed_compounds.parquet")
            mapping, mapped, outcomes = match_official_reference(annotations, compounds, genes)
            for key, content in (("raw", raw), ("mapping", mapping.to_csv(index=False).encode("utf-8"))):
                (destination / paths[key]).write_bytes(content)
                missing.pop(paths[key], None)
            if not mapped.empty:
                mapped.to_parquet(destination / paths["mapped"], index=False)
                missing.pop(paths["mapped"], None)
            else:
                missing[paths["mapped"]] = "No unambiguous interaction matches in the V01 candidate set."
            coverage.pop("blocker")
            coverage.update(outcomes, approval_evidence=conditions["evidence"])
        except (ValueError, KeyError, OSError) as exc:
            coverage["blocker"] = str(exc)
    if coverage["status"] == "blocked":
        for key in ("raw", "mapped", "mapping"):
            if not (destination / paths[key]).exists():
                missing[paths[key]] = coverage["blocker"]
    write_handoff_json(destination / "05_Reference_Data/reference_coverage.json", coverage)
    (destination / "CellScope_AI_Modeling.ipynb").write_text(starter_text, encoding="utf-8")
    artifacts = sorted(str(path.relative_to(destination)) for path in destination.rglob("*")
                       if path.is_file() and not path.name.startswith(".") and path.name != "handoff_manifest.json")
    manifest.update({
        "created_utc": datetime.now(timezone.utc).isoformat(), "parent_version": "V01",
        "parent_manifest_sha256": source_digest, "artifacts": artifacts, "missing_artifacts": missing,
        "reference_coverage_status": coverage["status"], "ready_for_supervised_training": False,
        "supervision_status": "Mapped measurements require endpoint and assay review. Unknowns stay unlabeled.",
    })
    write_handoff_json(destination / "handoff_manifest.json", manifest)
    return destination, coverage, missing


INTERNAL_ACADEMIC_AUTHORIZATION = {
    "basis": "user_confirmed_project_leader_authorization",
    "scope": "Internal academic processing under the DEPI Ministry program",
    "independent_license_verification": False,
    "publication_and_public_redistribution": "deferred",
}


def complete_handoff_v03(root, starter_text):
    """Add the approved reference artifacts to existing V02 data without refitting."""
    from urllib.request import urlopen

    source = root / "V02"
    destination = root / "V03"
    source_manifest = source / "handoff_manifest.json"
    manifest_bytes = source_manifest.read_bytes()
    parent_sha = hashlib.sha256(manifest_bytes).hexdigest()
    manifest = json.loads(manifest_bytes)
    if destination.exists():
        current = json.loads((destination / "handoff_manifest.json").read_text())
        if current.get("parent_manifest_sha256") != parent_sha:
            raise ValueError("V03 already exists for a different parent. Its files are preserved.")
        coverage = json.loads((destination / "05_Reference_Data/reference_coverage.json").read_text())
        return destination, coverage, current["missing_artifacts"]

    profile_path = source / "04_Engineered_Features/gene_reference_profiles.parquet"
    profiles = pq.read_table(profile_path, columns=["reported_gene", "embedding"])
    genes = set(profiles.column("reported_gene").to_pylist())
    if (not genes or None in genes or len(genes) != profiles.num_rows
            or profiles.schema.field("embedding").type != pa.list_(pa.float32(), 384)):
        raise ValueError("V02 gene profiles must have unique gene identifiers and 384 float32 features.")
    compounds = pd.read_parquet(source / "03_Processed_Data/processed_compounds.parquet")
    if set(compounds["split"]) != {"train", "validation", "test"}:
        raise ValueError("V02 compound splits are incomplete.")
    with urlopen(REFERENCE_URL, timeout=25) as stream:
        raw = stream.read(1024**2 + 1)
    if hashlib.sha256(raw).hexdigest() != REFERENCE_DIGEST:
        raise ValueError("Provider annotation digest changed. Review the revised asset before use.")

    annotations = pd.read_csv(io.BytesIO(raw), dtype="string")
    mapping, mapped, coverage = match_official_reference(annotations, compounds, genes)
    # Null denotes no proposed supervision label. Even a candidate requires assay review.
    mapped["candidate_supervision_target"] = pd.Series(pd.NA, index=mapped.index, dtype="Int8")
    mapped.loc[mapped["candidate_ic50_positive"], "candidate_supervision_target"] = 1
    coverage.update({
        "source": REFERENCE_URL, "sha256": REFERENCE_DIGEST,
        "internal_academic_authorization": INTERNAL_ACADEMIC_AUTHORIZATION,
        "provider_measurement_endpoints": annotations["measurement_type"].value_counts().to_dict(),
        "mapped_measurement_endpoints": mapped["measurement_type"].value_counts().to_dict(),
        "candidate_label_semantics": "1 is a single IC50 candidate pending assay review. Null is unlabeled.",
        "reused_v02_reference_gene_profiles": len(genes),
    })
    raw_path = "05_Reference_Data/compound_gene_interactions.csv"
    mapped_path = "05_Reference_Data/mapped_interactions.parquet"
    mapping_path = "05_Reference_Data/identifier_mapping.csv"
    with tempfile.TemporaryDirectory(dir=root) as temporary:
        stage = Path(temporary) / "V03"
        shutil.copytree(source, stage)
        (stage / raw_path).write_bytes(raw)
        mapped.to_parquet(stage / mapped_path, index=False)
        mapping.to_csv(stage / mapping_path, index=False)
        write_handoff_json(stage / "05_Reference_Data/reference_coverage.json", coverage)
        (stage / "CellScope_AI_Modeling.ipynb").write_text(starter_text, encoding="utf-8")
        missing = dict(manifest.get("missing_artifacts", {}))
        for path in (raw_path, mapped_path, mapping_path):
            missing.pop(path, None)
        manifest.update({
            "created_utc": datetime.now(timezone.utc).isoformat(), "parent_version": "V02",
            "parent_manifest_sha256": parent_sha, "missing_artifacts": missing,
            "reference_coverage_status": coverage["status"],
            "internal_academic_authorization": INTERNAL_ACADEMIC_AUTHORIZATION,
            "ready_for_supervised_training": False,
            "supervision_status": "Review assay and target evidence before using candidate positives.",
            "artifacts": sorted(str(path.relative_to(stage)) for path in stage.rglob("*")
                                if path.is_file() and not path.name.startswith(".")
                                and path.name != "handoff_manifest.json"),
        })
        write_handoff_json(stage / "handoff_manifest.json", manifest)
        stage.rename(destination)
    return destination, coverage, missing
