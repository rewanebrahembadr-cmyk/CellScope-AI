# CellScope AI — Intelligent Drug Discovery & Target Prioritization

**Authors** · Rewan Ebrahem Badr (Team Leader), Saied Salah Saied, Youssef Wael Nagah, Rewan Mousa Abd Elaati, Mohamed Fathi Hamed, Mohamed Darwish Hemida

Digital Egypt Pioneers Initiative (DEPI)

*From Cellular Phenotypes to Molecular Insights.*

## Competition demonstration

1. Open the standalone HTML in Chrome and enter the workspace. State that the offline copy uses illustrative entities for interactions and recorded aggregate results for model comparison.
2. Open Model Comparison. Explain the validation cohort of 64 compounds and the selection of Chemical KNN (Macro AP 0.304907). Show the historical test result separately (0.248346 across 60 compounds). The GNN and adaptive gated fusion experiments used validation only.
3. Inspect a molecule in the viewer. Open Explainable AI and describe which score terms the authenticated research platform exposes. Chemical KNN decomposes scores into additive training-neighbor contributions. OpenPhenom cosine decomposes its score into signed normalized coordinate products.
4. Open the evidence workspace. The reviewed evidence gate is independent of the historical IC50 candidate labels. Unmeasured interactions remain unknown. Direct binding requires orthogonal measurement.
5. Export a Markdown report and show which evidence is present. The locally built offline HTML works without network access or credentials. Actual query profiles and live scientific inference are available only through an authorized private deployment.

## Questions for the defense

**Why did simpler retrieval lead?** Chemical KNN used local fingerprint similarity directly. The neural models had to learn rankings from the available incomplete supervision. The experiment did not isolate the effects of data size, missing annotations or architecture.

**What did the fusion model use?** Its mean fingerprint gate was 0.951947. Inference masking reduced AP from 0.095220 to 0.020357 when fingerprints were removed. This finding describes the model on the validation cohort.

**What would change the research decision?** A fresh scaffold-aware evaluation with independently reviewed endpoints, explicit annotation coverage and matched compound subsets could establish when morphology adds useful information.

[Academic report](../submission/final_report.md) · [Evaluation protocol](../research/handoff_evaluation.md) · [Platform architecture](production_architecture.md)
