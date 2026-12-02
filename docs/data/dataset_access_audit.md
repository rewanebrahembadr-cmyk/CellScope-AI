# RxRx3-core and OpenPhenom feasibility audit

Evidence collected 2026-11-27. The audit inspected Recursion's public benchmark
README, notebook, Python source and label CSV. It did not execute the notebook
or retrieve the Hugging Face artifacts.

| Artifact | Format and evidence | Access, size and terms |
| --- | --- | --- |
| RxRx3-core images | Provider documents loading through Hugging Face Datasets. Physical shard format, channel encoding and image count remain unverified. | Hub repository tree and card requests were denied by the cloud proxy. Bytes, gating and license remain unverified. |
| RxRx3-core metadata | Provider names `metadata_rxrx3_core.csv`. | Direct file HEAD denied at the proxy. Byte size and asset terms unverified. |
| OpenPhenom embeddings | Provider names `OpenPhenom_rxrx3_core_embeddings.parquet` and uses OpenPhenom-S/16. | Direct file HEAD denied at the proxy. Bytes, dimensions, row count and asset terms unverified. |
| OpenPhenom weights and inference example | Model repository and RxRx3-core inference notebook are linked by the provider. | Model card request denied. Checkpoint format, bytes, usage terms and pretraining manifest unverified. No weights needed for the embedding-first plan. |
| EFAAR code | Python package and Jupyter notebook readable from GitHub raw. | Repository code license is Apache 2.0. Its annotation directory describes separate terms for multiple resources. |
| EFAAR compound–gene references | CSV downloaded from GitHub raw. Header fields are `gene_symbol,nM_value,measurement_type,database,treatment`. | 132,593 bytes, SHA-256 `7d34ef38abf665e5e243e8c0c307641f53dc080731a9aaf6c2f289527b089c71`. The annotation license file does not list terms specifically for this CSV. Verify reuse and redistribution with the provider. |

Sources: [RxRx3-core Hub](https://huggingface.co/datasets/recursionpharma/rxrx3-core),
[OpenPhenom Hub](https://huggingface.co/recursionpharma/OpenPhenom),
[EFAAR RxRx3-core instructions](https://github.com/recursionpharma/EFAAR_benchmarking/tree/master/RxRx3-core_benchmarks),
[EFAAR code license](https://github.com/recursionpharma/EFAAR_benchmarking/blob/master/LICENSE),
[annotation terms](https://github.com/recursionpharma/EFAAR_benchmarking/blob/master/efaar_benchmarking/benchmark_annotations/LICENSE),
[reference CSV](https://raw.githubusercontent.com/recursionpharma/EFAAR_benchmarking/master/efaar_benchmarking/benchmark_annotations/compound_gene_interactions.csv).

A proxy denial establishes the limitation of this machine's current access.
Provider-side access and licensing decisions require inspecting the artifact cards
and terms through an approved connection. The full RxRx3 archive discussed in the
[EFAAR README](https://github.com/recursionpharma/EFAAR_benchmarking)
(per-plate Parquet in `embeddings.tar`) is a different distribution. Its contents
and access conditions cannot establish RxRx3-core properties.

## Join contract and evaluation gate

The notebook averages embedding rows by `well_id` and joins well metadata on the
same key. It selects `feature_*`, uses `experiment_name` for batch alignment
and groups by `perturbation_type`, derived perturbation and `concentration`.
It derives perturbation by taking a prefix of `treatment` except for controls.
Verify metadata key uniqueness, unmatched wells both ways, embedding rows per
well, normalization control availability, image-to-well/site/channel identifiers,
plate/experiment cardinalities and literal treatment parsing. The full CSV and
Parquet schemas, dose units, explicit plate key, guide-to-gene mappings and
reference gene namespace remain unverified. Preserve raw identifiers and inspect
mapping collisions before adopting the notebook's treatment parsing.
[Provider notebook](https://github.com/recursionpharma/EFAAR_benchmarking/blob/master/RxRx3-core_benchmarks/rxrx3_core_benchmarks_openphenom.ipynb)

The reference CSV has 2,921 records and distinct treatment–gene pairs, 779
distinct treatment strings and 351 distinct gene symbols, counted by Python CSV
parsing on the downloaded file. These are **reference file counts**. Dataset
overlap, supported positives, and usable evaluation queries remain unknown.
The code intersects annotations with profile identifiers and scores with
absolute cosine per concentration or maximum over concentrations. Its default
activity cutoff is 1,000 nM. The candidate sampler excludes actives and
intermediate annotated pairs through 10,000 nM, then draws from the remaining
pool, which can include unmeasured pairs. Measurements and assay contexts vary.
Audit provenance and endpoint comparability before assigning trusted labels.
Call sampled alternatives unlabeled and report candidate coverage, sampling
seeds, exclusions and sensitivity. Treat any faithful benchmark reproduction as
a benchmark comparison with its sampling assumptions. The annotation file and
provider implementation establish a plausible retrieval design. Label-to-profile
overlap must be demonstrated before a usable evaluation can be claimed.
[Benchmark source](https://github.com/recursionpharma/EFAAR_benchmarking/blob/master/efaar_benchmarking/benchmarking.py)

The reference CSV has no SMILES, InChIKey or structure field. The benchmark
notebook does not use a structure join. Availability in the full distribution is
unverified. Before enabling chemistry, check provider-approved identity links
and structure reuse terms, then validate salt, stereochemistry and ambiguous
name handling. Keep chemistry features and scaffold splits conditional.

## Compute and storage

The audit and fixture smoke check ran on CPU. The filesystem reported about 60
GiB available at audit time. Begin with approved metadata and Parquet footer and
row-group inspection. Measure bytes, representative memory and processing time
before loading full embeddings. Dense float32 vectors alone require `4 × N × D`
bytes for `N` rows of dimension `D`, plus metadata, parsing overhead and any
copies. A dense score block for `Q` queries and `G` candidates takes
`4 × Q × G` bytes at float32. Use column projection, row batches and bounded
score blocks if required. Full image storage and GPU memory have no verified
estimate. Budget checkpoint and shard sizes, decompressed intermediates and a
representative GPU inference batch only after access and license review. No
training or inference was run.

## Leakage and biological confounding

Group doses, wells, sites and replicates by canonical compound across downstream
splits. Check plate, experiment and control distributions, cross-plate
replication and performance on held-out batches where feasible. Fit PCA,
scaling, thresholds and model selection using training or validation partitions
as appropriate. Report any separately specified adaptation using held-out plate
controls. Document OpenPhenom pretraining overlap independently of downstream
split disjointness. Do not claim unseen-compound pretraining generalization
without exposure evidence. Audit annotation circularity, assay selection and
target popularity. Compare dose-only and batch controls and stratify by dose,
gene/reference quality and viability proxies where verified. Cytotoxicity,
cell count, shared cellular stress, off-target activity, guide efficiency and
cell-context differences can produce correlated morphology. Similarity is
evidence for prioritizing a follow-up hypothesis. Direct binding requires
orthogonal evidence.
