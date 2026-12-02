# V3 feature verification matrix

The production-build Chromium audit used the authenticated real V03 and
historical KNN catalogs. Graph and search positive paths used a browser-only
synthetic fixture. They also exercised the real empty-evidence paths. Fixture
edges were never stored or presented as scientific data.

| Workspace module | Feature exercised | Result and scope |
|---|---|---|
| Dashboard | Command center and compound CTA | Pass |
| Research Workspace | Save and reload an internal note in PostgreSQL | Pass, transient notes removed |
| Research Report Generator | Preview and download Markdown with current method and provenance | Pass |
| Dataset Explorer | Switch wells/groups and select validation; verify catalog/reference counts | Pass |
| Cell Morphology Explorer | Select two compatible profiles, compute cosine, filter PCA, inspect feature 383 | Pass, verified V03 PCA |
| Compound Intelligence | Global search empty result and select a real compound | Pass |
| Interactive Molecular Viewer | Reject malformed SMILES, generate conformer, inspect a selected atom | Pass |
| Compound Comparison | Side-by-side descriptors and identical-selection guard | Pass |
| Dose Analysis | Real empty-dose notice and illustrative curve slider | Pass, no empirical dose response |
| AI Target Prioritization | Live cosine and historical KNN, separate disabled reviewed option | Pass |
| Explainable AI Center | Expand live neighbor terms; inspect signed cosine terms in offline check | Pass |
| Gene and Pathway Explorer | Search empty real catalog and filter a synthetic record | Pass |
| Biological Knowledge Graph | Real empty state, fixture relationship filter, edge and node control | Pass |
| Research Assistant | Submit query against empty real evidence and a browser-only fixture | Pass |
| Model Comparison | Advanced validation panel, scaffold filter, split and reconstruction metric family | Pass |
| AI Architecture Explorer | Select GNN and fusion cards; verify validation metrics and gate annotation | Pass |
| Experiment History | Observe advanced summary, six verified original checkpoint/run references, logged validation AP and saved leader reference | Pass, complete advanced file-store unavailable |
| Methodology and Scientific Evidence | Scientific workflow link navigates to landing section | Pass |

Desktop, 820 px tablet and 390 px mobile layouts passed the horizontal
overflow checks. The responsive check included the dashboard and model
comparison. This was a targeted functional audit and did not certify complete
accessibility or every viewport and device.

## Reproduce the checks

Use a disposable authenticated deployment with approved inputs. Exercise each
feature in the table and record the result. Browser-only synthetic edges can
exercise positive evidence controls without adding scientific claims.
