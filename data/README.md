# CPU dataset audit

The user supplied three Drive files for this audit. The notebook's original
Colab output reported the mount and rounded sizes of 23.71, 200.00 and 103.69
MiB for the CSV and two RAR volumes, respectively. This is historical
presence evidence. Exact bytes, hashes, provenance and data contents await a
new run. Check asset-specific access and use terms before processing. If
acquiring copies, use the approved provider route or a team-authorized transfer
of the exact multipart repack. Record the provider revision, repack provenance
and any independently trusted checksums. Keep both volumes together and retain
their original names. [Provider and annotation evidence](../docs/data/dataset_access_audit.md)

## Existing Colab notebook

1. Open the existing master notebook in Colab. Select **Runtime → Change
   runtime type → Hardware accelerator → None**.
2. Choose **Run all** and authorize Drive when prompted. The notebook installs
   its dependencies and UnRAR. It reads the three inputs from
   `/content/drive/MyDrive/Depiii` and stages the extracted Parquet in local
   scratch. Allow room for the Parquet and tool temporary files with at least
   256 MiB of headroom. The default member cap is 8 GiB.
3. After a successful run, find the versioned audit and EDA parts in
   `MyDrive/CellScope_AI_audit`. Leave optional chemistry and reference inputs
   unset until their terms and identity mappings are confirmed.

Repository access may be required to open a private GitHub link. Once the
notebook is open, its runtime needs Drive authorization and network access to
the configured package sources. The raw inputs remain on Drive. Keep reports
in approved storage and clear notebook outputs before committing.

The notebook scans small projected Parquet batches. The CSV and well-key counts
remain in memory. The report includes projected batch bytes, a dense float32
estimate, free scratch space and Linux peak RSS. A repeat extraction in the
same kernel replaces the previous local copy.

## Maintainer synchronization

Edit `src/cellscope/dataset_audit.py`, `configs/notebook-requirements.txt` or
`data/manifest.json` as appropriate, then run `python scripts/sync_notebook.py`.
The repository checks use `--check` to reject stale generated cells.

Only this README, the dictionary and the manifest are tracked under `data/`.
Place optional local inputs in ignored `data/raw/` and generated data in ignored
`data/processed/`. The notebook displays the results and saves an aggregate report on Drive. Verify permission before sharing outputs or populated manifests.

## Advanced Phase 03 and 04 outputs

The notebook adds cohort-wise schema and missingness summaries and bounded
embedding visualization. PCA and UMAP operate on a seeded sample of up to
6,000 matched wells. This is a uniform sample. Sparse compounds, controls or
replicates can be missed. UMAP uses one worker and may spend time compiling on
its first CPU run. Set `RUN_UMAP = False` to run the other analyses if needed.
All visualization fits are disposable.

Set verified identity, plate and replicate group fields explicitly for the
corresponding contrasts. Set `DOSE_COMPARABLE` only after confirming the reported
positive concentrations are comparable within each compound–experiment group.
Enable chemistry and reference analyses only with authorization and verified
mappings. Under `MyDrive/CellScope_AI_audit/`, find `Part_01_Data_Audit_V01`,
`Part_02_Advanced_EDA_V01` and `Part_03_Scientific_EDA_Completion_V01`.
Repeated runs allocate the next available suffix for each part. Prior folders
remain available and the run timestamp is inside the JSON. EDA parts contain
summary JSON, PNG figures and a Markdown scientific insights report. Set `SAVE_ADVANCED_EDA = False` if those aggregates may not be stored
on Drive. The optional GitHub publisher sends a narrower numeric subset
and the previously supported aggregate dose-coverage figure.

If setup reports stale loaded packages in Colab, choose **Runtime → Restart
session** and then **Run all** in the same runtime. Do not disconnect or delete
the runtime. Setup checks both the installation and currently loaded modules,
including the pinned NumPy, Numba and llvmlite combination. GitHub publishing
remains off by default.

## Phase 05 and 06 execution

1. Open the existing notebook, select a CPU runtime and authorize Drive. Confirm
   permission to process the Drive copies before setting PHASE05_APPROVED to
   true. This enables the aligned core inventory and separate CRISPR
   reference-well cohort. The runtime cross-tab is also saved in Part 04.
2. To execute compound splitting and train-only scaling, confirm authorization
   to use the canonical SMILES in this repack, review mapping consistency and
   set STRUCTURE_USE_APPROVED to true. The notebook checks for the literal
   SMILES column (case-insensitively); set SMILES_COL only if a different
   verified field is required. Standardized parent structures define
   conservative split groups. Ambiguous aliases, missing structures and
   known compound control overlaps are withheld. Review the exclusions in
   Part 04 before treating the result as a modeling cohort.
3. Keep DOSE_COMPARABLE off until the local dose field and comparisons are
   confirmed. Keep PHASE05_REPLICATE_COL unset until a scoped group identifier
   is verified. A compound split can proceed without it, with the remaining
   lineage risk recorded. Keep the default no-control normalization unless
   the local plate field and comparable reference types are verified.
4. GENE_NAMESPACE_VERIFIED enables gene aggregation after checking gene
   identifiers and guide lineage. RUN_FOLD_PROJECTION enables a bounded
   training-only preview. SAVE_PROCESSED_PARQUET permits well-level and
   feature files only when approved for Drive storage. Raw reference wells
   and gene profiles use the original embedding space.
5. Use Run all. The default skips the earlier sampling-heavy EDA. Enable
   RUN_EXTENDED_EDA and SAVE_ADVANCED_EDA together for a deliberate refresh.
   Part 04 and any executed Part 05 are versioned under MyDrive/CellScope_AI_audit.
   Previous report versions are preserved. Publishing remains off.

The runtime audit uses perturbation type and literal well categories jointly.
Missing or conflicting categories stay unresolved in the absence of an
independent control marker. A structural split group is not an asserted
registry compound ID. Unknown replicates, labels and identities remain
unresolved. Gene references need representation alignment with transformed
compound queries before retrieval. No model training is performed.

## Internal modeling handoff

Open the master notebook on CPU, connect Drive and select Run all. Approved core
preprocessing and molecular settings and handoff export are preconfigured.
The package is versioned under MyDrive/CellScope_AI_Modeling_Handoff.
Keep it in authorized internal academic storage. Read handoff_manifest.json
before using the package. Existing Part 01–03 paths are recorded in the
manifest and the data quality summary, without regenerating or copying them.

The notebook checks reconstructed split totals against the reported 52,382
compound wells and 1,596 structural groups and compares exact assignments if
an approved original file is available. Its optional evidence files belong
in the handoff root's _approved_inputs directory:

| File | Required contents |
| --- | --- |
| data_splits.csv | Original well_id, structural_group and split assignments for exact comparison |
| gene_namespace_approval.json | field, verified=true, and evidence of gene namespace and guide mapping |
| reference_approval.json | internal_reuse_approved=true and evidence of approved EFAAR annotation reuse |
| compound_crosswalk.csv | treatment, structural_group and evidence from reviewed aliases |
| gene_crosswalk.csv | gene_symbol, reported_gene and evidence from reviewed identifiers |

When evidence is unavailable, the exporter records the missing artifacts.
Raw concentration is retained and transformed dose remains deferred without
copy-specific unit and comparison verification. No annotations or raw
assets are published to GitHub. The handoff does not run modeling, tuning or
evaluation.

## Targeted completion of V02

Open the master notebook in CPU Colab, authorize Drive and choose **Run all**.
The default V02 mode uses the existing MyDrive/CellScope_AI_Modeling_Handoff/V01
package and skips the raw dataset, Phase 01–06 execution and plotting. Keep V01
in place. The runner copies existing artifacts once to V02, aggregates
unambiguous query-guide wells into original-space gene profiles, and writes
CellScope_AI_Modeling.ipynb into V02. Share the approved V02 folder and that
notebook with Team Member 04 through Drive. The starter reads Drive data and
needs access to neither GitHub nor the original dataset. It exposes a
partition loader and leaves training to Team Member 04.

The provider annotation is public to read. The repository has an Apache 2.0
root license, and the annotation folder lists separate conditions for five
named datasets. It provides no explicit entry for the compound–gene CSV.
Before distributing the CSV or its mapped derivatives in V02, confirm the
applicable license or obtain permission. Record the evidence in
MyDrive/CellScope_AI_Modeling_Handoff/_approved_inputs/reference_approval.json
with internal_reuse_approved set to true and a nonempty evidence field.
The V02 path then checks the source SHA-256 and matches identifiers
automatically. It requires no manually maintained crosswalks. Re-running
after approval updates V02 and preserves V01.

The annotation inspected on 2026-11-29 contained 2,921 rows. The recorded
measurement labels included 2,566 IC50, 179 EC50 and 176 mixed EC50/IC50 rows.
Exact compound labels and the provider benchmark’s underscore-prefix
convention are checked against unique V01 structural groups. Conflicting
groups are withheld. Genes are matched only through exact reported strings
with unambiguous treatment mappings. This establishes coverage within those
namespaces. It does not establish external aliases or assay equivalence.
The candidate rule flags single IC50 measurements above zero and at most
1,000 nM for additional review. Mixed endpoints, unsupported assays and
unmeasured pairs yield no confirmed negative labels.

[Provider annotation](https://github.com/recursionpharma/EFAAR_benchmarking/blob/master/efaar_benchmarking/benchmark_annotations/compound_gene_interactions.csv) ·
[Repository license](https://github.com/recursionpharma/EFAAR_benchmarking/blob/master/LICENSE) ·
[Annotation notices](https://github.com/recursionpharma/EFAAR_benchmarking/blob/master/efaar_benchmarking/benchmark_annotations/LICENSE)

## Final V03 handoff

V03 finalization remains available from the successful V02 when packaging-only mode is disabled.
The project lead confirmed authorization for internal academic processing under
the DEPI Ministry program on 29 November 2026. This records user-confirmed
authorization. Independent license verification and any public redistribution
or publication review remain deferred.

Open the master notebook in CPU Colab and choose **Run all**. Authorize Drive
if prompted. The notebook reads the existing V02 compounds, splits and gene
profiles and writes a separate V03 package under MyDrive/CellScope_AI_Modeling_Handoff.
No approval marker is needed. The official annotation is hash-verified before
mapping. Coverage and exclusions are written to reference_coverage.json. The
nullable candidate supervision field is 1 only for a single IC50 measurement
above zero and at most 1,000 nM. These rows still require assay and target review.
All other rows remain unlabeled for supervision. The separate starter in V03
uses only the authorized Drive package.

## Team Member 04 delivery kit

The Member 04 packaging mode uses the existing V03. Open it in Colab,
authorize Drive if prompted and choose **Run all**. The output is
MyDrive/CellScope_AI_Member04. It contains 01_Modeling.ipynb, the required
V03 subset in 02_Data, 03_Instructions.md and a structured 04_Results.
V03 is preserved. Reruns verify the existing kit and preserve results.
No source analysis or training runs during packaging.

Share the kit through Drive for authorized internal academic use. Team
Member 04 can add the shared folder as a My Drive shortcut named
CellScope_AI_Member04, then open 01_Modeling.ipynb with Colab. The notebook
loads the training split and computes unlabeled random and cosine rankings.
The team member implements the trained models and final comparisons.

## Team Member 05 delivery kit

Place the returned, completed Member 04 delivery at
MyDrive/CellScope_AI_Member04. Open the master notebook in Colab, authorize
Drive and choose **Run all**. Default mode inspects the returned notebook
and result inventory, excludes “Copy of” variants, and writes
MyDrive/CellScope_AI_Member05. It leaves the original delivery intact.
The materialized inventory reports actual files and checkpoint format
support. Saved metric paths still require scientific review of their contents.

Share the approved kit through Drive. Team Member 05 opens
01_Advanced_Research.ipynb. If needed, add the shared folder as a shortcut
named CellScope_AI_Member05 at the top of My Drive. The notebook checks
checkpoint/config compatibility on CPU for supported formats, loads frozen
features and exposes the original results. No new model is trained.
