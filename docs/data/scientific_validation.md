# Phase 03–04 provider validation

Evidence reviewed on 2026-11-28. The team reports that all three real-data
report parts completed in Colab and supplied the provider facts below. The
specific report artifacts and Drive asset revision were not available in this
workspace. Direct rechecking of the provider card, license and public landing
page was blocked by HTTP 403. The benchmark code inspection remains separate
evidence. New analyses and Phase 05 have yet to run on the supplied copies.

| Question | Provider evidence and decision |
| --- | --- |
| Asset identity and provenance | Recursion names the Hub CSV and OpenPhenom-S/16 Parquet and uses a well-level join. The team's multipart RAR repack is a separate distribution step. Record the source revision and verify independently trusted checksums of the Drive copies before using them as provenance evidence. |
| Asset usage rights | The provider publishes an asset license. Direct license retrieval returned proxy 403 during this review. The Apache 2.0 code license and resource-specific annotation terms do not establish rights for CSV, embeddings, structure fields, annotations or derivative distribution. Obtain the relevant terms and team approval. |
| Dose | The provider documents imaging concentration in µM. Annotation assay `nM_value` is distinct. Verify the unit and series against the Drive repack before enabling within-group comparisons. |
| Compound identities | The benchmark derives a perturbation token by splitting raw `treatment` at an underscore, except for control labels. The provider documents compound synonyms and canonical SMILES. Benchmark string parsing and SMILES alone leave canonical compound identity, salts and stereochemistry unresolved for this copy. |
| Gene and guide identities | The provider describes gene–guide treatment labels. The benchmark uses the derived CRISPR token and joins against reference gene symbols. Gene namespace, guide-to-gene lineage, mapping ambiguity and any anonymization for these supplied copies still require a source dictionary. |
| Controls | The provider uses exact `EMPTY_control` for normalization and excludes compound labels containing `_control` from profiling. Provider categories are exposed in `well_type_label`. Exact category counts are reported separately. Confirm each category’s role and compare only approved equivalent controls. |
| Plate and experiment | Recursion uses `experiment_name` to align batches. The provider documents plate identifiers as local to experiments. Use composite experiment–plate identifiers and verify the actual field in the Drive copy. |
| Cell context | The provider documents HUVEC. Interpret phenotypes in this cellular context and verify the copy’s field and coverage. |
| Replicates | The provider averages embedding records by well, then profiles by perturbation and concentration. Averaging does not identify image sites, technical replicate groups, or independent biological preparations. Keep technical and biological comparisons disabled until grouping and lineage are verified. |
| Reference labels | EFAAR exposes the compound–gene CSV and its matching code. The annotation license file lists other files individually and leaves the compound–gene CSV's terms unresolved. Enable exact overlap only after approval and verified identifier mappings. Unmeasured pairs remain unknown. |

[Recursion benchmark README](https://github.com/recursionpharma/EFAAR_benchmarking/tree/master/RxRx3-core_benchmarks) ·
[provider notebook](https://github.com/recursionpharma/EFAAR_benchmarking/blob/master/RxRx3-core_benchmarks/rxrx3_core_benchmarks_openphenom.ipynb) ·
[concentration constants](https://github.com/recursionpharma/EFAAR_benchmarking/blob/master/efaar_benchmarking/constants.py) ·
[annotation license file](https://github.com/recursionpharma/EFAAR_benchmarking/blob/master/efaar_benchmarking/benchmark_annotations/LICENSE) ·
[RxRx3-core Hub](https://huggingface.co/datasets/recursionpharma/rxrx3-core) ·
[provider asset license](https://huggingface.co/datasets/recursionpharma/rxrx3-core/blob/main/LICENSE) ·
[provider dataset overview](https://www.rxrx.ai/rxrx3-core)

## Phase 05 decision

Review full, uniform and targeted coverage together. Large or unstable batch
effects, sparse strata or inconsistent replicates justify additional audit
before choosing a correction or aggregation. The targeted groups are capped
and selected for within-group coverage, so their estimates need not match
population-weighted effects. Refit modeling transformations inside training
folds once the data and split gates pass. Nothing in the current notebook
selects a modeling transformation or drops outliers from the source data.
