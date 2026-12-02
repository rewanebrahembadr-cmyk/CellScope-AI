# CellScope AI

**Authors** · Rewan Ebrahem Badr (Team Leader), Saied Salah Saied, Youssef Wael Nagah, Rewan Mousa Abd Elaati, Mohamed Fathi Hamed, Mohamed Darwish Hemida

Digital Egypt Pioneers Initiative (DEPI)

### Intelligent Drug Discovery & Target Prioritization

*From Cellular Phenotypes to Molecular Insights.*

**Digital Egypt Pioneers Initiative (DEPI) — Final Research Project**

## Research overview

Identifying promising molecular targets is a central challenge in early-stage drug discovery. CellScope AI explores how cellular phenotype representations and molecular structure information can help researchers prioritize candidate drug–gene associations for further investigation.

The project brings together computational biology, machine learning, multimodal deep learning, explainability and an interactive research platform. Its objective is to support evidence-informed research prioritization rather than replace experimental validation.

## Research approach

- Cellular morphology representations derived from microscopy.
- Molecular fingerprints and graph-based chemical representations.
- Chemical similarity baselines and multimodal neural model comparisons.
- Structure-aware evaluation, error analysis and model interpretation.
- Interactive exploration of compounds, genes and research evidence.

## Data and scientific references

- [RxRx3-core](https://huggingface.co/datasets/recursionpharma/rxrx3-core)
- [OpenPhenom](https://huggingface.co/recursionpharma/OpenPhenom)
- [EFAAR benchmarking](https://github.com/recursionpharma/EFAAR_benchmarking)

Data and derived artifacts are subject to their applicable access and reuse conditions.

## Academic workflow

| Phase | Research activity |
| --- | --- |
| 01 | Business Understanding |
| 02 | Data Collection |
| 03 | Data Understanding |
| 04 | Exploratory Data Analysis |
| 05 | Data Preprocessing |
| 06 | Feature Engineering |
| 07 | Hyperparameter Tuning |
| 08 | Model Selection, Training and Prediction |
| 09 | Model Evaluation |
| 10 | Error Analysis |
| 11 | Explainable AI |
| 12 | Experiment Tracking |
| 13 | Model Deployment |
| 14 | Final Report |

## Scientific scope

Predicted associations are research hypotheses. They do not establish direct molecular binding, clinical efficacy, safety or therapeutic suitability. Independent biological validation is necessary.

## Results and research contribution

| Method | Evaluation cohort | Macro AP | Recall@10 | MRR |
| --- | --- | ---: | ---: | ---: |
| Chemical KNN | Shared validation, 64 compounds | 0.304907 | 0.394643 | 0.366011 |
| Molecular GNN | Shared validation, 64 compounds | 0.033755 | 0.096856 | 0.051441 |
| Adaptive gated fusion | Shared validation, 64 compounds | 0.095220 | 0.102282 | 0.115386 |
| Chemical KNN | Historical test, 60 compounds | 0.248346 | 0.399259 | 0.312972 |

Chemical KNN was selected using validation. The neural models were evaluated on validation only. The historical assay labels are rule-based IC50 candidates. Unmeasured interactions remain unknown. Fingerprint masking reduced gated fusion validation AP to 0.020357, indicating reliance on that channel in this trained model and cohort.

[Scientific report](docs/submission/CellScope-AI-Final-Report.pdf) · [Defense slides](docs/submission/CellScope-AI-Final-Presentation.pptx) · [References](docs/research/literature_matrix.md) · [Team contributions](docs/submission/team_contributions.md)

## Research workflow and platform

```mermaid
flowchart LR
    A[RxRx3-core and OpenPhenom] --> B[Well alignment and structure-group split]
    B --> C[Chemical KNN and neural ranking]
    B --> D[Original-space morphology cosine]
    C --> E[Rankings with neighbor contributions]
    D --> F[Rankings with signed coordinate contributions]
    G[Independently reviewed assay evidence] --> H[Reviewed evidence catalog]
```

[Deployment architecture](docs/platform/production_architecture.md) · [Feature verification](docs/platform/module_verification.md) · [Error analysis and explanations](docs/platform/final_scientific_report.md)

[Demo walkthrough](docs/platform/final_demo_presentation.md)

## Reproduce and demonstrate

- Open the [14-phase master notebook](notebooks/CellScope_AI.ipynb) in Colab. Obtain authorized inputs via the [dataset access guide](docs/data/dataset_access_audit.md). Historical replay requires the frozen V03 artifacts separately.
- Install the Python project locally with `python -m pip install -e '.[dev]'`, then run `python -m pytest`. For the platform and its authenticated modes, follow the [Docker and import guide](docs/platform/final_local_launch.md).
- Build the [offline demonstration](platform/web/preview/) by running `npm ci` and `npm run preview:html` from `platform/web`. The academic offline version uses illustrative entities and reported aggregate results. Live scientific retrieval requires an authorized private deployment.
- Consult the [evaluation protocol](docs/research/handoff_evaluation.md) for split and coverage rules. The historical test has already been inspected. Demonstrating prospective accuracy requires a fresh cohort and independent assay review.

## Acknowledgments

Developed as a DEPI team research project. Dataset providers and third-party research contributions are acknowledged through their original sources.
