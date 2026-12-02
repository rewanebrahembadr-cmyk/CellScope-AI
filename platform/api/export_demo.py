"""Build a bounded internal demo from the frozen V03 Drive package."""

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from import_artifact import leader_payload
from morphology import SPACE, ReferenceBank, ReferenceProfile, retrieve, unit_vector
from rdkit import Chem
from research import MoleculeQuery, molecule
from sklearn.decomposition import PCA

FILES = {
    "manifest": "handoff_manifest.json",
    "compounds": "03_Processed_Data/processed_compounds.parquet",
    "assignments": "06_Data_Splits/data_splits.csv",
    "features": "04_Engineered_Features/morphology_features.parquet",
    "chemistry": "04_Engineered_Features/molecular_features.parquet",
    "dictionary": "04_Engineered_Features/feature_dictionary.json",
    "genes": "04_Engineered_Features/gene_reference_profiles.parquet",
    "coverage": "05_Reference_Data/reference_coverage.json",
}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def matrix(values):
    array = np.stack(values).astype(np.float64)
    if array.shape[1:] != (384,) or not np.isfinite(array).all() or np.any(np.max(np.abs(array), axis=1) == 0):
        raise ValueError("Expected finite, nonzero 384-dimensional original-space vectors.")
    return array


def export_demo(source: Path, destination: Path):
    files = {key: source / name for key, name in FILES.items()}
    manifest = json.loads(files["manifest"].read_text())
    if manifest.get("internal_use_only") is not True or manifest.get("parent_version") != "V02" or set(FILES.values()) - {"handoff_manifest.json"} - set(manifest["artifacts"]):
        raise ValueError("Expected a completed V03 handoff manifest.")
    hashes = {FILES[key]: digest(path) for key, path in files.items()}
    version = hashes[FILES["manifest"]]
    feature_order = json.loads(files["dictionary"].read_text())["morphology_order"]
    if len(feature_order) != 384 or len(set(feature_order)) != 384:
        raise ValueError("Unexpected original morphology feature order.")
    fields = ["well_id", "structural_group", "split"]
    compounds = pd.read_parquet(files["compounds"])
    assigned = pd.read_csv(files["assignments"], dtype="string")[fields]
    current = compounds[fields].astype("string")
    if (current.isna().any().any() or current.well_id.duplicated().any()
            or not current.sort_values("well_id").reset_index(drop=True).equals(
                assigned.sort_values("well_id").reset_index(drop=True))
            or current.groupby("structural_group").split.nunique().gt(1).any()
            or set(current.split) != {"train", "validation", "test"}):
        raise ValueError("Frozen assignments and compound cohort must agree without structural-group overlap.")

    # Use training compounds only. Choose the most represented structure in
    # each group, then order by well coverage and a stable identifier.
    training = compounds.loc[compounds.split.eq("train")].dropna(subset=["canonical_structure"])
    candidates = training.groupby(["structural_group", "canonical_structure"]).size().reset_index(name="wells")
    candidates = candidates.sort_values(["wells", "structural_group", "canonical_structure"],
                                       ascending=[False, True, True]).drop_duplicates("structural_group")
    candidates = candidates[candidates.canonical_structure.map(
        lambda value: (mol := Chem.MolFromSmiles(value)) is not None and 0 < mol.GetNumAtoms() <= 60)].head(40)
    if len(candidates) < 3:
        raise ValueError("Need at least three eligible training groups for the internal demo.")
    selection = training.merge(candidates, on=["canonical_structure", "structural_group"], validate="many_to_one")
    vectors = pq.read_table(files["features"], columns=["well_id", "embedding"],
                            filters=[("well_id", "in", selection.well_id.tolist())]).to_pandas()
    selection = selection.merge(vectors, on="well_id", validate="one_to_one", how="left", indicator=True)
    if not selection["_merge"].eq("both").all():
        raise ValueError("Incomplete morphology coverage for selected training wells.")
    chemistry = pd.read_parquet(files["chemistry"]).set_index("canonical_structure", verify_integrity=True)
    genes = pd.read_parquet(files["genes"]).sort_values("reported_gene")
    names = genes.reported_gene
    if names.isna().any() or names.duplicated().any() or names.str.strip().eq("").any():
        raise ValueError("Gene reference IDs must be nonempty and unique.")
    bank = ReferenceBank(space=SPACE, manifest_sha256=version, profiles=[
        ReferenceProfile(gene_id=name, embedding=vector.tolist()) for name, vector in zip(names, matrix(genes.embedding), strict=True)
    ])
    records, structures, ranks = [], {}, {}
    for candidate in candidates.itertuples(index=False):
        structure = molecule(MoleculeQuery(smiles=candidate.canonical_structure))
        if structure["atoms"]:
            demo_id = str(candidate.structural_group)
            structures[candidate.canonical_structure] = structure
            break
    else:
        raise ValueError("No eligible training compound produced an RDKit conformer.")
    for candidate in candidates.itertuples(index=False):
        rows = selection[selection.structural_group.eq(candidate.structural_group)]
        smiles = candidate.canonical_structure
        if smiles not in chemistry.index:
            raise ValueError("Missing molecular feature join for a selected structure.")
        properties = chemistry.loc[smiles]
        fingerprint = np.asarray(properties["morgan_2048"])
        if fingerprint.shape != (2048,) or not np.isin(fingerprint, [0, 1]).all():
            raise ValueError("Invalid Morgan feature vector for a selected structure.")
        labels = sorted(rows.treatment.dropna().astype(str).unique())
        if not labels:
            raise ValueError("Missing treatment label for a selected structure.")
        vector = matrix(rows.embedding).mean(axis=0).tolist()
        unit_vector(vector)
        identifier = str(candidate.structural_group)
        doses = sorted({float(value) for value in rows.loc[
            rows.dose_status.eq("positive"), "concentration"].dropna() if np.isfinite(value) and value > 0})
        records.append({"id": identifier, "label": labels[0],
                        "smiles": smiles, "morphology": vector, "dose_um": doses[:100],
                        "profile_wells": len(rows), "descriptors": {
                            key: float(properties[key]) for key in ("molecular_weight", "logp", "tpsa", "h_donors", "h_acceptors")
                        }})
        if identifier == demo_id:
            ranks[identifier] = retrieve(vector, bank, 10)
    coordinates = PCA(n_components=2, svd_solver="full").fit_transform(matrix([row["morphology"] for row in records]))
    research = {}
    for report_path in sorted((source.parents[1] / "CellScope_AI_Leader_Research").glob("validation-*.json"), reverse=True):
        report = json.loads(report_path.read_text())
        if report.get("handoff_manifest_sha256") == version:
            research = leader_payload(report_path, "leader-validation", "pending")
            hashes[f"Leader/{report_path.name}"] = digest(report_path)
            break
    revision = hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()[:16]
    artifact = {
        "id": "internal-v03-demo", "revision": revision, "source": "V03 frozen handoff; internal academic use",
        "validation_status": "schema_validated", "source_files": hashes, "demonstration_compound": demo_id,
        "metrics": research.get("metrics", []), "runs": research.get("runs", []),
        "morphology_space": SPACE, "compounds": records, "reference_bank": bank.model_dump(),
        "projections": [{"method": "PCA", "revision": revision, "cohort": "Bounded training demo groups",
                         "fit_scope": "Selected training profiles only", "source": "V03 original OpenPhenom well means",
                         "points": [{"identifier": row["id"], "group": "train", "x": float(x), "y": float(y)}
                                    for row, (x, y) in zip(records, coordinates, strict=True)]}],
    }
    offline = {key: value for key, value in artifact.items() if key != "reference_bank"}
    coverage = json.loads(files["coverage"].read_text())
    offline["evaluation_notes"] = {
        "reference_coverage_status": coverage.get("status"),
        "candidate_targets": len(bank.profiles),
        "selection": "Highest well coverage among training structures with an RDKit conformer; identifier tie-break; no outcomes used.",
        "annotation_scope": "Candidate assay annotations were not promoted to reviewed evidence or labels.",
        "gene_namespace": "Literal provider-reported reference identifiers. No synonym expansion.",
        "dose_scope": "Dose coverage only where eligible; shared profiles average selected structure wells across recorded conditions.",
    }
    output = destination / f"V03-{revision}"
    output.mkdir(parents=True, exist_ok=True)
    documents = {"catalog_artifact.json": artifact, "offline_demo.json": {
        "format": "cellscope-internal-demo-v1", "artifact": offline, "structures": structures, "rankings": ranks,
        "candidate_count": len(bank.profiles), "demonstration_compound": demo_id,
    }}
    for name, payload in documents.items():
        temporary = output / f".{name}.tmp"
        temporary.write_text(json.dumps(payload, allow_nan=False), encoding="utf-8")
        temporary.replace(output / name)
    return output
