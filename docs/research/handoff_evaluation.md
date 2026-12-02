# Evaluation protocol

Freeze one eligible gene candidate universe and one set of evaluation compounds.
Report query and positive coverage, exclusions and treatment of unlabeled
alternatives. Use validation for selection and the test partition only after
the protocol and preprocessing choices are locked. Compare seeded random and
raw cosine retrieval before considering trained models. Use macro AP,
Recall@5/10 and MRR with compound-level uncertainty. Incomplete annotations
limit claims to recovery of recorded associations. Use AUROC or classification
metrics only when the label design supports them. Control for dose, plate
and identity leakage, and keep scaffold evaluation separate from the primary
structural-group split. Morphological similarity cannot establish binding.
