# CellScope AI — persistent engineering and research instructions

These instructions apply to Codex and other automated coding agents in this repository.

## Mission
Build **CellScope AI**, a scientifically defensible, reproducible DEPI final project exploring explainable multimodal deep learning for **drug–target hypothesis prioritization** from cellular phenotypes. Ambition: excellent research, implementation quality and demonstration; never invent novelty or performance to meet a competition goal.

## Required instructor workflow
1. Business Understanding.
2. Data Collection.
3. Data Understanding.
4. Exploratory Data Analysis (EDA).
5. Data Preprocessing.
6. Feature Engineering: feature selection, creation, transformation, extraction.
7. Hyperparameter Tuning.
8. Model Selection, Training, Prediction.
9. Model Evaluation: justify the primary metric for this use case.
10. Error Analysis: false positives/negatives *only on trusted labeled cases*, misclassified examples, overfitting, subgroup/class-wise performance as feasible.
11. Explainable AI: explain model predictions and limitations.
12. Experiment Tracking: MLflow or equivalent with configs, seeds, data revisions and artifacts.
13. Model Deployment: FastAPI/Flask or suitable stack.
14. Final Report.

Add rigorous research and engineering within these phases: literature mapping, leakage audits, biological confounders, established baselines, multi-model comparisons, ablations, robustness, uncertainty where justified, CI/tests, and transparent reports. Do not remove an instructor phase.

## Scientific constraints
- The main task is ranking/retrieval of plausible compound–target associations, not proof of direct binding, toxicity, mechanism of action, or medical efficacy.
- Dataset candidate: RxRx3-core. Before coding for real data, inspect original provider, metadata schema, sample/perturbation/plate IDs, labels, guide mapping, dose field, availability of chemical structures, licenses, and benchmark rules. Record source links and access dates. Never assume SMILES or ground truth negatives exist.
- Molecular structure, GNNs, pathways, clinical interpretation, dose models, and clinical applications are **conditional extensions**, not fake completed capabilities.
- Missing interaction labels are unknown, not automatically negative. Define labeled positives and negatives using verified provenance, or use positive-unlabeled/benchmark-appropriate methods and report limitations.
- Avoid compound-level leakage across train/validation/test; prevent reuse of image replicates across splits, assess plate/batch effects, and include scaffold-split evaluation only if structures are available and meaningful. Distinguish held-out downstream pairs from compounds previously encountered in foundation-model pretraining.
- Match official benchmarks as closely as possible; document deviations and do not claim an improved SOTA result without a fair evaluation.
- Prefer a cheap reproducible baseline (precomputed embeddings/cosine similarity, when licensed and available) before expensive image training. Compare conventional ML, deep learning, and multimodal variants using a common valid split, labels, and metrics.
- For ranking/retrieval consider Average Precision (AP), Recall@K, MRR and optional AUROC where labels permit; state metric definition, aggregation, class imbalance, and why the primary metric is chosen.
- For classification include error analysis only where ground truth is verified; examine uncertainty, calibration, dose, plate effects and systematic failure modes when feasible.
- Explainability (Grad-CAM, SHAP, integrated gradients etc.) is model-behavior evidence, **not biological validation**.
- Cite actual accessible research; do not invent sources, sample sizes, metrics, model performance, licenses, experiment logs, or successful runs. Label hypotheses and unverified claims.
- Non-commercial/research license constraints matter. Do not publicly publish or redistribute restricted images, embeddings or weights without checking terms.
- The system is a research demonstration; do not imply clinical readiness.

## Workflow and GitHub discipline
- Keep `main` stable. Create a dedicated feature branch and open a descriptive PR for substantive changes. Do not force-push, rewrite unrelated history, or modify unrelated files.
- Each PR: scope, source references, tests run + results, risk/limitations, changed files, open questions, next action. Report genuine blockers.
- Never commit secrets, credentials, personal/medical data, entire datasets, huge weights, cached images, or generated binary outputs. Add appropriate ignore rules and sample configurations.
- Develop a clean `src/` package with separated modules: data ingestion/validation, preprocessing, representations, baselines, deep learning, fusion, evaluation, XAI. Keep the web/api layer separate.
- Use Python, reproducible environments, type hints where reasonable, logging, deterministic seeds when possible, unit tests, data schema checks, and GitHub Actions as compatible.
- Choose frameworks after resource and dependency checks. Suggested tools: Python, PyTorch, scikit-learn, RDKit (if molecular data exists), Optuna, MLflow, FastAPI, and React/Next.js for a research UI. Avoid an oversized dependency setup before feasibility checks.
- Preserve the instructor's phase numbering in `docs/phases/` but parallelize independent research/setup tasks.
- Prefer **actual small verified outputs** over ambitious empty scaffolding. Never mark work done without files, tests, or experiment evidence.
- If a dependency, accessible dataset, or GPU is unavailable, document the blocker and construct a minimal legally accessible reproducible path; never silently switch datasets or invent results.

## Immediate startup priorities
1. Inspect the repo and read `README.md`, `AGENTS.md`, `PROJECT_PLAN.md`.
2. Audit authoritative data and pretrained-model sources; document access, licenses, schema, and feasible compute in `docs/data/`.
3. Draft evidence-based Phase 01 business understanding and literature questions; do not fabricate references.
4. Create practical package scaffold, tests, environment, CI and source-controlled lightweight sample fixtures.
5. Add first data validation and EDA scripts; baseline only when label/task feasibility is established.
6. Open PR with verified evidence. Do not claim 30% completion solely because documentation exists.

## Delivery quality
Each finished phase should have: instructor requirements, advanced research tasks, runnable implementation where relevant, deliverables, acceptance criteria, QA, actual evidence, unresolved blockers, and a clear decision gate.
