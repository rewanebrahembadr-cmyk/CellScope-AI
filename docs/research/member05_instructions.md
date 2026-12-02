# Advanced research reproducibility guide

Use frozen checkpoints and results from the original modeling runs where authorized. Record the artifact version and preserve provenance when exporting additional experiments.

Read the inventory and confirm split labels, configurations, metrics and
artifact completeness before comparing models. Check that Chemical KNN's
reported advantage holds on the same candidate genes and compound groups,
with identical labels and split policy. Audit the ranking loss and how
unmeasured associations enter training and scoring. Unknown interactions
remain unlabeled. Review existing ablation, bootstrap and scaffold results
before deciding whether more experiments are needed.

Explain KNN through the actual neighbors, distances, aggregation and influence.
Audit feature importance and the availability, scale and reliability of the
morphology and chemistry modalities. Use perturbation or attribution methods
appropriate to the fitted model. Record concrete evidence for selected
biological hypotheses and keep assay, pathway and direct-binding claims
separate.

Tune improvements using training and validation. Analysis-driven reuse of
the existing test set is exploratory and must be disclosed. Report coverage,
paired compound-level uncertainty and limitations. Continue tracking in a
new MLflow store and refer back to the original run IDs. Keep reports,
figures, checkpoints and notes within the approved Drive folder.

The notebook can reconstruct an explicitly described Torch sequential model
with tensor-only loading, or load a Chemical KNN reference bank stored as
non-object NPZ arrays. A model without a matching frozen architecture,
feature order or a supported checkpoint format remains flagged for review.
Retrieve the corresponding definition and use a trusted export supervised by
the project team before explaining model predictions.
