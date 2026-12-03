# Recorded execution outputs: provenance

These notebooks are the archived executed originals from the project Google Drive. Their cell sources and saved outputs are unchanged. The only modification is the removal of Colab `executionInfo.user` metadata (account display names and IDs). Nothing was re-run, retrained or regenerated for the academic submission.

| Notebook | Author role | Executed | Code cells / with outputs | Original SHA-256 (as on Drive) | Published copy SHA-256 | Drive file ID | Note |
|---|---|---|---|---|---|---|---|
| `01_Modeling.ipynb` | Team Member 04 (modeling kit) | 2026-11-30 02:26–02:42 UTC | 15 / 14 | `cf0c31490adb22a1897bad15eb1aaea920641cb56a5e613f175b7b26cd10cdfe` | `706121129d9321fc16a6f2b52c6d3bd0036e2f401dd5dd31b3f1831abfcfa914` | `1XIT9cuHR4JiG2tXDOcw6TO3jCpbFZ2kf` | Also inventoried with the same SHA-256 by the Member 05 handoff (03_Modeling_Handoff/inventory.json). |
| `CellScope_Advanced_Ranking.ipynb` | Project leadership (advanced validation) | 2026-12-01 12:08 UTC (last cell timestamp) | 5 / 4 | `8b9a12b497fe3622e70bc2638e795b3722e44015964063234bdbb7bb205a40c7` | `7595ec8c616f621417b7c19164fb3d4d63290c30b90a8b80c6ae1a438c305ba3` | `18ZVs2SORt4aG7lWjI_KxgaNRj3IT5ED2` | Validation only; the test split is not loaded. |
| `CellScope_KNN_Replay.ipynb` | Project leadership (historical KNN replay) | 2026-12-01 11:38 UTC | 2 / 2 | `ac4330363b2c49a82fb8c5ff257132671d7761b2377d73ee93d07832c6d86f39` | `336627cea1a23bb801d381f935486c4c0319d589007da26109dcb095f03dfed6` | `1ErsAaPqL3yA636RDMi0nMKLNTIhVqAvk` | Read-only replay of the Member 04 data and checkpoint. |

`figures/` holds the five PNG outputs saved in `01_Modeling.ipynb` (cells 18 and 22), byte-for-byte.

## What these outputs contain

Only aggregate values: split sizes, label-ledger counts, metric tables with bootstrap intervals, and model-level charts. There are no per-well records, compound structures or gene-level predictions.

## What is not available

- The saved outputs of the master notebook's phases 01–06 (data collection, audit, EDA, preprocessing and feature engineering). The Colab copy of `CellScope_AI.ipynb` on Drive holds no outputs, and no EDA report files were found in the project Drive folders. The team-reported audit figures in the notebook text are not backed by a saved output here.
- The complete original MLflow file-store and the Member 05 analysis notebook (`Member05_Research_Analysis (1).ipynb`); only their recorded aggregate tables are used in the platform.

Labels are historical rule-based IC50 candidates without independent assay review. The historical test split had already been inspected, so it is not a fresh holdout.
