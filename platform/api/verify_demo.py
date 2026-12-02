"""Cross-check a supplied internal V03 pair without opening the source Drive data."""

import argparse
import hashlib
import json
import re
from pathlib import Path

import numpy as np
from morphology import retrieve, unit_vector
from research import Artifact, MoleculeQuery, molecule


def load(path):
    def unique_fields(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError("Duplicate JSON field.")
        return result

    def nonfinite(value):
        raise ValueError(f"Nonfinite JSON constant: {value}")

    return json.loads(path.read_text(), object_pairs_hook=unique_fields, parse_constant=nonfinite)


def file_digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify(catalog_path, offline_path):
    catalog, offline = load(catalog_path), load(offline_path)
    model = Artifact.model_validate(catalog)
    record = offline["artifact"]
    if offline["format"] != "cellscope-internal-demo-v1" or model.id != "internal-v03-demo":
        raise ValueError("Unexpected export format.")
    if {k: v for k, v in catalog.items() if k != "reference_bank"} != {
        k: v for k, v in record.items() if k != "evaluation_notes"
    }:
        raise ValueError("Offline catalog does not match the serving catalog.")
    hashes = model.source_files
    if not hashes or any(not re.fullmatch(r"[0-9a-f]{64}", value) for value in hashes.values()):
        raise ValueError("Invalid declared source fingerprints.")
    expected_revision = hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()[:16]
    bank = model.reference_bank
    if expected_revision != model.revision or bank is None or bank.manifest_sha256 != hashes["handoff_manifest.json"]:
        raise ValueError("Revision or parent manifest linkage mismatch.")
    if len(bank.profiles) != offline["candidate_count"]:
        raise ValueError("Candidate coverage differs across the exports.")
    if any(run.split_revision != bank.manifest_sha256 or run.mlflow_run_id != run.id for run in model.runs):
        raise ValueError("Unexpected run lineage.")
    for metric in model.metrics:
        if (metric.metric != "morphology_reconstruction_cosine" or metric.split != "validation"
                or not any(metric.source.endswith(f"{name.removeprefix('Leader/')} · sha256 {digest}")
                           for name, digest in hashes.items() if name.startswith("Leader/"))):
            raise ValueError("Reconstruction result lineage cannot be matched to a declared leader report.")

    compounds = {row.id: row for row in model.compounds}
    for row in compounds.values():
        unit_vector(row.morphology)
    demo_id = model.demonstration_compound
    if demo_id != offline["demonstration_compound"] or set(offline["rankings"]) != {demo_id}:
        raise ValueError("Demonstration compound keys disagree.")
    query = compounds[demo_id]
    expected = retrieve(query.morphology, bank, 10)
    saved = offline["rankings"][demo_id]
    if len(expected) != len(saved):
        raise ValueError("Saved ranking count differs from replay.")
    ranking_error = 0.0
    for actual, target in zip(expected, saved, strict=True):
        if actual["gene_id"] != target["gene_id"]:
            raise ValueError("Saved candidate ordering differs from replay.")
        if [x["dimension"] for x in actual["contributions"]] != [x["dimension"] for x in target["contributions"]]:
            raise ValueError("Saved explanation feature ordering differs from replay.")
        differences = [abs(actual["score"] - target["score"])] + [
            abs(x["value"] - y["value"]) for x, y in zip(actual["contributions"], target["contributions"], strict=True)
        ]
        ranking_error = max(ranking_error, *differences)
    if ranking_error > 1e-12:
        raise ValueError("Saved ranking or explanation values differ from replay.")

    if len(model.projections) != 1 or model.projections[0].method != "PCA":
        raise ValueError("Expected the bounded training PCA.")
    projection = model.projections[0]
    if (projection.revision != model.revision or len(projection.points) != len(compounds)
            or {pt.identifier for pt in projection.points} != set(compounds)
            or any(pt.group != "train" for pt in projection.points)):
        raise ValueError("PCA keys or declared training scope disagree.")
    profiles = np.asarray([compounds[pt.identifier].morphology for pt in projection.points])
    u, s, _ = np.linalg.svd(profiles - profiles.mean(axis=0), full_matrices=False)
    replay = u[:, :2] * s[:2]
    coordinates = np.asarray([[pt.x, pt.y] for pt in projection.points])
    sign = np.where((replay * coordinates).sum(axis=0) < 0, -1, 1)
    if not np.allclose(replay * sign, coordinates, atol=1e-9, rtol=1e-9):
        raise ValueError("PCA coordinates do not match the exported morphology profiles.")

    from rdkit import Chem
    from rdkit.Chem import rdMolDescriptors

    conformer = offline["structures"][query.smiles]
    mol = Chem.MolFromSmiles(query.smiles)
    bonds = sorted((min(b.GetBeginAtomIdx(), b.GetEndAtomIdx()), max(b.GetBeginAtomIdx(), b.GetEndAtomIdx()),
                    b.GetBondTypeAsDouble()) for b in mol.GetBonds())
    stored_bonds = sorted((min(i,j), max(i,j), order) for i,j,order in conformer["bonds"])
    positions = np.asarray([atom["position"] for atom in conformer["atoms"]])
    if (conformer["formula"] != rdMolDescriptors.CalcMolFormula(mol)
            or [atom["element"] for atom in conformer["atoms"]] != [atom.GetSymbol() for atom in mol.GetAtoms()]
            or positions.shape != (mol.GetNumAtoms(), 3) or not np.isfinite(positions).all() or stored_bonds != bonds):
        raise ValueError("Stored conformer does not match declared molecular topology.")
    return offline, model, {
        "revision": model.revision,
        "compound_profiles": len(compounds),
        "source_wells": sum(row.profile_wells or 0 for row in compounds.values()),
        "gene_references": len(bank.profiles),
        "dimensions": len(query.morphology),
        "pca_points": len(projection.points),
        "nonempty_dose_records": sum(bool(row.dose_um) for row in compounds.values()),
        "max_cosine_or_contribution_error": ranking_error,
        "max_pca_error": float(np.max(np.abs(replay * sign - coordinates))),
        "catalog_sha256": file_digest(catalog_path),
        "offline_sha256": file_digest(offline_path),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path)
    parser.add_argument("offline", type=Path)
    parser.add_argument("--embed-output", type=Path, help="Write a private offline subset with additional RDKit conformers.")
    args = parser.parse_args()
    offline, model, summary = verify(args.catalog, args.offline)
    if args.embed_output:
        for row in model.compounds:
            if row.smiles and row.smiles not in offline["structures"]:
                try:
                    computed = molecule(MoleculeQuery(smiles=row.smiles))
                except ValueError:
                    continue
                if computed["atoms"]:
                    offline["structures"][row.smiles] = computed
        args.embed_output.write_text(json.dumps(offline, allow_nan=False, separators=(",", ":")))
        summary["offline_conformers"] = len(offline["structures"])
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
