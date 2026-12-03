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

The 14-phase notebook documents provenance and features. The original Colab outputs of phases 01–06 were not retained. Saved tables and figures from the archived executed modeling, advanced-validation and replay notebooks (phases 07–12) are reproduced verbatim in the notebook, each with its source and SHA-256. Reproduction requires authorized provider inputs, the frozen V03 handoff, and the original model and replay files as documented.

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

Validation used 64 eligible compounds. Historical Chemical KNN test used 60 compounds. Its recorded Macro AP bootstrap interval is [0.171080, 0.330658]. The archive replay matched both checkpoint arrays and the original validation/test metrics and intervals. In a private deployment, authenticated serving verified 124 frozen compounds and all 600 saved test top-ten positions. Host NumPy ordered 159 tied positions differently, so the service preserves the original archived order for score-equivalent test ties after verification.

The separate lead reconstruction experiment reported validation cosine of 0.977681 for fingerprints, 0.983895 for graph and 0.991789 for adaptive fusion. These values measure feature reconstruction. The historical Fusion MLP test AP was 0.042870 under the historical protocol. The newer GNN and adaptive gated fusion were evaluated on validation only.

## Interpretation and error analysis

Chemical KNN led the shared historical validation cohort. The paired AP difference relative to KNN was −0.271152 for the GNN (95% interval [−0.373585, −0.179894]) and −0.209687 for fusion ([−0.289720, −0.140354]). The label set was small and incomplete, and the fingerprint baseline reused a strong local similarity signal directly. Those conditions could favor neighbor retrieval over learned ranking. The experiment did not isolate the effects of sample size, assay coverage or architecture.

Fusion concentrated its weights on fingerprints. The masking results indicate that the fitted model depended on that feature stream in this cohort. Morphology may still help on compounds that have weak chemical neighbors or in a cohort defined by independently reviewed assays. Those hypotheses need a fresh, scaffold-aware evaluation that reports annotation and neighbor coverage.

## Explainability and limitations

KNN explanations show additive contributions from training neighbors. Cosine explanations show signed products of normalized embedding coordinates. The mean fusion fingerprint gate was 0.951947. Inference masking reduced validation AP from 0.095220 to 0.020357 when fingerprints were removed. These diagnostics describe model behavior. Direct binding requires independent orthogonal evidence. Historical rule-based candidate labels lack independent assay review, unknown interactions remain unlabeled, and the already inspected historical test does not substitute for prospective evaluation.

## Tracking and deployment

The six original neural checkpoint records link saved run IDs, validation AP, best epochs and verified hashes. The complete MLflow file-store remains an external dependency. The retained references establish checkpoint identity and selected results. A full replay of the tracking UI requires the original run metadata, metric series and artifacts.

The platform (Next.js, FastAPI and PostgreSQL) is deployed at https://cellscope-ai-gilt.vercel.app, with the research workspace at /workspace. It was redeployed and verified in a browser on 3 December 2026. Its content falls into four categories:

- **Public demonstration (no token):** example molecules with computed RDKit conformers, recorded aggregate evaluation results and all 18 workspace modules.
- **Authenticated research functions (team-issued token):** original-space OpenPhenom cosine retrieval over the 40 frozen V03 catalog compounds, and saved research notes. Requests without a valid token are rejected.
- **Previous private experiments:** the historical Chemical KNN replay and its serving parity were verified in a private deployment. The KNN serving bank is not imported into the hosted deployment, so KNN ranking is disabled there; its results appear only as recorded evaluation.
- **Restricted or pending:** evidence-gated modules remain empty until independently reviewed evidence is imported. Raw microscopy experiments and supervised Siamese retrieval are pending.

This academic package contains no serving banks, model weights or credentials.

## Sources

- Recursion RxRx3-core data card: https://huggingface.co/datasets/recursionpharma/rxrx3-core
- Recursion RxRx3-core overview: https://www.rxrx.ai/rxrx3-core
- EFAAR benchmarking: https://github.com/recursionpharma/EFAAR_benchmarking
- OpenPhenom model card: https://huggingface.co/recursionpharma/OpenPhenom
- Team contributions and the evaluation protocol are included in the academic source archive.
