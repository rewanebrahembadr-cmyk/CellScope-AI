# Independent research track

Recursion's benchmark README documents loading RxRx3-core raw images using
the Hugging Face Datasets client. The cloud proxy returned HTTP 403 for the
Hub, so shard layout, streaming support, exact channels, bytes and asset
terms could not be verified here. An authorized team-provided TIFF subset is
a smaller independent path. Do not use full RxRx3 archive properties as
evidence for RxRx3-core. Confirm rights, license and channel provenance
before importing files. [Recursion benchmark](https://github.com/recursionpharma/EFAAR_benchmarking/tree/master/RxRx3-core_benchmarks) ·
[RxRx3-core dataset](https://huggingface.co/datasets/recursionpharma/rxrx3-core)

## Colab launch

Open CellScope_AI_Leader_Research.ipynb on the private branch. Authorize Drive
and run all cells. The approved input is
MyDrive/CellScope_AI_Modeling_Handoff/V03. Use a GPU runtime when available
for the graph and fusion trials. A CPU fallback is provided. Outputs go to
MyDrive/CellScope_AI_Leader_Research, including an isolated MLflow store.
No existing test assignment or member result is changed.

The default fits three bounded variants against original morphology with
600 training groups, up to 150 validation groups and six selected wells per
group. Its metrics are reconstruction and runtime unless reviewed
annotations are available. Morphology-aware fusion can reconstruct features
partly from its inputs, so its reconstruction score cannot establish better
target retrieval. Validation annotation recovery is optional and uses the
same frozen candidate set for seeded random, raw morphology, fingerprint,
graph and gated representations. Unknown pairs remain unmeasured. An optional Siamese run fits a shared residual encoder to reviewed positive
training pairs with an identity anchor and compares both representations on
the same validation query and gene universe. The anchor preserves the original
coordinate system as a reference and limits representational collapse.

The optional image path accepts a permitted CYX TIFF subset with a verified
well/channel manifest under MyDrive/CellScope_AI_Authorized_Images. It selects
at most 48 groups per partition and reads one stack at a time, bounded at
8 million pixels. With eight float32 channels a decoded stack stays within
roughly 32 MB before resize and intermediate tensors. This excludes loader
overhead, original storage and pretrained weight downloads. It requires
access to torchvision pretrained weights. The adapter fits on training wells
only. Same-well validation reports agreement with OpenPhenom and optional
annotation recovery. A real run must measure the actual time and memory.
