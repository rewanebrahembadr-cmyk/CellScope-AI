# CellScope AI — Intelligent Drug Discovery & Target Prioritization

**Authors** · Rewan Ebrahem Badr (Team Leader), Saied Salah Saied, Youssef Wael Nagah, Rewan Mousa Abd Elaati, Mohamed Fathi Hamed, Mohamed Darwish Hemida

Digital Egypt Pioneers Initiative (DEPI)

*From Cellular Phenotypes to Molecular Insights.*
Digital Egypt Pioneers Initiative · Final research report · December 2026

## Academic disclosure

AI-assisted tooling supported editing, verification and document preparation. The project team remains responsible for the research, evidence and attribution. Numerical results come from the documented project artifacts.

## Abstract

CellScope AI studies whether morphology and chemical structure can improve the ranking of candidate compound–gene associations. The workflow aligns RxRx3-core wells with OpenPhenom embeddings and derives original-space morphology and chemical representations. It separates structural groups across partitions and compares recovery of recorded historical IC50 candidates. Chemical KNN led the shared historical validation comparison. Advanced GNN and gated fusion experiments were evaluated on validation only. The platform separates historical Chemical KNN, original-space cosine and the independently reviewed evidence gate.

## Data and reproducibility

The team reported 222,601 aligned wells with 384 OpenPhenom coordinates. The V03 handoff retained 52,382 compound wells in 1,596 structural groups, assigning 1,118 to training, 239 to validation and 239 to test. The full CRISPR query cohort contained 76,629 wells. The bounded V03 demonstration contains 40 original-space compound profiles and 734 literal reported gene references. The PCA is fitted on the bounded training profiles. Raw microscopic images, input Parquets and checkpoints are distributed only under applicable access and reuse terms.

The 14-phase notebook documents provenance and features. Reproduction requires authorized provider inputs, the frozen V03 handoff, and the original model and replay files as documented.

## Methods

The team used OpenPhenom embeddings to study morphology in a common feature space without retraining an image encoder. Cosine similarity provided a direct, label-free ranking by profile direction. Chemical KNN offered an interpretable supervised comparison because molecular neighbors could be traced back to the historical candidate annotations that contributed to each score. The molecular GNN tested whether a learned graph representation improved ranking. Adaptive gated fusion tested whether the model could benefit from combining chemistry and morphology. Structural-group splits limited overlap among related compounds and were fixed before model comparison.

Chemical KNN uses 2,048-bit Morgan fingerprints, Tanimoto similarity, kth-neighbor ties at k=10 and similarity-weighted sums of historical candidate indicators. Exact replay uses the historical conflict masks, original query order and seeded metric tie handling. OpenPhenom retrieval uses normalized cosine in the shared 384-dimensional morphology space. It can run separately without assay labels. GNN and adaptive fusion were trained on the frozen validation protocol with three final seeds each, using the reported selected learning rate 0.003 and weight decay 0.03. The fusion model combines morphology, fingerprints and graph features.

## Results

| Model and partition | Macro AP | Recall@5 | Recall@10 | MRR |
|---|---:|---:|---:|---:|
| Chemical KNN validation | 0.304907 | 0.314751 | 0.394643 | 0.366011 |
| Chemical KNN historical test | 0.248346 | 0.313056 | 0.399259 | 0.312972 |
| GNN validation | 0.033755 | 0.047700 | 0.096856 | 0.051441 |
| Adaptive gated fusion validation | 0.095220 | 0.088610 | 0.102282 | 0.115386 |

Validation used 64 eligible compounds. Historical Chemical KNN test used 60 compounds. Its recorded Macro AP bootstrap interval is [0.171080, 0.330658]. The archive replay matched both checkpoint arrays and the original validation/test metrics and intervals. Authenticated serving verified 124 frozen compounds and all 600 saved test top-ten positions. Host NumPy ordered 159 tied positions differently, so the service preserves the original archived order for score-equivalent test ties after verification.

The separate lead reconstruction experiment reported validation cosine of 0.977681 for fingerprints, 0.983895 for graph and 0.991789 for adaptive fusion. These values measure feature reconstruction. The historical Fusion MLP test AP was 0.042870 under the historical protocol. The newer GNN and adaptive gated fusion were evaluated on validation only.

## Interpretation and error analysis

Chemical KNN led the shared historical validation cohort. The paired AP difference relative to KNN was −0.271152 for the GNN (95% interval [−0.373585, −0.179894]) and −0.209687 for fusion ([−0.289720, −0.140354]). The label set was small and incomplete, and the fingerprint baseline reused a strong local similarity signal directly. Those conditions could favor neighbor retrieval over learned ranking. The experiment did not isolate the effects of sample size, assay coverage or architecture.

Fusion concentrated its weights on fingerprints. The masking results indicate that the fitted model depended on that feature stream in this cohort. Morphology may still help on compounds that have weak chemical neighbors or in a cohort defined by independently reviewed assays. Those hypotheses need a fresh, scaffold-aware evaluation that reports annotation and neighbor coverage.

## Explainability and limitations

KNN explanations show additive contributions from training neighbors. Cosine explanations show signed products of normalized embedding coordinates. The mean fusion fingerprint gate was 0.951947. Inference masking reduced validation AP from 0.095220 to 0.020357 when fingerprints were removed. These diagnostics describe model behavior. Direct binding requires independent orthogonal evidence. Historical rule-based candidate labels lack independent assay review, unknown interactions remain unlabeled, and the already inspected historical test does not substitute for prospective evaluation.

## Tracking and deployment

The six original neural checkpoint records link saved run IDs, validation AP, best epochs and verified hashes. The complete MLflow file-store remains an external dependency. The retained references establish checkpoint identity and selected results. A full replay of the tracking UI requires the original run metadata, metric series and artifacts. The verified local V3 application runs with Next.js, FastAPI and PostgreSQL. Cloud deployment requires provider project access and an approved audience. This academic package contains no real serving banks or weights.

## Sources

- Recursion RxRx3-core data card: https://huggingface.co/datasets/recursionpharma/rxrx3-core
- Recursion RxRx3-core overview: https://www.rxrx.ai/rxrx3-core
- EFAAR benchmarking: https://github.com/recursionpharma/EFAAR_benchmarking
- OpenPhenom model card: https://huggingface.co/recursionpharma/OpenPhenom
- Team contributions and the evaluation protocol are included in the academic source archive.
