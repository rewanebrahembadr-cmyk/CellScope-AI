# Provisional audit data dictionary

| Field | Input | Semantics and validation |
| --- | --- | --- |
| well_id | CSV and Parquet | Literal string join key. CSV expects one row per well. Parquet may contain multiple rows per well; report cardinality before aggregation. Missing and unmatched keys are counted separately. |
| treatment | CSV | Raw perturbation label. Preserve strings; avoid implicit aliases or parsing for identity. A suffix of `_control` is a provisional convention requiring provider confirmation. |
| perturbation_type | CSV | Provider benchmark uses `COMPOUND` and `CRISPR`; audit reports all observed types. |
| experiment_name | CSV | Provider benchmark batch grouping; scope and relationship to plate require validation. |
| concentration | CSV | Reported imaging concentration in µM per provider documentation. Verify the field in this Drive copy. Blank, nonnumeric, negative and nonfinite values are counted where applicable. Coverage is grouped by raw treatment and experiment. |
| well_type_label | CSV | Exact provider category. Verify experimental roles before assigning compound, CRISPR or control cohorts. |
| Cell type | Provider documentation | HUVEC. Confirm the source field and coverage in the supplied copy. |
| feature_* | Parquet | Numeric embedding components scanned in batches; dimensionality and null, nonfinite and all-zero counts are observed at runtime. |
| Plate, compound/guide/gene IDs, SMILES | Optional verified metadata columns | User-confirmed mappings only. RDKit checks parsing and sanitization of supplied strings. Canonical identity, salts, stereochemistry, guide mapping and scaffold coverage need review. |
| treatment, gene_symbol | Approved reference CSV | Exact reported identifiers compared against available profile wells. Matching is coverage only. Unknown links remain unlabeled. |
| nM_value, measurement_type, database | EFAAR reference CSV | Optional provenance fields for later assay-specific curation. Reference assay nM values do not define imaging dose units. |

Dimensions, row counts, copy-specific identifiers, dose-field mapping and asset hashes require
execution on the supplied copies. Use the [provider audit](../docs/data/dataset_access_audit.md)
to distinguish the benchmark schema from a locally verified schema.

## First Colab run and biological interpretation

The project team reported 222,601 metadata rows across 11 columns and 222,601
embedding rows with 384 features, with a complete one-to-one well join. No
duplicate well IDs or invalid embedding values were reported. There were 1,674
raw compound treatments, 4,432 raw CRISPR treatments and 180 experiments.
These are the first audit results supplied by the team. The new EDA has yet to
be executed on those inputs from this workspace.

| Concept | How the notebook interprets it |
| --- | --- |
| Well | Unit of the metadata–embedding join. A well may summarize a cellular population or an existing aggregation. Image and site lineage remain unverified. |
| Embedding component | Learned OpenPhenom coordinate. A component has no established gene, pathway or direct biological meaning. |
| Compound treatment | Raw treatment label. Counts can include aliases, conditions, or dose encodings. A verified canonical compound ID is needed for identity-level retrieval and splits. |
| CRISPR treatment | Raw perturbation label. Multiple guides may target one gene. Check guides, locus identifiers, perturbation direction and off-target effects before gene aggregation. |
| Controls | The notebook counts the exact EMPTY label and groups other suffix controls by reported perturbation type. Control classes and intended comparable controls need provider confirmation. |
| Dose | Provider concentration is in µM. Dose–phenotype analysis remains gated on verified field mapping, positive doses and within-group comparability. |
| Experiment and plate | Use experiment for stratification. Provider plate IDs are experiment-local. Phase 05 uses a composite key after confirming the field. |
| Technical replicate | Requires an explicit group of repeated measurements or wells from the same biological material and condition. Image-site replicates and repeated wells may require different grouping. |
| Biological replicate | Requires a verified group of independent biological preparations under the same condition. Distinguish this grouping from treatment strings or well counts. The current comparison matches within experiment. |
| Chemical structure | Analyze only authorized structure fields with RDKit. Sanitization, canonical strings and Murcko scaffold counts leave identity resolution, salts and stereochemistry open. |
| Association reference | Exact overlap is a coverage diagnostic. It does not establish direct binding or convert unmeasured pairs into negatives. |

The Phase 03 runtime schema table enumerates all actual column names and their
completeness. The names and semantics of fields beyond the five known core
metadata columns have not been supplied for independent review. Do not assign
optional plate, replicate, guide or chemical fields based on their names alone.

For the current provider evidence and decisions on concentration, structures,
controls, plates, identifiers and replicate lineage, see the
[scientific validation table](../docs/data/scientific_validation.md).
The team also reported that the first Advanced EDA ran successfully. Detailed
results from that run and results from the new targeted analyses remain
separate evidence.
