"""Runtime version checks and non-overwriting report folders for the notebook."""

import json
from pathlib import Path

from packaging.version import InvalidVersion, Version


def restart_packages(pins, loaded_modules, roots, distribution_version):
    """Identify packages whose live module may differ from its on-disk installation."""
    def matches(value, expected):
        try:
            return Version(str(value)) == Version(expected)
        except InvalidVersion:
            return False

    restart = []
    for package, root in roots.items():
        loaded = loaded_modules.get(root)
        if loaded is not None and (
            not matches(getattr(loaded, "__version__", None), pins[package])
            or not matches(distribution_version(package), pins[package])
        ):
            restart.append(package)
    return restart


def allocate_report_part(root, name):
    """Allocate a sequential version, preserving all old directories."""
    if name not in {"Part_01_Data_Audit", "Part_02_Advanced_EDA",
                    "Part_03_Scientific_EDA_Completion", "Part_04_Data_Preprocessing", "Part_05_Feature_Engineering"}:
        raise ValueError("Unknown report part.")
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    for index in range(1, 10000):
        path = root / f"{name}_V{index:02d}"
        try:
            path.mkdir()
        except FileExistsError:
            continue
        return path
    raise RuntimeError("No report version is available.")


def scientific_insights(part, payload):
    """Render only observed results, alongside interpretation and decision gates."""
    findings = payload["results"]
    lines = [f"# {part.replace('_', ' ')}", "", f"Run UTC {payload['completed_utc']}", ""]
    sections = [
        ("Schema and missingness", "cohort_counts", "Cohort missingness heatmap",
         "Separate structural missingness from missing measurements before imputation."),
        ("Raw treatment and experiment composition", "experiment_composition",
         "Treatment coverage histograms and experiment composition",
         "Audit treatment aliases and sparse experiment strata before splitting."),
        ("Compound and CRISPR treatment distributions", "compound_wells_per_raw_treatment",
         "Treatment coverage histograms", "These are labels. Preserve raw values for identity QA."),
        ("CRISPR raw distribution", "crispr_wells_per_raw_treatment",
         "Treatment coverage histograms", "Avoid treating multiple raw guides as independent genes."),
        ("Missing counts by cohort", "missing_counts_by_cohort", "Cohort missingness heatmap",
         "Confirm column semantics and group denominators before applying missing-value rules."),
        ("Embedding distribution, projections and outliers", "embeddings",
         "Variance and norm histograms, correlation, PCA and UMAP density",
         "Inspect flagged profiles and confounders before any exclusion. Refit transformations inside training folds."),
        ("Chemistry and scaffolds", "chemistry", "Authorized structure descriptor histograms",
         "Review salts, isomers and compound identity before scaffold grouping."),
        ("Guide and gene mapping", "guide_coverage", "Guide counts per mapped gene",
         "Review ambiguous guides and keep guide lineage before gene aggregation."),
        ("Reference overlap", "reference_coverage", "Profile overlap bars",
         "Review assay provenance before evaluation. Missing pairs remain unlabeled."),
        ("Nested control batch analysis", "control_batch", "Control batch and sensitivity plots",
         "Compare consistent controls across experiments and preserve batch provenance."),
        ("Uniform dose and replicate contrasts", "exploratory_contrasts",
         "Effect and cluster confidence interval plot", "Sparse uniform groups may give unstable estimates."),
        ("Sampling comparisons", "coverage", "Group coverage and sensitivity plot",
         "Use supported groups and report eligibility, sampling and exclusion denominators."),
        ("Targeted dose and replicate contrasts", "contrasts",
         "Targeted effects and intervals", "Confirm mappings and review sample sensitivity before aggregation."),
    ]
    targeted = part == "Part_03_Scientific_EDA_Completion"
    for label, key, visual, implication in sections:
        if targeted and key not in {"coverage", "control_batch", "contrasts"}:
            continue
        if not targeted and key in {"coverage", "contrasts"}:
            continue
        result = findings.get(key)
        observed = result is not None and result != {}
        lines.extend([f"## {label}", "", f"Method and visualization. {visual}.", "",
                      f"Phase 05 implication. {implication}", ""])
        if observed:
            lines.extend(["Observed aggregates from this execution.", "", "```json",
                          json.dumps(result, indent=2, allow_nan=False), "```", ""])
        else:
            lines.extend(["No result was produced. Check authorization, mappings and coverage.", ""])
    lines.extend(["## Interpretive limitations", "",
                  "All associations are exploratory. Batch, cell state and correlated wells may "
                  "confound the effects. Cluster intervals and permutation tests depend on their "
                  "exchangeability assumptions. No causal or direct-binding conclusion is supported.", ""])
    return "\n".join(lines)
