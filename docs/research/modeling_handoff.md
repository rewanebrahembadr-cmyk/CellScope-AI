# Modeling artifact reproducibility

Modeling artifact inputs are supplied separately by an authorized data custodian. Use the versioned manifest to verify checksums and available artifacts before running the modeling notebook.

Load each Parquet with pandas or PyArrow. Join morphology_features to
processed_compounds or processed_crispr on well_id with one-to-one validation.
Use feature_dictionary.json for the original 384-feature ordering. The one
morphology table contains both modalities in the original space. Gene means
from verified query-guide wells use that same space. Apply any fitted transform
to both sides of a comparison, or use both original-space profiles. Fit
supervised transformations and feature selection inside each training fold.

Join molecular_features on canonical_structure and dose_features on well_id.
Structural groups are conservative chemical split groups. Raw treatment strings
and canonical SMILES do not establish a registry ID. Read dose_status first; a
raw concentration can be retained when log-dose is unavailable. The split CSV
is the assignment for this package. Keep every structural group together.
Reconstruct using the approved source revision, grouping rules and seed 42.
Matching only split totals cannot prove historical assignment identity.
Use scaffold_groups.csv for a separate future scaffold holdout.

Read reference_coverage.json before using annotations. Where mappings are
available, mapped_interactions contains provider measurements, not a modeled
binary label. Supervised eligibility requires review of endpoint, value,
assay context, exact identity and the candidate policy. No labels are inferred
for missing pairs. Pretraining exposure and unresolved replicate lineage
remain separate limitations.
