# CellScope AI

**Explainable Multimodal Deep Learning for Drug–Target Prioritization**

> DEPI final project | Research prototype | Status: project initialization — no validated experiments yet.

CellScope AI investigates whether integrating cellular imaging-derived phenotypes, chemical structure information (where available), and compound dose can improve the **ranking of potential drug targets**, using genetic perturbation profiles as references.

**Important scientific boundary:** A morphological association does **not** establish direct molecular binding, therapeutic efficacy, safety, or clinical validity. Predictions are exploratory hypotheses for researchers, not medical advice or validated target identification.

## Research question

Can multimodal phenotype–molecule–dose modeling improve retrieval of known compound–gene associations compared with image-only and simple similarity baselines on a carefully controlled held-out compound evaluation set?

This is a **hypothesis**, not a result.

## Proposed data

- Candidate primary dataset: [RxRx3-core](https://huggingface.co/datasets/recursionpharma/rxrx3-core). Verify current access, sample counts, schema, metadata, license, labels, and whether compound structures / SMILES can be legally linked **before implementation**.
- Candidate reference models: [OpenPhenom](https://huggingface.co/recursionpharma/OpenPhenom) and its associated research. Evaluate the distinction between foundation-model pretraining and downstream held-out compound evaluation.
- Relevant benchmarking: [EFAAR benchmarking](https://github.com/recursionpharma/EFAAR_benchmarking).

Do not assume a listed dataset provides ground-truth negative interactions, complete molecular descriptors, target binding evidence, or computational resources.

## Project deliverable

A reproducible research workflow with data validation, EDA, preprocessing, feature engineering, baseline and advanced deep-learning comparisons, evaluation, error analysis, explainability, experiment tracking, and an optional deployable research interface.

**Academic workflow (in instructor's required order):**
1. Business Understanding
2. Data Collection
3. Data Understanding
4. Exploratory Data Analysis (EDA)
5. Data Preprocessing
6. Feature Engineering (selection, creation, transformation, extraction)
7. Hyperparameter Tuning
8. Model Selection, Training & Prediction
9. Model Evaluation
10. Error Analysis
11. Explainable AI
12. Experiment Tracking
13. Model Deployment
14. Final Report

The instructor's phase ordering is used for documentation; hyperparameter tuning requires initial training and validation, so practical modeling iterations are explicitly documented rather than hiding dependencies.

## Getting started

Read [AGENTS.md](AGENTS.md) for the persistent instructions to Codex and other coding agents, then [PROJECT_PLAN.md](PROJECT_PLAN.md) for the work breakdown.

Initial implementation should **audit data and scientific feasibility before claiming a deep-learning result**. Use Pull Requests, tests, and reproducible experiment logs. Do not commit datasets, pretrained weights, patient data, secrets, or other large artifacts.

## Status

- [x] Repository created
- [x] Foundational project instructions drafted
- [ ] Dataset access / schema / license verified
- [ ] Label semantics verified
- [ ] Literature review and novel contribution validated
- [ ] Baselines trained and evaluated
- [ ] Multimodal model implemented and evaluated
- [ ] Research platform deployed and tested

All results will be reported with provenance and limitations.

### Foundation checks

From the repository root with Python 3.11 or 3.12:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
bash scripts/check.sh
```

The smoke check uses synthetic metadata. For an approved local copy of
RxRx3-core metadata, run `cellscope-audit /path/to/metadata.csv`. See the
[access audit](docs/data/dataset_access_audit.md) and [status tracker](docs/status.md)
before running any dataset or modeling work.
