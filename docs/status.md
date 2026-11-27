# Project status

P0 foundation is implemented. Ruff, six pytest cases and the synthetic CLI
smoke passed on Python 3.12. Hosted CI status needs a GitHub run.
The authoritative [project plan](../PROJECT_PLAN.md) defines all phases.
Documentation follows the instructor's order. Practical tuning depends on
initial training and validation.

| Phase | Status | Evidence or next gate |
| --- | --- | --- |
| 01 Business Understanding | DONE | [Problem, stakeholders, hypotheses, proposed KPIs and gates](phases/01-business-understanding.md). Novelty assessment remains open. |
| 02 Data Collection | BLOCKED | [Provider audit](data/dataset_access_audit.md) documents verified reference-file bytes and checksum. Hub manifests, reuse terms and pinned core artifacts are pending. |
| 03 Data Understanding | IN PROGRESS | Provider join reviewed and synthetic validator exercised. Need actual schemas, guide/dose/plate mapping and candidate coverage. |
| 04 Exploratory Data Analysis | IN PROGRESS | Synthetic count CLI works. Real descriptive distributions and biological confounder plots await access. |
| 05 Data Preprocessing | BLOCKED | Define compound/replicate split, training-fit normalization and plate sensitivity checks after joins. |
| 06 Feature Engineering | BLOCKED | Verify licensed phenotype vectors and dose. Selection, creation, transformation and extraction are planned with chemistry conditional. |
| 07 Hyperparameter Tuning | BLOCKED | Budget seeded validation-only search after initial baseline and model training. |
| 08 Model Selection, Training & Prediction | BLOCKED | Start with random and cosine retrieval, then matched ML/DL and fusion ablations if feasible. |
| 09 Model Evaluation | BLOCKED | Freeze candidates, macro AP, Recall@K/MRR and uncertainty protocol before holdout scoring. |
| 10 Error Analysis | BLOCKED | Inspect trusted labeled misses and errors, overfitting, dose and batch subgroups. |
| 11 Explainable AI | BLOCKED | Choose methods matched to the fitted encoder and fusion model. Test explanation robustness. |
| 12 Experiment Tracking | BLOCKED | Add MLflow or equivalent after split and data revisions are defined. Track configs, seeds, comparisons and artifacts. |
| 13 Model Deployment | BLOCKED | Research API/UI, container and smoke/E2E tests after validated outputs exist. |
| 14 Final Report | BLOCKED | Evidence-linked methods, results, limitations, experimental appendix and reproducibility. |

[Decision log](decisions/decision_log.md) · [Literature matrix](research/literature_matrix.md)

## Next three tasks

1. Obtain approved Hub access, verify separate asset terms and record pinned
   manifest formats, sizes and checksums. Clarify EFAAR CSV reuse terms.
2. Audit a permitted metadata/embedding sample and identity joins. Measure
   coverage and missingness, confirm dose units and profile the resource budget.
3. Freeze a compound-disjoint, leakage-audited retrieval protocol and run
   seeded random and CPU cosine baselines if reference coverage supports them.
