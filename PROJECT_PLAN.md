# CellScope AI — master execution plan

**Project lead:** Rewan and DEPI team  
**Role of Codex:** implement in the repository, execute reproducible tests where feasible, and open PRs with honest evidence.  
**Status:** planning only. Research feasibility, labels and licenses must be verified.  
**Goal:** competitive, defensible research project and polished research demo—not ungrounded performance claims.

## Problem definition

Drug discovery benefits from identifying associations between chemical perturbations and biological targets. CellScope AI will explore whether multimodal inputs can improve **retrieval/prioritization of candidate drug targets** by comparing compound-induced cellular phenotype profiles with CRISPR gene-perturbation reference profiles.

Question: *Does integrating image phenotype representations, dose, and molecular structure (only when data is verified to exist) improve target retrieval versus an image-only/similarity baseline on held-out compounds?*

Proposed contribution is **to be established by literature review and benchmark feasibility**. Neither novelty, labeling quality, nor gain is pre-established.

## Dependencies and risk gates (complete before costly modeling)

- D1 — Dataset identity, format, availability, provider-approved licensing and attribution.
- D2 — Entity joins: image-to-well-to-compound/gene/guide/dose mapping; sample/plate/batch metadata.
- D3 — Valid retrieval evaluation: trustworthy positive reference associations, candidate set, treatment of unlabeled pairs, benchmark comparability.
- D4 — Accessible embeddings and, if needed, multi-channel image access.
- D5 — Availability and permitted uses of molecule structures/SMILES; RDKit only if D5 succeeds.
- D6 — Compute/storage feasibility (Colab/local/GPU), time and budget.
- D7 — Leakage/confounder controls and reproducible splits.
- D8 — Relevant scientific literature to distinguish existing prior work from meaningful new contribution.

**Decision rule:** if any core blocker prevents target-ranking evaluation, document it immediately and re-scope with the project lead rather than presenting invented outputs.

## Instructor's 14 required phases and extensions

| # | Phase | Minimum outcome | Competitive additions |
|---|---|---|---|
| 01 | Business Understanding | problem, users, objectives, scope, KPIs, risks | scientific motivation, literature map, hypothesis, feasibility gates |
| 02 | Data Collection | sourced datasets and data provenance | legal access, retrieval/version scripts, metadata checksums, reproducibility |
| 03 | Data Understanding | schema, units, labels, entities | cross-modal join audit, known vs missing labels, plate/batch map |
| 04 | EDA | counts, distributions, anomalies | phenotype/dose/plate analysis, confounder visualizations, quality report |
| 05 | Preprocessing | cleaning, normalization, split | 6-channel handling if appropriate, batch correction, leakage prevention |
| 06 | Feature Engineering | selection, creation, transformation, extraction | pretrained embeddings, morphology/dose features, molecular fingerprints/GNN if available |
| 07 | Hyperparameter Tuning | transparent search and selection | Optuna, seeded trials, compute budgets; practical model-training dependency acknowledged |
| 08 | Model Selection, Training & Prediction | working trained baselines/models | similarity baseline, ML models, DL representation/fusion, controlled ablations |
| 09 | Model Evaluation | justified primary metric and full results | AP/Recall@K/MRR with appropriate labels, uncertainty, fair comparisons |
| 10 | Error Analysis | FP/FN, misclassified examples, overfitting | dose/batch/target subgroup errors; no invented negatives |
| 11 | Explainable AI | explain predictions | visual/XAI methods matched to encoder, target-specific explanations, limitations |
| 12 | Experiment Tracking | MLflow tracking | params, code/data revision, run comparison, metrics, artifacts, model registry if useful |
| 13 | Model Deployment | working API or suitable backend | research UI, Docker, smoke/E2E tests, safe claims |
| 14 | Final Report | academic report | evidence-linked experimental appendix, demo, limitations, reproducibility instructions |

Phase order is the **documentation rubric**. In practice, tuning depends on initial model training; record this dependency without omitting or renumbering instructor phases.

## Experimental model plan (candidates, not commitments)
- **Retrieval baseline:** compound phenotype embedding vs gene perturbation reference profile by cosine similarity; validate aggregation and candidate set.
- **Classical ML:** logistic regression, random forest, XGBoost/SVM only if well-defined labeled training examples exist.
- **Image/deep learning:** inspect precomputed OpenPhenom representations, lightweight CNN/ResNet/ViT fine-tuning **only where compute/data support it**.
- **Dose branch:** numeric dose encoder / dose-aware pooling when data is verified.
- **Chemical branch:** RDKit descriptors / fingerprints; GNN/GAT only when structures are available and valid.
- **Multimodal model:** fuse phenotype + dose + compound chemistry; score against gene reference representations.
- **Ablation:** image-only, image+dose, image+chemistry, full fusion, and simple baselines, conditional on feasible data.
- **Evaluation:** fair shared splits by compound/plate as relevant, AP as provisional primary target-retrieval metric with justification, Recall@K, MRR, runtime and memory; optional AUROC only with defensible negatives.

## Platform vision (after validating research)
Research dashboard for dataset/phenotype exploration, compound and dose exploration, candidate target ranking, gene references, explainability, model benchmarking, experiment history, downloadable reports. An image-upload feature must not imply applicability to arbitrary clinical images or unvalidated cell image protocols.

## Initial execution packages

### P0 — Repository foundation
- README / AGENTS / plan.
- Python package structure with `pyproject.toml`, minimal dependency installation, `src/cellscope` and `tests`.
- `.gitignore` and `.env.example` (never real credentials), CI lint/tests.
- PR template and issue templates if useful.

### P1 — Feasibility and scientific foundation
- Phase 01 document with researched, attributed claims.
- `docs/data/dataset_access_audit.md`: source links, HTTP/download outcomes, sizes **verified**, licensing, metadata schema, labels and joined keys, CPU/GPU feasibility.
- `docs/research/literature_matrix.md`: genuine papers, datasets, tasks, metrics, what the project adds; label novelty as pending until assessed.
- `docs/decisions/decision_log.md` to preserve choices and blockers.

### P2 — Practical data audit
- Legal download/inspection scripts with configurable local paths and fail-safe messages.
- Sample schema validation and data dictionary.
- First descriptive EDA with figures generated from actual data, never dummy figures presented as real.

### P3 — Modeling research
- Validated retrieval/task definition and split.
- Lightweight baseline; tests, reproducibility, metrics.
- DL/multimodal and hyperparameter tuning if quality gates pass.
- Ablations, error analysis, XAI and tracking.

### P4 — Platform and reporting
- API + research UI.
- Integration, QA, model card, limitations, demo and final report.

## First PR acceptance criteria
- Repo boots locally and quick tests/CI pass, with actual command outputs.
- Research files distinguish verified facts from hypotheses.
- Clear evidence of dataset accessibility or explicit blocker.
- No data leakage by design, no binaries, no secrets, no fabricated results.
- PR includes next 3 most valuable tasks.

## Milestone tracking
Do not report a percentage until objective deliverables and instructor requirements are evidenced. Keep `docs/status.md` updated with DONE / IN PROGRESS / BLOCKED and links to associated commits or artifacts.
