# CellScope AI — Intelligent Drug Discovery & Target Prioritization

**Authors** · Rewan Ebrahem Badr (Team Leader), Saied Salah Saied, Youssef Wael Nagah, Rewan Mousa Abd Elaati, Mohamed Fathi Hamed, Mohamed Darwish Hemida

Digital Egypt Pioneers Initiative (DEPI)

*From Cellular Phenotypes to Molecular Insights.*

CellScope investigates whether cellular morphology and chemical structure
can help prioritize compound–gene hypotheses. Binding requires independent
evidence and unmeasured associations remain unknown. The project lead confirmed
internal academic use. Publication and redistribution require separate review.

| Phases | Contributor | Evidence in the checkout | Integration status |
|---|---|---|---|
| 01 | Member 01 | Business understanding and literature matrix | Linked in the master notebook |
| 02–04 | Member 02 | Dataset audit and EDA code; team-reported audit totals | Original Drive reports unavailable here |
| 05–06 | Member 03 | V03 handoff schema and cohort lineage | Targeted exporter checks split and feature integrity on Drive |
| 07–09 | Member 04 | Evaluation protocol; team-reported Chemical KNN advantage over Fusion MLP | Historical checkpoint replay verified; advanced validation completed |
| 10–12 | Member 05 | Saved historical validation, test, ablation and scaffold aggregates | Historical replay verified; independent label review and live MLflow verification remain pending |
| 13–14 | Team lead | V3, leader notebook and reconstruction summary | V03 export integrated and real cosine replay verified |

The authenticated artifact registry stores immutable IDs and revisions, input
hashes, source, validation status, experiment metadata and method provenance.
Schema validation confirms structural checks. The Colab exporter accepts the
latest leader report matching the exact V03 manifest hash and records the saved
MLflow run ID if present. The UI displays curated dataset revisions, parameters
and artifact references without automatically loading checkpoints.

## Real V03 demonstration verification

The supplied catalog and offline export agree at revision **f52988983f03b84b**.
The bounded training catalog contains **40 compound profiles**, aggregated over
**1,727 wells**, and **734 gene reference profiles**, each with **384** original
OpenPhenom coordinates. The training-only PCA covers all 40 compounds and
reproduces to within 6.7 × 10⁻¹⁶ after axis-sign alignment. The saved top-10
gene order, scores and signed coordinate contributions reproduce exactly.
The two JSON schemas, revision digest, parent-manifest and leader-report hash
links, and the stored demonstration conformer's topology were cross-checked.
Original Parquets, notebooks and the MLflow server were outside the supplied
pair. Their content and the underlying training results were not rerun.

The private browser version displays the saved ranking and can render 39
computed conformers. The live API can calculate similarity rankings for any
of the 40 imported profiles. The offline package omits the full reference bank.
There are no eligible dose values in this export. Actual microscopy, UMAP,
and independently reviewed biological edges remain absent. The artifact includes
three validation reconstruction metrics and one recorded leader MLflow run
reference. Reconstruction is a different endpoint from supervised retrieval.

## Results and deployment decision

The team reported 52,382 retained compound wells in 1,596 structural groups,
76,629 CRISPR reference wells, and 384 original morphology dimensions. Reported
group counts are 1,118 training, 239 validation and 239 test. The exporter checks
one split per structural group and exact agreement between V03 internal
assignment sources. It cannot attest to an unavailable historical assignment file.

| Model | Team-reported validation morphology reconstruction cosine | Comparable held-out retrieval |
|---|---:|---|
| Fingerprint | 0.9776806831 | Not a comparable reconstruction endpoint |
| Molecular graph | 0.9838947654 | Not a comparable reconstruction endpoint |
| Adaptive gated fusion | 0.9917887449 | Not a comparable reconstruction endpoint |
| Random, morphology cosine, Chemical KNN and other retrieval models | — | Not a comparable reconstruction endpoint |

Member 05 supplied historical Chemical KNN Macro AP of 0.304907 on validation
and 0.248346 on test over 60 compounds. The saved test interval is
[0.171080, 0.330658]. These describe annotation recovery with an unverified
original interval procedure. The recorded novel and seen scaffold subsets
scored 0.224678 and 0.343017, respectively. No paired significance is established.
Chemical KNN is the validation-selected historical research candidate; replay is verified under rule-based labels. Independent label review remains pending. [Member 05 integration](member05_integration.md)

The demo uses original-space cosine because it can rank eligible profiles without
assigning labels or loading a checkpoint. The historical KNN path was verified separately with the original checkpoint. Compare matched held-out compounds and gene candidates with reviewed
endpoints and fixed splits. Report macro AP, Recall@5/10, MRR, coverage, exclusions,
and paired compound bootstrap intervals. Evaluate scaffold robustness separately.

## Method and limitations

~~~mermaid
flowchart LR
    V[V03 freeze] --> Q[Training compound means]
    V --> R[CRISPR gene means]
    Q --> C[Original-space cosine]
    R --> C
    C --> X[Ranking and coordinate contributions]
    X --> D[Private demo and report]
    Q --> P[Training-only PCA]
    P --> D
    E[Separately reviewed evidence] --> D
~~~

The demo chooses a training compound using well coverage, stable identifier
tie-breaking and a valid conformer. Each query is an original-space mean over
wells for one canonical structure. Dose and batch effects can influence this
mean. Reference gene identifiers remain in the literal provider namespace.
Signed normalized coordinate products explain the calculation. Individual
coordinates have no established biological meaning. UMAP, raw microscopy,
reviewed assay evidence, confidence calibration and out-of-domain scores are
absent from the bundle. Novel queries are excluded from live retrieval.

## Reproduce

1. Open the delivered **CellScope-Final-Demo.html** in Chrome and select
   **Open internal demonstration compound**. The validated offline data is
   already embedded. Keep this copy within the authorized team.
2. Explore the molecule and PCA, then request ranking. The offline top ten
   comes from the supplied export and is labeled precomputed. Expand signed
   coordinate contributions, review the evidence availability, then export
   the Markdown report.
3. For the live mode, set **CELLSCOPE_DB_PASSWORD**, **CELLSCOPE_DATABASE_URL**
   (host db and database cellscope), and **CELLSCOPE_RESEARCH_TOKEN** privately.
   Run **docker compose -f platform/compose.yml up --build**. Import the approved
   bundle with **python platform/api/import_artifact.py /path/catalog_artifact.json**.
   Visit **http://127.0.0.1:3000/workspace?demo=1** and connect the catalog through
   **Internal access**. Compose binds to loopback. Use private transport and access
   control before any networked deployment.
4. Regenerate the notebook with **python scripts/sync_final_demo_notebook.py**.
   Build the offline shell with **npm ci** and **npm run preview:html** from
   **platform/web**. Preserve the real JSON files on approved internal storage.

[Business understanding](../phases/01-business-understanding.md) ·
[Evaluation protocol](../research/handoff_evaluation.md) ·
[Leader experiments](../research/leader_experiments.md) ·
[Provider dataset](https://huggingface.co/datasets/recursionpharma/rxrx3-core) ·
[EFAAR benchmark](https://github.com/recursionpharma/EFAAR_benchmarking)

### Container builds behind an institutional proxy

The web and API Dockerfiles accept an optional BuildKit secret named
**build_ca**. If your network intercepts TLS, supply your approved CA bundle
with **docker build --secret id=build_ca,src=/path/to/ca-bundle.crt** to the
affected build. The certificate is available only during dependency
installation and is omitted from the runtime image. Keep TLS verification enabled.

## December 1 — verified historical retrieval replay

The Colab replay report confirms exact checkpoint-array alignment, matching validation and test AP, Recall@5/10 and MRR, and matching saved test top-ten gene order and scores. This supersedes the earlier statement that historical replay is unavailable, but does not constitute independent biological validation. The historical split was reconstructed; original assignment identities remain unverified. Labels are rule-based IC50 candidates, not independently reviewed associations.

| Metric | Validation (64 compounds) | Historical test (60 compounds) |
|---|---:|---:|
| Macro AP | 0.304907 | 0.248346 |
| Recall@5 | 0.314751 | 0.313056 |
| Recall@10 | 0.394643 | 0.399259 |
| MRR | 0.366011 | 0.312972 |

Chemical KNN (k=10) is the reproduced historical selection. Advanced GNN and gated fusion ranking experiments are completed; see the comparison below. Historical KNN was served in the private authenticated research workspace; the hosted deployment does not serve it, and both KNN options are disabled there until a reviewed replay artifact is imported. Historical test is not a fresh independent holdout. The existing cosine demo remains a separate method. Historical research deployment does not confer independent assay review.

## Completed advanced ranking comparison — December 1

On the same historical validation protocol (64 compounds, 734 candidate genes), Chemical KNN remains the selected model. Neural models were trained on CPU with three final seeds each; the new experiment did not evaluate test. Historical labels are rule-based IC50 candidates, not independently reviewed.

| Model | Macro AP | Recall@5 | Recall@10 | MRR |
|---|---:|---:|---:|---:|
| Chemical KNN | 0.304907 | 0.314751 | 0.394643 | 0.366011 |
| GNN | 0.033755 | 0.047700 | 0.096856 | 0.051441 |
| Adaptive gated fusion | 0.095220 | 0.088610 | 0.102282 | 0.115386 |

Paired validation AP difference versus KNN: GNN -0.271152 (interval [-0.373585,-0.179894]); gated fusion -0.209687 ([-0.289720,-0.140354]). Both neural configurations selected lr=0.003, weight decay=0.03. Mean fusion gates: morphology 0.021425, fingerprint 0.951947, graph 0.026628. Removing morphology, fingerprint, or graph at inference yields AP 0.081249, 0.020357, 0.093475 respectively, versus full 0.095220. These are validation diagnostics, not causal biological evidence or retrained ablations. Graph representation omits stereochemistry to match structural grouping. Source: internal advanced_validation.json, run advanced-20261201T121049239066Z. Six neural checkpoints are retained on internal Drive. No new independent test or supervised serving verification is claimed. The private cosine demo remains a separate retrieval method.

## Scientific conclusion
Chemical similarity outperformed the tested neural ranking architectures on this limited annotation-recovery cohort. The fusion gates and inference masking suggest fingerprint dependence, not proof that morphology is biologically irrelevant. Small labeled cohorts, scaffold shift, missing assay observations and reconstructed split lineage limit generalization. Future work requires independently reviewed endpoints, a fresh external cohort and raw microscopy access before image-based CNN training. RNNs are not justified by the current nonsequential representation.


## Final serving verification and availability

The platform offers separate endpoints through the retrieval method selector:
original-space OpenPhenom cosine, independently reviewed Chemical KNN, and
authenticated historical IC50 research KNN. The historical artifact requires
its own label policy and replay lineage. The historical bank cannot satisfy the
reviewed gate. Full fingerprint and label banks stay behind the authenticated
serving API. Explanations report the original additive neighbor score terms
and mark the historical candidates as unreviewed. Zero support leaves a pair
unknown. The browser package remains a precomputed OpenPhenom demonstration.

The recovered archive passed all 13 declared SHA-256 and size checks. Both
checkpoint arrays matched exactly, and all metrics and bootstrap intervals
reproduced on 64 validation and 60 test compounds. The preserved scoring
method includes kth-neighbor ties, denominator epsilon 1e-9, conflict masks,
and similarity-weighted sums. Seeded metric ties reproduced separately.
Host NumPy ordered 159 tied positions differently. Every original saved
rank and gene nevertheless matched its recomputed rank score and candidate
flag, with maximum absolute score error 2.22 × 10⁻¹⁶. The service preserves
the archived order for these verified score-equivalent test ties and uses
NumPy ranking for validation queries. All 124 frozen profiles and all
600 archived top-ten positions passed authentication and serving checks.

The original advanced checkpoint archive provides six MLflow run references,
logged validation AP, and best epochs. All model/seed references, archive
hashes, tensor layouts and AP seed aggregates were verified. The original
full MLflow file-store was not supplied. Experiment History labels archive
references separately from complete file-store exports and from the saved
leader reconstruction run.

See the [local launch and import guide](final_local_launch.md).


## Production audit

Feature checks exercise the actual catalog and ranking workflows. The
evidence modules explicitly distinguish an empty reviewed catalog from a
documented relationship. The advanced validation summary remains distinct
from the complete advanced MLflow file-store, which was not supplied. No training or EDA was repeated for this audit.

[Feature verification matrix](module_verification.md) ·
[Secure hosting and reproducibility](cloud_deployment.md) ·
[Production architecture](production_architecture.md)
