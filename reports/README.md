# Reports

Keep reviewed summaries and figure references here. Write local generated
artifacts under `reports/generated/` and check redistribution terms before
publishing data-derived outputs.

## Optional Colab publishing

1. After confirming the project and dataset terms permit GitHub storage of the
   aggregates, create a fine-grained GitHub personal access token for
   `owner/private-research-repo` only. Grant repository **Contents:
   Read and write**. GitHub provides read-only Metadata permission.
2. In Colab, open **Secrets** (key icon), add
   `CELLSCOPE_GITHUB_REPORT_TOKEN`, and enable **Notebook access** for the
   master notebook. Keep the token out of cells, files, and output.
3. In the setup cell, set `PUBLISH_AUTHORIZED_AGGREGATES = True` only when the
   run's aggregates are approved for sharing. Run the notebook on CPU as usual.

The notebook saves its full audit JSON on Drive before attempting publication.
If the secret or GitHub is unavailable, use the Drive copy. That copy may
include more detail than the GitHub reports. Publishing verifies that the
destination is private and adds one non-forced commit to
`research-reporting`. Each category uses a UTC-timestamped JSON
report and a `latest.json` index. An EDA plot can accompany its JSON.

| Directory | Published content |
| --- | --- |
| `reports/dataset_audit/` | Allowlisted counts and resource metrics from the audit |
| `reports/eda/` | Aggregate group counts and a generated dose-coverage PNG |
| `reports/experiments/` | Allowlisted numeric run summaries once real experiments exist |
| `reports/evaluation/` | Allowlisted numeric evaluation summaries once real evaluations exist |

Later experiment and evaluation cells can use the embedded `publish_reports`
function with their category and approved numeric measures. No placeholder
experiments are generated. Before enabling publication, review whether even an
aggregate could reveal restricted information in your dataset.
