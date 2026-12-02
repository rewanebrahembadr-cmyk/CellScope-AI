"""Conservative runtime cohorts, structural identity candidates and aligned features."""

import json
import tempfile
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from cellscope.preprocessing import phase05_batches


def runtime_cohorts(metadata, gene=None, smiles=None, plate=None):
    """Propose cohorts using exact observed labels and independent modality checks."""
    frame = metadata.copy()
    kind = frame["perturbation_type"].fillna("").str.strip().str.upper()
    well_type = (frame["well_type_label"].fillna("<missing>")
                 if "well_type_label" in frame else pd.Series("<missing>", index=frame.index))
    treatment = frame["treatment"].fillna("").str.strip()
    guide_controls = {"CRISPR Gene Positive Controls", "Intron controls", "Exon controls"}
    compound_controls = {"Control Compounds + Intron control"}
    compound_query = well_type.eq("Query Compounds + Intron control")
    guide_query = well_type.eq("Query guides")
    is_compound = kind.eq("COMPOUND")
    is_crispr = kind.eq("CRISPR")
    marker = treatment.str.contains("_control", case=False, regex=False)
    frame["cohort"] = "unresolved"
    frame.loc[compound_query & is_compound & treatment.ne("") & ~marker, "cohort"] = "compound"
    frame.loc[guide_query & is_crispr & treatment.ne("") & ~marker, "cohort"] = "crispr"
    controls = (
        (well_type.isin(guide_controls) & is_crispr)
        | (well_type.isin(compound_controls) & is_compound)
        | (marker & (is_compound | is_crispr))
    )
    frame.loc[controls, "cohort"] = "control"
    frame["experiment_plate"] = [
        json.dumps([str(exp), str(local)], ensure_ascii=False)
        if pd.notna(exp) and pd.notna(local) else None
        for exp, local in zip(frame["experiment_name"], frame[plate])
    ] if plate else None
    frame["reference_control"] = False
    frame["log10_dose_um"] = np.nan
    frame["dose_status"] = np.where(frame["cohort"].eq("compound"), "unverified", "not_applicable")
    numeric_dose = pd.to_numeric(frame["concentration"], errors="coerce").astype(float)
    presence = pd.DataFrame({
        "well_type": well_type, "perturbation_type": kind.replace("", "<missing>"),
        "cohort": frame["cohort"], "has_treatment": treatment.ne(""),
        "has_gene": frame[gene].notna() if gene else False,
        "has_structure": frame[smiles].notna() if smiles else False,
        "has_reported_dose": frame["concentration"].notna(), "finite_reported_dose": np.isfinite(numeric_dose),
        "has_experiment": frame["experiment_name"].notna(),
        "has_local_plate": frame[plate].notna() if plate else False,
    })
    strata = ["well_type", "perturbation_type", "cohort"]
    tabulation = presence.groupby(strata, dropna=False)
    summary = tabulation.sum().join(tabulation.size().rename("wells")).reset_index()
    diagnostics = {
        "well_type_by_modality_and_evidence": summary.to_dict(orient="records"),
        "cohorts": {key: int(value) for key, value in frame["cohort"].value_counts().items()},
        "experiment_plate_pairs": int(frame["experiment_plate"].nunique()),
        "query_label_modality_disagreements": int(((compound_query & ~is_compound)
                                                  | (guide_query & ~is_crispr)).sum()),
    }
    if gene:
        guides = frame.loc[is_crispr, ["treatment", gene]].dropna().drop_duplicates()
        diagnostics["crispr_gene_mapping"] = {
            "distinct_reported_genes": int(guides[gene].nunique()),
            "treatments_with_multiple_genes": int(guides.groupby("treatment")[gene].nunique().gt(1).sum()),
            "crispr_rows_missing_gene": int((is_crispr & frame[gene].isna()).sum()),
        }
    return frame, diagnostics


def structural_candidates(frame, smiles):
    """Resolve conservative structural split groups and quarantine ambiguous aliases."""
    from rdkit import Chem, rdBase
    from rdkit.Chem.MolStandardize import rdMolStandardize
    from rdkit.Chem.Scaffolds import MurckoScaffold

    eligible = frame["perturbation_type"].fillna("").str.strip().str.upper().eq("COMPOUND")
    structures = {}
    with rdBase.BlockLogs():
        for raw in frame.loc[eligible, smiles].dropna().unique():
            molecule = Chem.MolFromSmiles(raw)
            if molecule is None or not molecule.GetNumAtoms():
                continue
            parent = rdMolStandardize.ChargeParent(molecule)
            if not parent.GetNumAtoms():
                continue
            Chem.RemoveStereochemistry(parent)
            parent = rdMolStandardize.TautomerEnumerator().Canonicalize(parent)
            key = Chem.MolToSmiles(parent)
            if key:
                structures[raw] = (Chem.MolToSmiles(molecule), key,
                                   MurckoScaffold.MurckoScaffoldSmiles(mol=parent) or "<acyclic>")
    result = frame.copy()
    for field, position in (("canonical_structure", 0), ("structural_group", 1), ("scaffold", 2)):
        result[field] = result[smiles].map(
            {key: value[position] for key, value in structures.items()}
        ).where(eligible)
    aliases = result["treatment"].str.strip().str.casefold()
    observed = pd.DataFrame({"alias": aliases, "group": result["structural_group"]}).dropna()
    conflicting_aliases = observed.groupby("alias")["group"].nunique().gt(1)
    ambiguous = set(observed.loc[observed["alias"].isin(conflicting_aliases[conflicting_aliases].index), "group"])
    # Withhold structural groups that also occur in known compound controls.
    control_groups = set(result.loc[result["cohort"].eq("control"), "structural_group"].dropna())
    query = result["cohort"].eq("compound")
    blocked = query & (result["structural_group"].isna()
                       | result["structural_group"].isin(ambiguous | control_groups))
    result.loc[blocked, "cohort"] = "compound_unresolved"
    return result, {
        "valid_distinct_input_structures": len(structures),
        "invalid_or_empty_distinct_input_structures": int(frame.loc[eligible, smiles].nunique()) - len(structures),
        "ambiguous_treatment_aliases": int(conflicting_aliases.sum()),
        "groups_seen_in_known_controls": len(control_groups),
        "query_wells_withheld": int(blocked.sum()),
        "retained_query_structural_groups": int(result.loc[result["cohort"].eq("compound"), "structural_group"].nunique()),
    }


def verified_query_dose(frame):
    """Annotate µM dose only after local field and comparability review."""
    query = frame["cohort"].eq("compound")
    dose = pd.to_numeric(frame["concentration"], errors="coerce").astype(float)
    positive = query & np.isfinite(dose) & dose.gt(0)
    frame.loc[query, "dose_status"] = "invalid"
    frame.loc[query & frame["concentration"].isna(), "dose_status"] = "missing"
    frame.loc[query & dose.eq(0), "dose_status"] = "zero"
    frame.loc[positive, "dose_status"] = "positive"
    frame.loc[positive, "log10_dose_um"] = np.log10(dose[positive])


def reference_profiles(path, frame, gene, batch_rows=1024):
    """Aggregate verified query-guide wells by gene in the original embedding space."""
    reference = frame.loc[frame["cohort"].eq("crispr") & frame[gene].notna(), ["well_id", gene]]
    mapping = reference.set_index("well_id")[gene].to_dict()
    sums = {}
    counts = defaultdict(int)
    seen = set()
    for labels, values in phase05_batches(path, mapping, batch_rows):
        for key, vector in zip(labels, values):
            if key in seen:
                raise ValueError("Repeated reference well.")
            seen.add(key)
            name = mapping[key]
            sums[name] = sums.get(name, 0.0) + vector
            counts[name] += 1
    if seen != set(mapping):
        raise ValueError("Missing embedding rows for mapped reference wells.")
    return {name: (sums[name] / counts[name], counts[name]) for name in sorted(counts)}


def molecule_features(structures):
    """Compute fixed descriptors and Morgan bit vectors for authorized structures."""
    from rdkit import Chem
    from rdkit.Chem import Descriptors, rdFingerprintGenerator

    generator = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)
    result = {}
    for structure in sorted(set(structures)):
        molecule = Chem.MolFromSmiles(structure)
        if molecule is None:
            raise ValueError("A resolved structure failed revalidation.")
        result[structure] = (
            [Descriptors.MolWt(molecule), Descriptors.MolLogP(molecule),
             Descriptors.TPSA(molecule), Descriptors.NumHDonors(molecule), Descriptors.NumHAcceptors(molecule)],
            generator.GetFingerprintAsNumPy(molecule),
        )
    return result


def fit_fold_projection(matrix, train_mask, components=16, select_features=128, seed=42):
    """Fit variance selection, scaling and PCA solely on an explicit train fold."""
    from sklearn.decomposition import PCA
    from sklearn.preprocessing import StandardScaler

    values = np.asarray(matrix, dtype=np.float64)
    mask = np.asarray(train_mask, dtype=bool)
    if values.ndim != 2 or mask.shape != (len(values),) or mask.sum() < 2 or not np.isfinite(values).all():
        raise ValueError("Need finite aligned features and at least two training rows.")
    train = values[mask]
    variances = train.var(axis=0)
    keep = np.argsort(-variances, kind="stable")[:select_features]
    keep = keep[variances[keep] > 0]
    if not len(keep) or components < 1:
        raise ValueError("No variable training dimensions or invalid projection limit.")
    scaler = StandardScaler().fit(train[:, keep])
    pca = PCA(n_components=min(components, len(keep), len(train) - 1),
              svd_solver="randomized", random_state=seed).fit(scaler.transform(train[:, keep]))
    return keep, scaler, pca



def export_reference_wells(path, frame, output, gene=None, batch_rows=1024):
    """Preserve query-guide wells in the original feature space for future review."""
    columns = ["well_id", "treatment"] + ([gene] if gene else [])
    references = frame.loc[frame["cohort"].eq("crispr"), columns].set_index("well_id")
    selected = set(references.index)
    if not selected:
        return 0
    destination = Path(output)
    if destination.exists():
        raise FileExistsError(destination)
    observed = set()
    with tempfile.TemporaryDirectory(dir=destination.parent) as scratch:
        partial = Path(scratch) / "references.parquet"
        writer = None
        try:
            for keys, values in phase05_batches(path, selected, batch_rows):
                if observed.intersection(keys) or len(keys) != len(set(keys)):
                    raise ValueError("Duplicate reference well in the embedding input.")
                observed.update(keys)
                rows = references.loc[list(keys)]
                table = pa.table({
                    "well_id": list(keys), "raw_treatment": pa.array(rows["treatment"], type=pa.string()),
                    "reported_gene": pa.array(rows[gene], type=pa.string()) if gene
                    else pa.nulls(len(keys), type=pa.string()),
                    "embedding": pa.FixedSizeListArray.from_arrays(
                        pa.array(values.astype(np.float32).ravel()), values.shape[1],
                    ),
                })
                if writer is None:
                    writer = pq.ParquetWriter(partial, table.schema)
                writer.write_table(table)
            if observed != selected:
                raise ValueError("Missing reference well embeddings.")
        finally:
            if writer is not None:
                writer.close()
        partial.rename(destination)
    return len(observed)
