"""Guarded Phase 05 preparation of compound well features."""

import json
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq


def phase05_metadata(metadata, well_type, cohort_map, compound_id, plate, replicate, smiles=None, reference_control_types=()):
    """Use approved exact cohort labels and identity fields without mutating input."""
    columns = [well_type, compound_id, plate, replicate] + ([smiles] if smiles else [])
    if len(set(columns)) != len(columns) or set(columns) - set(metadata.columns):
        raise ValueError("Provide distinct, verified metadata fields for Phase 05.")
    if not cohort_map or not set(cohort_map.values()) <= {"compound", "crispr", "control"}:
        raise ValueError("Map each verified well type to compound, crispr, or control.")
    frame = metadata.copy()
    if frame["well_id"].isna().any() or not frame["well_id"].is_unique:
        raise ValueError("Phase 05 requires unique, nonmissing well IDs.")
    frame["cohort"] = frame[well_type].map(cohort_map)
    if frame["cohort"].isna().any():
        raise ValueError("The approved well type map must cover every observed row.")
    compound = frame["cohort"].eq("compound")
    if any(cohort_map.get(label) != "control" for label in reference_control_types):
        raise ValueError("Reference control labels must map to the control cohort.")
    frame["reference_control"] = frame[well_type].isin(reference_control_types)
    if frame.loc[compound, [compound_id, replicate, "experiment_name", plate]].isna().any().any():
        raise ValueError("Compound wells need verified identities, replicate groups and plates.")
    frame["experiment_plate"] = [
        json.dumps([experiment, local_plate], ensure_ascii=False)
        if pd.notna(experiment) and pd.notna(local_plate) else None
        for experiment, local_plate in zip(frame["experiment_name"], frame[plate])
    ]
    numeric = pd.to_numeric(frame["concentration"], errors="coerce").astype(float)
    positive = compound & np.isfinite(numeric) & numeric.gt(0)
    frame["log10_dose_um"] = np.nan
    frame.loc[positive, "log10_dose_um"] = np.log10(numeric[positive])
    frame["dose_status"] = np.select(
        [~compound, frame["concentration"].isna(), positive, compound & numeric.eq(0)],
        ["not_applicable", "missing", "positive", "zero"], default="invalid",
    )
    frame["canonical_structure"] = None
    frame["scaffold"] = None
    if smiles:
        from rdkit import Chem, rdBase
        from rdkit.Chem.Scaffolds import MurckoScaffold

        structures = {}
        with rdBase.BlockLogs():
            for value in frame.loc[compound, smiles].dropna().unique():
                molecule = Chem.MolFromSmiles(value)
                if molecule is not None and molecule.GetNumAtoms():
                    structures[value] = (
                        Chem.MolToSmiles(molecule),
                        MurckoScaffold.MurckoScaffoldSmiles(mol=molecule) or "<acyclic>",
                    )
        for field, position in (("canonical_structure", 0), ("scaffold", 1)):
            frame.loc[compound, field] = frame.loc[compound, smiles].map(
                {raw: item[position] for raw, item in structures.items()}
            )
        matched = frame.loc[compound, [compound_id, "canonical_structure"]].dropna()
        if (matched.groupby(compound_id)["canonical_structure"].nunique().gt(1).any()
                or matched.groupby("canonical_structure")[compound_id].nunique().gt(1).any()):
            raise ValueError("Approved compound IDs and canonical structures disagree. Resolve aliases first.")
    return frame


def phase05_split(frame, compound_id, replicate, strategy="compound", seed=42):
    """Split connected compound, replicate and optional scaffold groups."""
    compounds = frame.loc[frame["cohort"].eq("compound")].copy()
    if strategy not in {"compound", "scaffold"} or compounds.empty:
        raise ValueError("Choose compound or scaffold splitting with eligible compound wells.")
    if strategy == "scaffold" and compounds["scaffold"].isna().any():
        raise ValueError("Scaffold splitting requires a valid authorized scaffold for each compound well.")
    parents = {value: value for value in compounds[compound_id].unique()}

    def root(node):
        while parents[node] != node:
            parents[node] = parents[parents[node]]
            node = parents[node]
        return node

    fields = ([replicate] if replicate else []) + (["scaffold"] if strategy == "scaffold" else [])
    for field in fields:
        for _, group in compounds.groupby(field):
            identities = group[compound_id].unique()
            anchor = identities[0]
            for identity in identities[1:]:
                parents[root(identity)] = root(anchor)
    groups = defaultdict(list)
    for identity in sorted(parents):
        groups[root(identity)].append(identity)
    if len(groups) < 3:
        raise ValueError("At least three independent compound components are required.")
    components = sorted(groups.values(), key=lambda group: group[0])
    rng = np.random.default_rng(seed)
    order = rng.permutation(len(components))
    holdout = min(max(1, round(0.15 * len(components))), (len(components) - 1) // 2)
    assignment = {}
    for i, index in enumerate(order):
        split = "test" if i < holdout else "validation" if i < 2 * holdout else "train"
        assignment.update({identity: split for identity in components[index]})
    compounds["split"] = compounds[compound_id].map(assignment)
    for field in [compound_id, *fields]:
        if compounds.groupby(field)["split"].nunique().gt(1).any():
            raise ValueError(f"Leakage detected for {field}.")
    return compounds


def phase05_batches(path, keys, batch_rows):
    """Yield only selected well keys and their finite original feature vectors."""
    with pq.ParquetFile(path) as parquet:
        names = [name for name in parquet.schema_arrow.names if name.startswith("feature_")]
        if not names:
            raise ValueError("No embedding feature columns found.")
        for batch in parquet.iter_batches(
            columns=["well_id", *names], batch_size=batch_rows, use_threads=False,
        ):
            matches = [(i, key) for i, key in enumerate(batch.column(0).to_pylist()) if key in keys]
            if not matches:
                continue
            selection, labels = zip(*matches)
            matrix = np.column_stack([
                column.to_numpy(zero_copy_only=False)[list(selection)] for column in batch.columns[1:]
            ]).astype(np.float64)
            if not np.isfinite(matrix).all():
                raise ValueError("Nonfinite embeddings require review before Phase 05.")
            yield labels, matrix


def prepare_phase05(path, frame, compounds, output, alternative="none", batch_rows=1024, fitted_parameters=None):
    """Fit train-only statistics and optionally write bounded transformed Parquet."""
    if alternative not in {"none", "global_control", "plate_control"}:
        raise ValueError("Choose none, global_control, or plate_control normalization.")
    index = compounds.set_index("well_id")
    training = set(index.index[index["split"].eq("train")])
    plate_splits = index.groupby("experiment_plate")["split"].agg(set)
    training_plates = {plate for plate, splits in plate_splits.items() if splits == {"train"}}
    control_plates = frame.loc[
        frame["reference_control"] & frame["experiment_plate"].isin(training_plates)
    ].set_index("well_id")["experiment_plate"].to_dict()
    centers = {}
    global_center = 0.0
    control_wells = 0
    if alternative != "none":
        sums = {}
        counts = Counter()
        seen = set()
        for keys, values in phase05_batches(path, control_plates, batch_rows):
            for key, row in zip(keys, values):
                if key in seen:
                    raise ValueError("Repeated training control well.")
                seen.add(key)
                plate = control_plates[key]
                sums[plate] = sums.get(plate, 0.0) + row
                counts[plate] += 1
        if not counts or seen != set(control_plates):
            raise ValueError("Control normalization requires complete training-exclusive controls.")
        control_wells = sum(counts.values())
        global_center = sum(sums.values()) / control_wells
        if alternative == "plate_control":
            centers = {plate: totals / counts[plate] for plate, totals in sums.items() if counts[plate] >= 2}

    def centered(keys, values):
        if alternative == "none":
            return values
        offsets = [centers.get(index.at[key, "experiment_plate"], global_center) for key in keys]
        return values - np.asarray(offsets)

    count = 0
    mean = spread = 0.0
    norm_sum = norm_square = 0.0
    observed_training = set()
    for keys, values in phase05_batches(path, training, batch_rows):
        if observed_training.intersection(keys) or len(set(keys)) != len(keys):
            raise ValueError("Repeated training compound well.")
        observed_training.update(keys)
        adjusted = centered(keys, values)
        norms = np.linalg.norm(adjusted, axis=1)
        norm_sum += float(norms.sum())
        norm_square += float(np.square(norms).sum())
        delta = adjusted.mean(axis=0) - mean
        total = count + len(keys)
        spread = spread + np.square(adjusted - adjusted.mean(axis=0)).sum(axis=0)
        spread += np.square(delta) * count * len(keys) / total
        mean = mean + delta * len(keys) / total
        count = total
    if count < 2 or observed_training != training:
        raise ValueError("At least two complete, unique training wells are required.")
    scale = np.sqrt(spread / count)
    constant = int((scale == 0).sum())
    scale[scale == 0] = 1.0
    norm_mean = norm_sum / count
    norm_sd = np.sqrt(max(0.0, norm_square / count - norm_mean**2))
    totals = defaultdict(Counter)
    observed = set()
    selected_wells = set(index.index)

    def transform(writer_path):
        writer = None
        try:
            for keys, values in phase05_batches(path, selected_wells, batch_rows):
                if observed.intersection(keys) or len(set(keys)) != len(keys):
                    raise ValueError("Repeated compound well during transformation.")
                observed.update(keys)
                adjusted = centered(keys, values)
                scaled = ((adjusted - mean) / scale).astype(np.float32)
                if not np.isfinite(scaled).all():
                    raise ValueError("Transformed vectors contain nonfinite values.")
                norms = np.linalg.norm(adjusted, axis=1)
                flags = abs(norms - norm_mean) > 5 * norm_sd if norm_sd else np.zeros(len(keys), bool)
                details = index.loc[list(keys)]
                for split in ("train", "validation", "test"):
                    mask = details["split"].eq(split).to_numpy()
                    totals[split]["wells"] += int(mask.sum())
                    totals[split]["outlier_flags"] += int(flags[mask].sum())
                    totals[split]["raw_zero_vectors"] += int((values[mask] == 0).all(axis=1).sum())
                    totals[split]["scaled_zero_vectors"] += int((scaled[mask] == 0).all(axis=1).sum())
                    if alternative == "plate_control":
                        totals[split]["global_control_fallback_wells"] += int(
                            (~details.loc[mask, "experiment_plate"].isin(centers)).sum()
                        )
                if writer_path is not None:
                    table = pa.table({
                        "well_id": list(keys), "split": details["split"].tolist(),
                        "log10_dose_um": pa.array(details["log10_dose_um"], from_pandas=True),
                        "dose_status": details["dose_status"].tolist(), "outlier_flag": flags,
                        "embedding": pa.FixedSizeListArray.from_arrays(pa.array(scaled.ravel()), scaled.shape[1]),
                    })
                    if writer is None:
                        writer = pq.ParquetWriter(writer_path, table.schema)
                    writer.write_table(table)
            if observed != set(index.index):
                raise ValueError("Compound wells are missing embeddings.")
        finally:
            if writer is not None:
                writer.close()

    if output is None:
        transform(None)
    else:
        output = Path(output)
        if output.exists():
            raise FileExistsError(output)
        with tempfile.TemporaryDirectory(dir=output.parent) as staging:
            partial = Path(staging) / "processed.parquet"
            transform(partial)
            partial.rename(output)
    if fitted_parameters is not None:
        fitted_parameters.update({
            "fit_partition": "train", "normalization": alternative,
            "feature_mean": mean.tolist(), "feature_scale": scale.tolist(),
            "global_control_center": np.asarray(global_center).tolist(),
            "plate_control_centers": {plate: center.tolist() for plate, center in centers.items()},
            "train_norm_mean": float(norm_mean), "train_norm_std": float(norm_sd),
        })
    return {
        "retained_compound_wells": len(observed), "training_wells_fitted": count,
        "training_control_wells_fitted": control_wells, "constant_training_features": constant,
        "control_centered_training_plates": len(centers), "normalization": alternative,
        "before_cohorts": frame["cohort"].value_counts().to_dict(),
        "dose_status_by_cohort": pd.crosstab(frame["cohort"], frame["dose_status"]).to_dict(orient="index"),
        "after_by_split": {key: dict(value) for key, value in totals.items()},
    }
