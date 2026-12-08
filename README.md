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

[Scientific report](docs/submission/CellScope-AI-Final-Report.pdf) · [Defense presentation](presentation/) · [References](docs/research/literature_matrix.md) · [Team contributions](docs/submission/team_contributions.md)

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

## Live research platform

**Website:** [cellscope-ai-gilt.vercel.app](https://cellscope-ai-gilt.vercel.app) · research workspace at [/workspace](https://cellscope-ai-gilt.vercel.app/workspace)

Production deployment verified on 3 December 2026: all 18 workspace modules were tested in the hosted environment, alongside authentication, note persistence, report export, responsive layouts at phone and tablet widths, and the offline fallback. The frontend with the public demonstration was redeployed the same day and re-verified in a fresh browser session without a token.

**Deployment architecture**

```mermaid
flowchart LR
    U[Browser] --> W[Next.js frontend<br/>Vercel]
    W -- same-origin proxy --> A[FastAPI research API<br/>Vercel Python function, Frankfurt]
    A -- TLS, verified certificate --> D[(PostgreSQL<br/>Neon, Frankfurt)]
    I[Approved artifact importer<br/>trusted client] -- TLS, verified certificate --> D
```

- The API connects through a dedicated least-privilege database role. It can read the research catalog and add notes, and it cannot modify research tables or the schema.
- Research artifacts are validated against the platform schema and imported directly into PostgreSQL once per revision. They are not part of any deployment bundle.
- Protected API responses are marked `private, no-store`.

**Technology stack:** Next.js, TypeScript, React Three Fiber / Three.js, FastAPI, Pydantic, Psycopg 3, PostgreSQL (Neon), RDKit, NumPy, MLflow experiment references.

**Access**

- The landing page, methodology, and recorded **Model Comparison** are public.
- **Open workspace** starts with a public demonstration. Choose **Explore example molecules** for computed conformers or **View recorded evaluation** for historical validation results. This mode requires no catalog token or research API connection. This flow was redeployed and verified on the hosted site on 3 December 2026.
- Research data in the workspace requires a research access token. The project team issues it privately to authorized evaluators. Open **Workspace → Internal access**, enter the token and select **Connect catalog**. **Return to public demo** clears the active research session.
- Tokens are never published in this repository. Without a token, research endpoints return HTTP 401.

**What each part of the platform shows**

| Mode | Where | What it is |
| --- | --- | --- |
| Live computational inference | AI Target Prioritization, Explainable AI Center, Interactive Molecular Viewer | OpenPhenom cosine retrieval of the 40 frozen catalog compounds against 734 reference gene profiles, with per-dimension contributions. RDKit ETKDGv3 conformers are computed on request. |
| Precomputed demonstration | Offline HTML build | A standalone file with a precomputed ranking and no network access, used as a fallback when the live service is unavailable. |
| Historical model evaluation | Model Comparison, AI Architecture Explorer, Experiment History | The recorded results above. They are archived evaluations and were not re-run for the deployment. |
| Illustrative visualizations | Landing-page cell anatomy, example molecules, dose control | Procedural or example content, labelled as illustrative. No measurement is implied. |
| Evidence-gated | Biological Knowledge Graph, Gene and Pathway Explorer, Research Assistant, Dose Analysis | Remain empty until independently reviewed evidence or approved dose records are imported. No relationships are generated. |

The hosted deployment does not serve Chemical KNN ranking. Both KNN options stay disabled until a reviewed or schema-validated replay artifact is imported. The recorded KNN results remain available as historical evaluation.

**Scientific limitations**

- Cosine scores are uncalibrated similarity hypotheses with no applicability threshold. Only frozen catalog profiles are eligible.
- Historical IC50 candidate annotations have not undergone independent assay review.
- Unknown compound–gene relationships are not confirmed negatives.
- Explainability outputs describe model behaviour, not biological mechanism.
- The original full MLflow file store is unavailable. Experiment History shows the recovered run references.
- The platform is a research demonstration. It does not identify validated drug targets or establish clinical efficacy.

## Reproduce and demonstrate

- Open the [14-phase master notebook](notebooks/CellScope_AI.ipynb) in Colab. Obtain authorized inputs via the [dataset access guide](docs/data/dataset_access_audit.md). Historical replay requires the frozen V03 artifacts separately.
- Install the Python project locally with `python -m pip install -e '.[dev]'`, then run `python -m pytest`. For the platform and its authenticated modes, follow the [Docker and import guide](docs/platform/final_local_launch.md).
- Build the [offline demonstration](platform/web/preview/) by running `npm ci` and `npm run preview:html` from `platform/web`. The academic offline version uses illustrative entities and reported aggregate results. Live scientific retrieval requires an authorized private deployment.
- Consult the [evaluation protocol](docs/research/handoff_evaluation.md) for split and coverage rules. The historical test has already been inspected. Demonstrating prospective accuracy requires a fresh cohort and independent assay review.

## Defense presentation

A 23-scene cinematic web presentation of the whole project, with real-time WebGL scientific
visuals, lives in [`presentation/`](presentation/).

**Open it online:** <https://claude.ai/artifact/V56BAg86PgomyFKu7Mz94D>

**Open it locally — two ways, both fully offline:**

- `presentation/index.html` — the folder build (all assets local, no server, no internet).
- `presentation/CellScope-AI-Presentation-Offline.html` — one standalone file with every font,
  image, video and script inlined; copy it anywhere and double-click it.

Navigate with `→` / `←` (or `Space`, `PageUp` / `PageDown`); `F` toggles full screen; `Home` and
`End` jump to the first and last scene. Verified in Chrome at 1920×1080, 1680×1050 and 1366×768.
See [`presentation/README.md`](presentation/README.md) for the scene order and the scientific
wording rules it follows.

A PowerPoint edition of the same deck, [`docs/submission/CellScope-AI-Final-Presentation.pptx`](docs/submission/CellScope-AI-Final-Presentation.pptx),
has one slide per reveal step, clickable live-demo links and the embedded recorded walkthrough.

The previous PPTX/PDF deck is kept as a backup in
[`docs/submission/previous-presentation/`](docs/submission/previous-presentation/).

### Running it as a Streamlit app

[`streamlit_app.py`](streamlit_app.py) hosts the presentation so it can be opened from a
browser without cloning anything. It offers a full-screen link, an inline viewer and a
download.

```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

To deploy on Streamlit Community Cloud, point a new app at this repository, branch `main`,
main file path `streamlit_app.py`. Static serving is already enabled in
[`.streamlit/config.toml`](.streamlit/config.toml), so the deck is also reachable directly at
`<app-url>/app/static/CellScope-AI-Presentation.html`.

## Academic submission

[Scientific report (PDF)](docs/submission/CellScope-AI-Final-Report.pdf) ·
[Scientific report (DOCX)](docs/submission/CellScope-AI-Final-Report.docx) ·
[Defense presentation](presentation/) ·
[Presentation (PPTX)](docs/submission/CellScope-AI-Final-Presentation.pptx) ·
[Master notebook](notebooks/CellScope_AI.ipynb) ·
[Recorded execution outputs](notebooks/recorded_outputs/PROVENANCE.md) ·
[Team contributions](docs/submission/team_contributions.md)

## Acknowledgments

Developed as a DEPI team research project. Dataset providers and third-party research contributions are acknowledged through their original sources.
