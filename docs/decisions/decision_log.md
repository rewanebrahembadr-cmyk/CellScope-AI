# Decision log

| ID | Date | Decision | Revisit when |
| --- | --- | --- | --- |
| D001 | 2026-11-27 | Start with metadata and precomputed representations. The P0 package uses the standard library at runtime. | Verified asset manifests and a measured compute budget support adding image or training libraries. |
| D002 | 2026-11-27 | Treat unmeasured compound–gene pairs as unknown. Freeze the candidate protocol before testing and label results from sampled unlabeled pairs accordingly. | Assay-proven negatives, endpoints and target coverage are documented. |
| D003 | 2026-11-27 | Hold chemistry and scaffold evaluation pending approved structure and identity mapping. | Verified structures and sufficient join and scaffold coverage are available. |
| D004 | 2026-11-27 | Separate downstream held-out compound performance from pretraining exposure. Group by compound and audit experiment overlap. | Model lineage and joined metadata make stronger generalization claims testable. |
| D005 | 2026-11-27 | Keep local audit validation synthetic while Hub access is blocked. Provider benchmark source and downloaded label metadata inform feasibility. | Approved access, asset terms and a small real join audit are available. |

See the [data audit](../data/dataset_access_audit.md) for evidence and gate details.
