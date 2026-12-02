"""Bounded exploratory analyses of well-level morphology."""

from itertools import combinations

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from scipy.stats import chi2_contingency, rankdata


def cohort_labels(metadata):
    """Separate provisional provider controls from raw perturbation classes."""
    treatment = metadata["treatment"]
    kind = metadata["perturbation_type"].fillna("Other").where(
        metadata["perturbation_type"].isin(["COMPOUND", "CRISPR"]), "Other"
    )
    suffix = treatment.str.endswith("_control", na=False)
    return kind.mask(suffix, kind + " suffix control").mask(
        treatment.eq("EMPTY_control").fillna(False), "EMPTY control"
    )


def metadata_profile(metadata):
    """Report literal schema, missingness, and plate-by-type associations."""
    cohort = cohort_labels(metadata)
    dictionary = pd.DataFrame({
        "dtype": metadata.dtypes.astype(str),
        "observed": metadata.notna().sum(), "distinct_nonmissing": metadata.nunique(),
    })
    missing = metadata.isna().groupby(cohort).sum()
    experiment = pd.crosstab(metadata["experiment_name"], cohort)
    treatments = {
        label: metadata.loc[cohort.eq(label), "treatment"].value_counts()
        for label in ("COMPOUND", "CRISPR")
    }
    return dictionary, missing, cohort.value_counts(), experiment, treatments


def categorical_association(table):
    """Descriptive Cramér's V and expected-count diagnostic for a two-way table."""
    values = table.to_numpy()
    if min(values.shape, default=0) < 2:
        return None
    chi2, _, _, expected = chi2_contingency(values, correction=False)
    return {
        "cramers_v": float(np.sqrt(chi2 / (values.sum() * (min(values.shape) - 1)))),
        "fraction_expected_below_five": float((expected < 5).mean()),
    }


def sample_well_embeddings(path, metadata, batch_rows=1024, cap=6000, seed=42):
    """Read one seeded uniform sample from a verified one-to-one well join."""
    keys = metadata["well_id"]
    if keys.isna().any() or not keys.is_unique or cap < 1 or batch_rows < 1:
        raise ValueError("Advanced EDA requires unique nonmissing metadata wells and positive limits.")
    selected = metadata.sample(n=min(cap, len(metadata)), random_state=seed).reset_index(drop=True)
    positions = {key: index for index, key in enumerate(selected["well_id"])}
    with pq.ParquetFile(path) as parquet:
        features = [name for name in parquet.schema_arrow.names if name.startswith("feature_")]
        matrix = np.empty((len(selected), len(features)), dtype=np.float32)
        observed = np.zeros(len(selected), dtype=bool)
        for batch in parquet.iter_batches(
            batch_size=batch_rows, columns=["well_id", *features], use_threads=False,
        ):
            pairs = [(i, positions[key]) for i, key in enumerate(batch.column(0).to_pylist())
                     if key in positions]
            if not pairs:
                continue
            source_rows, target_rows = np.asarray(pairs).T
            if observed[target_rows].any() or len(set(target_rows)) != len(target_rows):
                raise ValueError("A sampled well has multiple embedding rows.")
            for j, column in enumerate(batch.columns[1:]):
                matrix[target_rows, j] = column.to_numpy(zero_copy_only=False)[source_rows]
            observed[target_rows] = True
    if not observed.all():
        raise ValueError("Some sampled metadata wells have no embedding row.")
    return selected, matrix


def embedding_profile(matrix):
    """Measure sample moments, correlation and robust norm flags."""
    finite = np.isfinite(matrix).all(axis=1)
    values = matrix[finite].astype(np.float64)
    if len(values) < 3:
        raise ValueError("At least three finite vectors are needed for advanced EDA.")
    variance = values.var(axis=0, ddof=1)
    active = variance > 0
    correlation = (np.atleast_2d(np.corrcoef(values[:, active], rowvar=False))
                   if active.sum() >= 2 else np.empty((0, 0)))
    norms = np.linalg.norm(values, axis=1)
    median = np.median(norms)
    mad = np.median(np.abs(norms - median))
    flags = np.abs(norms - median) > 5 * 1.4826 * mad if mad > 0 else None
    return finite, values, variance, correlation, norms, flags


def exploratory_projection(values, seed=42, include_umap=True):
    """Fit EDA-only PCA and optional single-worker UMAP on the bounded sample."""
    from sklearn.decomposition import PCA

    n = min(30, *values.shape)
    if n < 2 or not np.any(values.var(axis=0) > 0):
        raise ValueError("PCA requires at least two features and nonconstant vectors.")
    pca = PCA(n_components=n, svd_solver="randomized", random_state=seed)
    scores = pca.fit_transform(values)
    result = {"scores": scores, "variance_ratio": pca.explained_variance_ratio_, "umap": None}
    if include_umap and len(values) >= 10 and np.count_nonzero(pca.explained_variance_) >= 2:
        from umap import UMAP

        result["umap"] = UMAP(
            n_neighbors=min(15, len(values) - 1), random_state=seed, n_jobs=1,
            low_memory=True, init="random",
        ).fit_transform(scores)
    return result


def centroid_fraction(scores, groups):
    """Fraction of multivariate sum of squares explained by group centroids."""
    codes, labels = pd.factorize(groups)
    if len(labels) < 2 or (codes < 0).any():
        return None
    centered = scores - scores.mean(axis=0)
    denominator = np.square(centered).sum()
    if denominator <= 0:
        return None
    sums = np.zeros((len(labels), scores.shape[1]))
    np.add.at(sums, codes, centered)
    return float((np.square(sums).sum(axis=1) / np.bincount(codes)).sum() / denominator)


def control_batch_effect(metadata, scores, plate_col=None, seed=42, draws=199):
    """Describe experiment separation and test nested plate effects within experiments."""
    mask = cohort_labels(metadata).eq("EMPTY control").to_numpy(dtype=bool)
    controls = metadata.loc[mask].reset_index(drop=True)
    values = scores[mask]
    eligible = controls["experiment_name"].notna()
    eligible &= controls["experiment_name"].map(controls["experiment_name"].value_counts()).ge(2)
    experiment_eta = centroid_fraction(values[eligible], controls.loc[eligible, "experiment_name"])
    results = {"empty_control_wells": int(mask.sum()), "experiment_eta_squared": experiment_eta,
               "plate_eta_squared": None, "plate_permutation_p": None, "plate_wells": 0}
    if plate_col is None:
        return results
    frame = controls[["experiment_name", plate_col]].copy()
    frame["position"] = np.arange(len(frame))
    frame = frame.dropna()
    frame = frame[frame.groupby(["experiment_name", plate_col])[plate_col].transform("size") >= 2]
    frame = frame[frame.groupby("experiment_name")[plate_col].transform("nunique") >= 2]
    if frame.empty:
        return results
    frame = frame.reset_index(drop=True)
    selected = values[frame["position"]].copy()
    blocks = list(frame.groupby("experiment_name").indices.values())
    for block in blocks:
        selected[block] -= selected[block].mean(axis=0)
    labels = pd.factorize(pd.MultiIndex.from_frame(frame[["experiment_name", plate_col]]))[0]
    observed = centroid_fraction(selected, labels)
    if observed is None:
        return results
    rng = np.random.default_rng(seed)
    exceed = 0
    for _ in range(draws):
        shuffled = labels.copy()
        for block in blocks:
            shuffled[block] = rng.permutation(shuffled[block])
        exceed += centroid_fraction(selected, shuffled) >= observed - 1e-12
    results.update(plate_eta_squared=observed, plate_permutation_p=(exceed + 1) / (draws + 1),
                   plate_wells=len(frame))
    return results


def cluster_summary(effects, seed=42, draws=999):
    """Estimate the cluster-weighted mean, percentile CI and sign-flip p-value."""
    values = np.asarray(effects, dtype=float)
    if len(values) < 3:
        return {"clusters": len(values), "mean": None, "ci95": None, "sign_flip_p": None}
    rng = np.random.default_rng(seed)
    means = np.array([rng.choice(values, len(values), replace=True).mean() for _ in range(draws)])
    observed = values.mean()
    extreme = sum(abs((values * rng.choice([-1, 1], len(values))).mean()) >= abs(observed)
                  for _ in range(draws))
    return {"clusters": len(values), "mean": float(observed),
            "ci95": np.quantile(means, [0.025, 0.975]).tolist(),
            "sign_flip_p": (extreme + 1) / (draws + 1)}


def dose_morphology(metadata, values, compound_col, seed=42):
    """Relate differences in reported dose to differences in phenotype centroids."""
    frame = metadata.loc[cohort_labels(metadata).eq("COMPOUND")].copy()
    frame["_dose"] = pd.to_numeric(frame["concentration"], errors="coerce").astype(float)
    frame = frame[np.isfinite(frame["_dose"]) & frame["_dose"].gt(0)]
    effects = {}
    for (compound, _), group in frame.groupby([compound_col, "experiment_name"]):
        by_dose = list(group.groupby("_dose"))
        if not 3 <= len(by_dose) <= 20:
            continue
        doses = np.log10([dose for dose, _ in by_dose])
        centers = np.array([values[rows.index].mean(axis=0) for _, rows in by_dose])
        distances = np.linalg.norm(centers, axis=1)
        if (distances == 0).any():
            continue
        centers /= distances[:, None]
        left, right = np.array(list(combinations(range(len(doses)), 2))).T
        gaps = np.abs(doses[left] - doses[right])
        morphology = 1 - (centers[left] * centers[right]).sum(axis=1)
        if np.ptp(gaps) > 0 and np.ptp(morphology) > 0:
            effect = np.corrcoef(rankdata(gaps), rankdata(morphology))[0, 1]
            effects.setdefault(compound, []).append(float(effect))
    return cluster_summary([np.mean(group) for group in effects.values()], seed)


def replicate_consistency(metadata, values, group_col, identity_col, seed=42):
    """Compare same-group cosine to a different identity within a matched context."""
    rng = np.random.default_rng(seed)
    frame = metadata[[group_col, identity_col, "experiment_name", "perturbation_type",
                      "concentration"]].copy()
    frame = frame[~cohort_labels(metadata).str.contains("control", case=False)]
    norm = np.linalg.norm(values, axis=1)
    frame = frame.loc[norm[frame.index] > 0].dropna(
        subset=[group_col, identity_col, "experiment_name", "perturbation_type"]
    )
    # CRISPR dose is commonly absent and remains a distinct matching stratum.
    context = ["experiment_name", "perturbation_type", "concentration"]
    effects = {}
    for _, block in frame.groupby(context, dropna=False):
        for _, group in block.groupby(group_col):
            if len(group) < 2 or group[identity_col].nunique() != 1:
                continue
            identity = group[identity_col].iloc[0]
            other = block.loc[block[identity_col].ne(identity) & block[group_col].ne(group[group_col].iloc[0])]
            if other.empty:
                continue
            a, b = rng.choice(group.index, 2, replace=False)
            c = rng.choice(other.index)
            observed = np.dot(values[a], values[b]) / (norm[a] * norm[b])
            comparison = np.dot(values[a], values[c]) / (norm[a] * norm[c])
            effects.setdefault(identity, []).append(float(observed - comparison))
    return cluster_summary([np.mean(group) for group in effects.values()], seed)


def structure_profile(metadata, smiles_col):
    """Summarize descriptors and Murcko scaffolds from permitted structure strings."""
    from rdkit import Chem, rdBase
    from rdkit.Chem import Descriptors
    from rdkit.Chem.Scaffolds import MurckoScaffold

    smiles = metadata.loc[cohort_labels(metadata).eq("COMPOUND"), smiles_col].dropna().unique()
    with rdBase.BlockLogs():
        molecules = [Chem.MolFromSmiles(value) for value in smiles]
    valid = {Chem.MolToSmiles(mol): mol for mol in molecules if mol is not None and mol.GetNumAtoms()}
    scaffolds = [MurckoScaffold.MurckoScaffoldSmiles(mol=mol) for mol in valid.values()]
    return ({
        "distinct_input_strings": len(smiles), "unique_canonical_molecules": len(valid),
        "invalid_input_strings": sum(mol is None or not mol.GetNumAtoms() for mol in molecules),
        "unique_nonempty_scaffolds": len(set(scaffolds) - {""}), "acyclic_molecules": scaffolds.count(""),
    }, np.array([(Descriptors.MolWt(mol), Descriptors.MolLogP(mol)) for mol in valid.values()]))


def group_aware_wells(frame, parent_cols, strata_cols, cap, per_stratum,
                      min_strata=1, min_wells=1, max_strata=20, seed=42, truncate_strata=False):
    """Allocate bounded wells to eligible parent groups and their nested strata."""
    if min(cap, per_stratum, min_strata, min_wells) < 1 or max_strata < min_strata:
        raise ValueError("Invalid group-aware sampling limits.")
    fields = list(dict.fromkeys(parent_cols + strata_cols))
    eligible = frame.dropna(subset=fields).sample(frac=1, random_state=seed)
    eligible = eligible[eligible.groupby(fields, sort=False)["well_id"].transform("size") >= min_wells]
    eligible = eligible[eligible.groupby(fields, sort=False).cumcount() < per_stratum]
    selected = []
    eligible_parents = sampled_parents = 0
    remaining = cap
    for _, parent in eligible.groupby(parent_cols, sort=False):
        strata = list(parent.groupby(strata_cols, sort=False)) if strata_cols else [(None, parent)]
        if len(strata) > max_strata and truncate_strata:
            parent = pd.concat([stratum for _, stratum in strata[:max_strata]])
            strata = strata[:max_strata]
        if not min_strata <= len(strata) <= max_strata:
            continue
        eligible_parents += 1
        size = len(parent)
        if size <= remaining:
            selected.append(parent)
            remaining -= size
            sampled_parents += 1
    result = pd.concat(selected, ignore_index=True) if selected else frame.iloc[:0].copy()
    return result, {"eligible_groups": eligible_parents, "sampled_groups": sampled_parents,
                    "sampled_wells": len(result)}


def sampling_coverage(frame, groups):
    """Compare observed metadata units across the full population and selected subsets."""
    def counts(subset):
        group = cohort_labels(subset)
        dose = subset.loc[group.eq("COMPOUND"),
                          ["experiment_name", "treatment", "concentration"]].dropna()
        return {
            "wells": len(subset), "experiments": int(subset["experiment_name"].nunique()),
            "raw_compound_treatments": int(subset.loc[group.eq("COMPOUND"), "treatment"].nunique()),
            "raw_crispr_treatments": int(subset.loc[group.eq("CRISPR"), "treatment"].nunique()),
            "reported_dose_strata": len(dose.drop_duplicates()),
            "empty_control_wells": int(group.eq("EMPTY control").sum()),
        }

    result = {"full_metadata": counts(frame)}
    result.update({name: counts(subset) for name, subset in groups.items()})
    return result


def targeted_morphology(path, metadata, uniform, batch_rows, cap, seed, plate_col=None,
                        dose_compound=None, replicate_groups=None, replicate_identity=None):
    """Run separate coverage-aware contrasts with a single projected Parquet pass."""
    cohorts = cohort_labels(metadata)
    selections = {}
    diagnostics = {}

    def select(name, frame, parents, strata, **limits):
        selections[name], diagnostics[name] = group_aware_wells(
            frame, parents, strata, cap, seed=seed, **limits
        )

    controls = metadata.loc[cohorts.eq("EMPTY control")]
    select("experiment_controls", controls, ["experiment_name"], [], per_stratum=24,
           min_wells=2)
    if plate_col:
        select("plate_controls", controls, ["experiment_name"], [plate_col],
               per_stratum=8, min_strata=2, min_wells=2, max_strata=96, truncate_strata=True)
    if dose_compound:
        compounds = metadata.loc[cohorts.eq("COMPOUND")].copy()
        compounds["concentration"] = pd.to_numeric(
            compounds["concentration"], errors="coerce"
        ).astype(float)
        compounds = compounds[np.isfinite(compounds["concentration"]) & compounds["concentration"].gt(0)]
        select("dose_morphology", compounds, [dose_compound, "experiment_name"], ["concentration"],
               per_stratum=4, min_strata=3)
    for name, field in (replicate_groups or {}).items():
        if not field or not replicate_identity:
            continue
        if field == replicate_identity:
            raise ValueError("Replicate group and identity must be different fields.")
        frame = metadata.loc[cohorts.isin(["COMPOUND", "CRISPR"])].copy()
        frame["_match_dose"] = frame["concentration"].fillna("<missing>")
        parents = ["experiment_name", "perturbation_type", "_match_dose"]
        strata = [replicate_identity, field]
        select(name, frame, parents, strata, per_stratum=3, min_strata=2, min_wells=2,
               max_strata=96, truncate_strata=True)

    coverage = sampling_coverage(metadata, {"uniform_projection": uniform, **selections})
    picked = set().union(*(set(frame["well_id"]) for frame in selections.values()))
    contrasts = {}
    batch = {"experiment_eta_squared": None, "plate_eta_squared": None,
             "plate_permutation_p": None, "plate_wells": 0}
    if picked:
        rows, matrix = sample_well_embeddings(
            path, metadata[metadata["well_id"].isin(picked)], batch_rows, len(picked), seed
        )
        finite = np.isfinite(matrix).all(axis=1)
        for name, frame in selections.items():
            keep = finite & rows["well_id"].isin(frame["well_id"]).to_numpy(dtype=bool)
            part = rows.loc[keep].reset_index(drop=True)
            values = matrix[keep].astype(np.float64)
            diagnostics[name]["finite_wells"] = len(part)
            if len(part) < 2:
                continue
            if name == "experiment_controls":
                measured = control_batch_effect(part, values, seed=seed)
                batch["experiment_eta_squared"] = measured["experiment_eta_squared"]
            elif name == "plate_controls":
                measured = control_batch_effect(part, values, plate_col, seed)
                for key in ("plate_eta_squared", "plate_permutation_p", "plate_wells"):
                    batch[key] = measured[key]
            elif name == "dose_morphology":
                contrasts[name] = dose_morphology(part, values, dose_compound, seed)
            else:
                contrasts[name] = replicate_consistency(
                    part, values, replicate_groups[name], replicate_identity, seed
                )
    return {"coverage": coverage, "sampling": diagnostics, "control_batch": batch,
            "contrasts": contrasts, "unique_targeted_wells": len(picked)}
