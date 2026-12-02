# Modeling reproducibility guide

The modeling notebook expects a versioned artifact directory with the data in `02_Data`. Use only data obtained through an authorized route.

## Scientific scope

Prioritize plausible compound–gene associations for follow-up using profiles
from the HUVEC morphology assay. The 384-dimensional OpenPhenom compound
features and gene means share the original feature order. Apply the same
training-fitted transformation to both sides of any transformed comparison.
Morphology can reflect stress or experimental batch. It does not establish
direct binding.

Keep the provided structural groups and their split assignments intact.
Join well-level morphology and dose by well_id and chemistry by
canonical_structure. Read the dose status before using transformed dose.
Review reference_coverage.json and the observed measurements before training.
Candidate IC50 positives require assay, target and identity review. Leave
unknown and unmeasured pairs unlabeled.

## Experiments and deliverables

Run seeded random and cosine retrieval on a fixed candidate gene set and the
same eligible compounds. In addition, implement and compare 3–5 eligible
trained models where defensible supervision exists. Consider regularized
morphology-only, chemistry-only and multimodal baselines before a small
neural variant. Use a dose extension only where supported. Document any
models withheld for coverage or supervision reasons.

Fit preprocessing inside training folds. Tune on validation and open the
held-out test split only after freezing selection and scoring. Report macro
AP, Recall@5/10, MRR, annotation coverage and exclusion counts, compound-level
uncertainty, runtime and modality ablations. Keep scaffold evaluation
separate. Avoid AUROC without a defensible negative class.

Save approved checkpoints, metrics and figures in the corresponding
04_Results subfolders. Use the notebook’s local MLflow tracking directory and
record the protocol, seeds, split revision, dependencies and selected
configuration. Keep labels, feature files and results in authorized storage.
