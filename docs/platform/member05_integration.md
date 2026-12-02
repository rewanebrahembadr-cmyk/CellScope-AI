# Member 05 · Error analysis, explanations and tracking

The original Member 05 notebook is preserved separately. The V3 comparison
panel uses the four structured aggregate tables saved in its cell 11. Each
record is linked to the notebook SHA-256 in the historical registry. The notebook
recorded a missing RDKit dependency during attempted recomputation. Its neighbor
and assay displays are historical evidence. No original MLflow training run was
verified from the attachment.

## Historical observations

| Chemical KNN endpoint | Saved value |
|---|---:|
| Validation Macro AP | 0.304907 |
| Test Macro AP | 0.248346 |
| Test Macro AP interval | [0.171080, 0.330658] |
| Test Recall@5 | 0.313056 |
| Test Recall@10 | 0.399259 |
| Test MRR | 0.312972 |
| Novel scaffold subset Macro AP | 0.224678 |
| Seen scaffold subset Macro AP | 0.343017 |

The saved test tables report 60 compounds, with 48 novel-scaffold and 12
seen-scaffold compounds. This descriptive contrast is sensitive to cohort size,
annotation coverage and chemical similarity. It is not an independently
controlled scaffold trial. The historical Fusion MLP test Macro AP is 0.042870.
Without compound-aligned predictions, there is no paired significance result.
Reconstruction cosine remains a separate endpoint. The original saved
uncertainty procedure is unknown.

## Run all in Colab

Open **CellScope_AI_Member05_Completion.ipynb** and authorize Drive.
The notebook discovers the V03 handoff and the returned Member 04 or Member 05
checkpoint at their standard MyDrive locations. It writes versioned results,
figures and a retrospective MLflow run to **MyDrive/CellScope_AI_Member05_Completion**.
The original-space cosine demo export runs independently and writes
**MyDrive/CellScope_AI_Final_Demo**. No team data is sent to GitHub.

### Exact replay prerequisites

The checkpoint must be **checkpoints/chem_knn_seed0.npz**, read without pickle.
Its numeric arrays must be aligned with **checkpoints/chem_knn_seed0.replay.json**.
The replay record must come from the original modeling run or from its author
after reviewing the actual source and frozen data. The attached Member 05
notebook alone cannot establish the original gene-scoring rule or axis identities.

The replay record declares the SHA-256 values **checkpoint_sha256**,
**handoff_sha256**, **splits_sha256**, **scorer_source_sha256** (the returned
01_Modeling.ipynb), and **reviewed_positives_sha256**. It includes ordered
**train_rows** and **evaluation_rows** (structural_group, canonical_structure,
and split for evaluation), ordered **gene_ids**, **k**, **radius=2**,
**fp_size=2048**, **chirality**, **metric=tanimoto**, **gene_tie_break=identifier_ascending**,
**tie_break** (argsort_reverse or row_ascending), and **weighting**
(uniform_mean, similarity_mean, or similarity_sum). Any other original rule
requires a reviewed adapter change. Reviewed positive evidence comes from
**V03/_approved_inputs/reviewed_positive_pairs.csv**, with structural_group,
reported_gene and evidence. Candidate IC50 annotations cannot substitute for it.

The evaluator compares frozen row identities, exact molecular bits and positive
indicators, checks partition and canonical-structure disjointness, and records
exclusions. It computes rank-based annotation recovery and compound-level
bootstrap intervals. It separates seen, novel and unknown
scaffolds and reports performance by similarity and annotation density.
A paired comparison additionally needs a matching **predictions/*.paired.json**
and same-stem Parquet file with a complete split/group/gene score index,
source hash and matching split and reviewed annotation hashes.

The KNN deployment artifact requires agreement with both historical cohort
sizes and all four metrics at display precision, plus agreement with the
actual saved neighbor CSV under the returned Member 05 analysis folder.
Its internal API selects a validated catalog compound and shows positive
neighbor contributions only. Original-space cosine remains available as its
own research mode. No similarity threshold or calibrated confidence is assumed.

Integrated Gradients supports compatible numeric linear/ReLU networks with an
explicit ordered feature and gene configuration, training reference baseline
and a saved validation logit. The notebook checks logit agreement and
completeness. SHAP, graph-level and gate-specific attribution remain conditional
on validated model exports and suitable attribution designs. No test
attribution result or causal claim is inferred.
