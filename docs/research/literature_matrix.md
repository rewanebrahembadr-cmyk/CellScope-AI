# Preliminary literature matrix

Source mapping assembled 2026-11-27. Recursion's public EFAAR and microscopy
repositories were inspected directly. Paper links are bibliographic references
for full-text review. No published performance values were transcribed.

| Source | Task and evaluation evidence | Use in CellScope and limitations |
| --- | --- | --- |
| [Recursion, EFAAR benchmark code and associated preprint](https://doi.org/10.1101/2022.12.09.519400) · [implementation](https://github.com/recursionpharma/EFAAR_benchmarking) | Perturbation maps and recovery of biological relationships; RxRx3-core notebook and code include absolute-cosine compound–gene retrieval with AP and AUC. | Strong comparator for task and profile aggregation. Audit sampled alternative labels and separate published gene-map experiments from the RxRx3-core notebook. |
| [Masked Autoencoders for Microscopy are Scalable Learners of Cellular Biology, CVPR 2024](https://arxiv.org/abs/2404.10242) · [official repository](https://github.com/recursionpharma/maes_microscopy) | Self-supervised masked image modeling for cellular microscopy and biological representation. | Motivates embedding-first evaluation. Verify the exact OpenPhenom version and training exposure separately. |
| [The ChEMBL Database in 2023, Nucleic Acids Research 2024](https://doi.org/10.1093/nar/gkad1028) | Curated bioactivity database with different assay types and biological endpoints. The EFAAR README names ChEMBL among annotation resources. | Investigate target provenance and chemical identifiers. Measurement and target confidence depend on the originating assay. |
| [BindingDB in 2015, Nucleic Acids Research 2016](https://doi.org/10.1093/nar/gkv1072) | Database of protein–ligand binding measurements. The EFAAR README names BindingDB among annotation resources. | Trace evidence for benchmark associations where possible and preserve assay semantics. Unreported measurements remain unknown. |
| [The IUPHAR/BPS Guide to PHARMACOLOGY in 2024](https://doi.org/10.1093/nar/gkad944) | Curated ligand and target information. The EFAAR README cites the guide. | Candidate evidence source for resolving identity and evidence class, subject to terms and coverage. |

The proposed contribution is a controlled comparison of dose and potentially
chemistry ablations for held-out compounds on a shared, leakage-audited protocol.
Prior-art overlap and novelty remain open pending full-text review of phenotype
and chemistry fusion, dose-conditioned retrieval and compound-disjoint benchmarks.
