# Phase 01 · Business Understanding

CellScope AI will rank genes for exploratory follow-up given compound-induced
cellular phenotypes and genetic perturbation references. Screening teams face a
limited assay budget and need a short list with evidence and uncertainty. The
[provider benchmark](../data/dataset_access_audit.md) establishes that morphology
can be compared against reference compound–gene annotations; our access audit
has yet to measure how much of that benchmark is usable in this environment.

| Stakeholder | Decision supported |
| --- | --- |
| Experimental researchers | Select genes for orthogonal follow-up and see coverage, confidence and contextual limitations. |
| DEPI team and instructor | Evaluate scientific validity, implementation quality and reproducibility by phase. |
| Data and compute stewards | Review asset terms, access, resource costs and permissible disclosures. |

## Objectives and hypotheses

- Establish an auditable compound, dose, well and gene reference join, then
  measure retrieval on held-out compounds with fixed candidate rules.
- H1 proposes that phenotype embeddings retrieve annotated genes above a
  seeded random ranking on matched candidate sets.
- H2 proposes that phenotype plus dose improves over phenotype-only scoring.
  Evaluate dose-only performance and compare choices for dose pooling.
- H3 proposes that chemistry adds value after controlling for compound identity
  and related scaffolds. Test only when approved structure coverage supports it.
- Compare similarity and feasible conventional ML and deep-learning models.
  Use matched-cohort ablations, plate/dose robustness tests and model-behavior
  explanations where supported. Biological validation and clinical use are
  outside the project scope.

## Proposed measurable outcomes

| Measure | Decision rule |
| --- | --- |
| Data integrity and coverage | Require zero ambiguous primary joins and zero compound or replicate overlap between fit and held-out partitions. Report exact unmatched and excluded counts, labeled queries, positive coverage and candidate sizes. Agree minimum usable cohort before inspecting test scores. |
| Primary ranking measure | Macro AP on a frozen, annotated or explicitly sampled candidate protocol, with equal weight per eligible compound. AP is the precision-weighted sum of recall increments, emphasizing high-ranked known associations. For sampled unlabeled candidates, interpret AP as retrieval of recorded positives within that candidate design. |
| Secondary measures | Report Recall@10 and MRR for annotated positives, query coverage, runtime and peak memory. Candidate size, annotation prevalence, tie handling and excluded queries accompany all summaries. Use AUROC only with a defensible negative set and clear scope. |
| Evidence of incremental value | Predeclare a meaningful effect margin before unlock. Report paired difference in macro AP and a compound-resampled 95% interval with sensitivity to candidate sampling and batch. A gain claim requires the interval to clear the predeclared margin. Inconclusive and null results are acceptable outcomes. |
| Reproducibility | Record data/label/model/code revisions, split manifest, seeds, preprocessing fit scope, runs and artifacts. Re-run the baseline from its recorded configuration before interpreting comparisons. |

## Risks and decision gate

Incomplete and assay-dependent labels can bias rankings, dose and toxicity can
dominate signal, and shared batches or pretraining exposure can inflate
generalization. The [data audit](../data/dataset_access_audit.md) records checks
for these risks and the unresolved access, terms and identity evidence. The
[literature matrix](../research/literature_matrix.md) leaves novelty pending.
QA for this phase consists of source inspection, explicit proposed metrics and
a traceable decision log. Modeling requires verified rights, usable joined
positive coverage, a defensible candidate protocol and measured resource cost.
If the gate fails, present feasibility evidence and agree a re-scope with the
project lead before making target-retrieval claims.
