"""Read-only retrospective evaluation using the original checkpoint and frozen inputs."""

import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from chemical_knn import (
    bootstrap_mean,
    morgan,
    retrieval_metrics,
    score_neighbors,
    validate_arrays,
)


def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def discover(drive):
    member = drive / "CellScope_AI_Member05"
    candidates = [
        member / "03_Modeling_Handoff/04_Results",
        drive / "CellScope_AI_Member04/04_Results",
    ]
    return next((path for path in candidates if (path / "checkpoints/chem_knn_seed0.npz").is_file()), None)


def verify_replay(root, results):
    checkpoint = results / "checkpoints/chem_knn_seed0.npz"
    if checkpoint.stat().st_size > 64_000_000:
        raise ValueError("Checkpoint exceeds the bounded replay size.")
    with np.load(checkpoint, allow_pickle=False) as archive:
        fingerprints = archive["train_fingerprints"]
        positives = archive["train_positives"]
    validate_arrays(fingerprints, positives)
    if fingerprints.shape != (277, 2048) or positives.shape != (277, 734):
        raise ValueError("Checkpoint dimensions differ from the supplied historical notebook.")
    contract = results / "checkpoints/chem_knn_seed0.replay.json"
    if not contract.is_file():
        raise ValueError("The checkpoint lacks an authoritative ordered training/gene axis and frozen scorer configuration (chem_knn_seed0.replay.json).")
    config = json.loads(contract.read_text())
    hashes = {
        "checkpoint_sha256": file_hash(checkpoint),
        "handoff_sha256": file_hash(root / "handoff_manifest.json"),
        "splits_sha256": file_hash(root / "06_Data_Splits/data_splits.csv"),
    }
    if any(config.get(key) != value for key, value in hashes.items()):
        raise ValueError("Checkpoint or split hashes disagree with the frozen configuration.")
    scorer_source = results.parent / "01_Modeling.ipynb"
    if not scorer_source.is_file() or config.get("scorer_source_sha256") != file_hash(scorer_source):
        raise ValueError("The scorer configuration must identify the exact original modeling notebook.")
    if (config.get("radius") != 2 or config.get("fp_size") != 2048 or type(config.get("chirality")) is not bool
            or config.get("metric") != "tanimoto" or config.get("gene_tie_break") != "identifier_ascending"):
        raise ValueError("Unverified or unsupported fingerprint, similarity or ranking tie configuration.")

    assignments = pd.read_csv(root / "06_Data_Splits/data_splits.csv", dtype=str)
    if (assignments[["well_id", "structural_group", "split"]].isna().any().any()
            or assignments.well_id.duplicated().any() or assignments.groupby("structural_group").split.nunique().ne(1).any()):
        raise ValueError("Invalid frozen split assignments.")
    partitions = assignments.drop_duplicates("structural_group").set_index("structural_group").split.to_dict()
    compounds = pd.read_parquet(root / "03_Processed_Data/processed_compounds.parquet",
                                columns=["structural_group", "canonical_structure"]).dropna().drop_duplicates()
    compounds["split"] = compounds.structural_group.map(partitions)
    if compounds.split.isna().any() or compounds.groupby("canonical_structure").split.nunique().gt(1).any():
        raise ValueError("Canonical structure appears in multiple partitions or outside the split.")
    structures = set(compounds[["structural_group", "canonical_structure"]].itertuples(index=False, name=None))
    genes = config["gene_ids"]
    reference_genes = set(pd.read_parquet(root / "04_Engineered_Features/gene_reference_profiles.parquet",
                                         columns=["reported_gene"]).reported_gene)
    if len(genes) != positives.shape[1] or len(set(genes)) != len(genes) or not set(genes) <= reference_genes:
        raise ValueError("Gene order does not match eligible reference IDs.")
    training = config["train_rows"]
    if len(training) != len(fingerprints) or len({row["structural_group"] for row in training}) != len(training):
        raise ValueError("Training row manifest must align one-to-one with checkpoint rows.")
    evidence = pd.read_csv(root / "_approved_inputs/reviewed_positive_pairs.csv", dtype=str)
    if evidence[["structural_group", "reported_gene", "evidence"]].isna().any().any() or evidence.evidence.str.strip().eq("").any():
        raise ValueError("Every reviewed positive must cite supporting evidence.")
    if config.get("reviewed_positives_sha256") != file_hash(root / "_approved_inputs/reviewed_positive_pairs.csv"):
        raise ValueError("Reviewed positive annotations differ from the frozen source.")
    pairs = set(zip(evidence.structural_group, evidence.reported_gene, strict=True))
    for i, row in enumerate(training):
        group, smiles = row["structural_group"], row["canonical_structure"]
        if partitions.get(group) != "train" or (group, smiles) not in structures:
            raise ValueError("Checkpoint row does not match a frozen training compound.")
        if not np.array_equal(morgan(smiles, config["chirality"]), fingerprints[i]):
            raise ValueError("Checkpoint fingerprints do not match the ordered identities.")
        if not np.array_equal(positives[i], [(group, gene) in pairs for gene in genes]):
            raise ValueError("Checkpoint gene columns do not match reviewed positive evidence.")
    return config, hashes, fingerprints.astype(bool), positives, partitions, structures, evidence


def audit_saved_neighbors(results, config, fingerprints, positives):
    member = results.parents[1]
    if results.parent.name == "CellScope_AI_Member04":
        member = results.parent.parent / "CellScope_AI_Member05"
    path = member / "05_Results/member05_analysis/knn_nearest_neighbors.csv"
    if not path.is_file():
        return {"status": "unavailable", "reason": "The saved nearest-neighbor CSV is missing."}
    saved = pd.read_csv(path)
    smiles = "C#CCN(C)Cc1ccccc1"
    _, indices, similarities, _ = score_neighbors(
        morgan(smiles, config["chirality"]), fingerprints, positives,
        k=10, weighting=config["weighting"], tie_break=config["tie_break"])
    matched = (len(saved) == 10 and np.array_equal(saved.checkpoint_row.to_numpy(), indices)
               and np.allclose(saved.tanimoto_similarity, similarities, atol=5.01e-7, rtol=0))
    return {"status": "matched" if matched else "mismatch", "file_sha256": file_hash(path)}


def evaluate_member05(root, results, output, historical):
    tick = time.perf_counter()
    config, hashes, fingerprints, positives, partitions, structures, evidence = verify_replay(root, results)
    genes = config["gene_ids"]
    audit_neighbors = audit_saved_neighbors(results, config, fingerprints, positives)
    scaffold_rows = pd.read_csv(root / "06_Data_Splits/scaffold_groups.csv", dtype=str).dropna()
    if scaffold_rows.drop_duplicates().structural_group.duplicated().any():
        raise ValueError("Multiple scaffold IDs for one structural group.")
    scaffolds = scaffold_rows.set_index("structural_group").scaffold.to_dict()
    training_scaffolds = {scaffolds.get(row["structural_group"]) for row in config["train_rows"]} - {None}
    labels = evidence.groupby("structural_group").reported_gene.agg(set).to_dict()
    rows, rankings, explanations = [], [], []
    cohort = config["evaluation_rows"]
    if len({row["structural_group"] for row in cohort}) != len(cohort):
        raise ValueError("Duplicate evaluation groups.")
    for row in cohort:
        group, smiles, split = row["structural_group"], row["canonical_structure"], row["split"]
        if split not in {"validation", "test"} or partitions.get(group) != split or (group, smiles) not in structures:
            raise ValueError("Evaluation row differs from the frozen held-out split.")
        included = labels.get(group, set()) & set(genes)
        if not included:
            rows.append({"group": group, "split": split, "exclusion": "no_reviewed_candidate_positive"})
            continue
        scores, neighbors, similarity, contributions = score_neighbors(
            morgan(smiles, config["chirality"]), fingerprints, positives,
            k=config["k"], weighting=config["weighting"], tie_break=config["tie_break"])
        metrics = retrieval_metrics(scores, genes, included)
        scaffold = scaffolds.get(group)
        rows.append({"group": group, "split": split, "max_tanimoto": float(similarity[0]),
                     "scaffold": "unknown" if not scaffold else "seen" if scaffold in training_scaffolds else "novel",
                     "positive_count": len(included), **metrics})
        rankings.extend({"group": group, "split": split, "gene": gene, "score": float(score)}
                        for gene, score in zip(genes, scores, strict=True))
        if split == "validation" and not explanations:
            from rdkit import Chem
            from rdkit.Chem import rdFingerprintGenerator

            molecule = Chem.MolFromSmiles(smiles)
            additional = rdFingerprintGenerator.AdditionalOutput()
            additional.AllocateBitInfoMap()
            generator = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048, includeChirality=config["chirality"])
            generator.GetFingerprint(molecule, additionalOutput=additional)
            bits = additional.GetBitInfoMap()
            for index in np.lexsort((genes, -scores))[:10]:
                for order, neighbor in enumerate(neighbors):
                    if contributions[order, index] != 0:
                        train = config["train_rows"][int(neighbor)]
                        neighbor_bits = np.flatnonzero(fingerprints[neighbor])
                        explanations.append({"query": group, "query_smiles": smiles, "gene": genes[index], "neighbor": train,
                                             "tanimoto": float(similarity[order]), "contribution": float(contributions[order, index]),
                                             "query_shared_bit_environments": {str(bit): bits[bit] for bit in neighbor_bits if bit in bits},
                                             "evidence": evidence.loc[(evidence.structural_group == train["structural_group"])
                                                                       & (evidence.reported_gene == genes[index]), "evidence"].tolist()})
    results_frame = pd.DataFrame(rows)
    paired = paired_predictions(results, config, rankings, labels, genes, hashes)
    if paired:
        (output / "paired_disagreement.json").write_text(json.dumps(paired, indent=2, allow_nan=False))

    if "macro_ap" not in results_frame:
        raise ValueError("No checkpoint evaluation cases have reviewed candidate positives.")
    eligible = results_frame.dropna(subset=["macro_ap"]).copy()
    eligible["similarity_band"] = pd.cut(eligible.max_tanimoto, [-1, .2, .4, .6, 1], include_lowest=True).astype(str)
    eligible["annotation_density"] = pd.cut(eligible.positive_count, [0, 1, 3, np.inf]).astype(str)
    metric_names = ["macro_ap", "recall_at_5", "recall_at_10", "mrr"]
    summary, parity = {}, {}
    for split in ("validation", "test"):
        sample = eligible[eligible.split.eq(split)]
        if sample.empty:
            continue
        summary[split] = {key: {"mean": float(sample[key].mean()),
                                "compound_bootstrap_95": bootstrap_mean(sample[key])} for key in metric_names}
        saved = next(row for row in historical["tables"][split] if row["model"] == "chem_knn")
        parity[split] = len(sample) == saved["n_compounds"] and all(
            abs(summary[split][key]["mean"] - saved[key]) <= 5.01e-7 for key in metric_names)
    analysis = {
        "status": "retrospective_replay_completed", "historical_aggregate_agreement": parity,
        "summary": summary, "hashes": hashes, "n_eligible": len(eligible), "n_excluded": len(rows) - len(eligible),
        "note": "Unmeasured alternatives remain unlabeled. Bootstraps resample compound-level annotation recovery.",
        "paired": paired or "Requires comparable aligned full-universe predictions with matching split and label hashes.",
        "saved_neighbor_audit": audit_neighbors,
        "configuration": {key: config[key] for key in ("k", "weighting", "tie_break", "chirality")},
        "seconds": time.perf_counter() - tick,
    }
    if parity == {"validation": True, "test": True} and audit_neighbors["status"] == "matched":
        checkpoint_hash = hashes["checkpoint_sha256"]
        catalog_compounds = [{"id": row["structural_group"], "label": row["structural_group"], "smiles": row["canonical_structure"]}
                             for row in cohort if row["split"] == "validation"]
        bank = {
            **{key: config[key] for key in ("k", "weighting", "tie_break", "chirality", "gene_ids", "train_rows",
                                             "reviewed_positives_sha256", "scorer_source_sha256")},
            "checkpoint_sha256": checkpoint_hash, "splits_sha256": hashes["splits_sha256"],
            "parity_validation": True, "parity_test": True,
            "fingerprints": [np.packbits(row).tobytes().hex() for row in fingerprints],
            "positives": positives.astype(int).tolist(),
        }
        artifact = {
            "id": "member05-chemical-knn", "revision": file_hash(results / "checkpoints/chem_knn_seed0.replay.json")[:16],
            "source": "Locked retrospective replay. Both supplied validation and test aggregates reproduced to display precision.",
            "validation_status": "reviewed",
            "source_files": {"checkpoint": checkpoint_hash, "splits": hashes["splits_sha256"],
                             "scorer_source": config["scorer_source_sha256"], "reviewed_positives": config["reviewed_positives_sha256"]},
            "compounds": catalog_compounds, "knn_bank": bank,
        }
        (output / "knn_deployment_artifact.json").write_text(json.dumps(artifact, allow_nan=False))
    results_frame.to_csv(output / "per_compound.csv", index=False)
    pd.DataFrame(rankings).to_parquet(output / "knn_predictions.parquet", index=False)
    eligible.groupby(["split", "scaffold", "similarity_band", "annotation_density"])[metric_names].agg(
        ["size", "mean"]).to_csv(output / "subgroups.csv")
    if explanations:
        from rdkit import Chem
        from rdkit.Chem import Draw

        example = explanations[0]
        environments = example["query_shared_bit_environments"]
        if environments:
            figure = Draw.DrawMorganBit(Chem.MolFromSmiles(example["query_smiles"]), int(next(iter(environments))),
                                        {int(key): value for key, value in environments.items()}, useSVG=False)
            destination = output / "knn_shared_environment.png"
            if isinstance(figure, bytes):
                destination.write_bytes(figure)
            else:
                figure.save(destination)
    eligible.sort_values(["split", "macro_ap", "group"]).groupby("split").head(5).to_csv(output / "failure_cases.csv", index=False)
    eligible.sort_values(["split", "macro_ap", "group"], ascending=[True, False, True]).groupby("split").head(5).to_csv(output / "success_cases.csv", index=False)
    (output / "knn_explanations.json").write_text(json.dumps(explanations, allow_nan=False, indent=2))
    return analysis, eligible


def paired_predictions(results, config, ranking_rows, labels, genes, hashes):
    """Only compare complete, finite scores on the same compound and gene universe."""
    baseline = pd.DataFrame(ranking_rows)
    reports = []
    if baseline.empty:
        return reports
    key = ["split", "group", "gene"]
    baseline = baseline.set_index(key).sort_index()
    directory = results / "predictions"
    for path in sorted(directory.glob("*.paired.json")):
        meta = json.loads(path.read_text())
        if (meta.get("splits_sha256") != hashes["splits_sha256"]
                or meta.get("reviewed_positives_sha256") != config["reviewed_positives_sha256"]
                or meta.get("gene_tie_break") != config["gene_tie_break"]):
            continue
        predictions_file = path.with_suffix(".parquet")
        if not predictions_file.is_file() or meta.get("prediction_sha256") != file_hash(predictions_file):
            continue
        comparator = pd.read_parquet(predictions_file, columns=key + ["score"]).set_index(key).sort_index()
        if not comparator.index.is_unique or not comparator.index.equals(baseline.index) or not np.isfinite(comparator.score).all():
            continue
        joined = baseline.rename(columns={"score":"knn"}).join(comparator)
        for partition, partition_rows in joined.groupby(level="split"):
            diffs, overlaps = [], []
            for group, rows in partition_rows.groupby(level="group"):
                ids = rows.index.get_level_values("gene").to_numpy()
                positive = labels[group] & set(genes)
                left, right = rows.knn.to_numpy(), rows.score.to_numpy()
                diffs.append(retrieval_metrics(left, ids, positive)["macro_ap"] - retrieval_metrics(right, ids, positive)["macro_ap"])
                first = set(ids[np.lexsort((ids,-left))[:10]])
                second = set(ids[np.lexsort((ids,-right))[:10]])
                overlaps.append(len(first & second) / len(first | second))
            reports.append({"model": meta.get("model", path.stem), "split": partition,
                            "n_compounds": len(diffs), "knn_minus_comparator_ap": float(np.mean(diffs)),
                            "paired_bootstrap_95": bootstrap_mean(diffs), "top10_jaccard_mean": float(np.mean(overlaps))})
    return reports


def run_member05(drive, historical):
    root = drive / "CellScope_AI_Modeling_Handoff/V03"
    results = discover(drive)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    output = drive / "CellScope_AI_Member05_Completion" / stamp
    output.mkdir(parents=True)
    (output / "historical_aggregate_results.json").write_text(json.dumps(historical, indent=2))
    try:
        if results is None:
            raise FileNotFoundError("Expected chem_knn_seed0.npz in the returned Member04 or Member05 package.")
        result, eligible = evaluate_member05(root, results, output, historical)
    except (FileNotFoundError, ValueError, TypeError, KeyError) as error:
        result, eligible = {"status": "blocked", "reason": str(error)}, None
    if results is not None:
        try:
            result["neural_attribution"] = replay_integrated_gradients(root, results, output)
        except (FileNotFoundError, ValueError, TypeError, KeyError, ImportError, RuntimeError) as error:
            result["neural_attribution"] = {"status": "blocked", "reason": str(error)}
    write_member05_figures(output, historical, eligible)
    (output / "replay_status.json").write_text(json.dumps(result, indent=2, allow_nan=False))
    track_member05(output, historical, result)
    return output, result


def write_member05_figures(output, historical, eligible=None):
    import matplotlib.pyplot as plt

    for partition in ("validation", "test"):
        rows = sorted(historical["tables"][partition], key=lambda row: row["macro_ap"])
        values = np.array([row["macro_ap"] for row in rows])
        fig, ax = plt.subplots(figsize=(8, 4.8), layout="constrained")
        ax.barh([row["model"] for row in rows], values, color="#183D32")
        low = values - [row["macro_ap_ci_low"] for row in rows]
        high = [row["macro_ap_ci_high"] for row in rows] - values
        ax.errorbar(values, range(len(rows)), xerr=[np.maximum(0, low), np.maximum(0, high)], fmt="none", color="#B96D40")
        ax.set(xlabel="Macro AP (saved intervals)", title=f"Historical annotation recovery · {partition}")
        fig.savefig(output / f"historical_{partition}_ap.png", dpi=250)
        plt.close(fig)
    if eligible is not None:
        fig, ax = plt.subplots(figsize=(7.2, 4.8), layout="constrained")
        for name, rows in eligible.groupby("split"):
            ax.scatter(rows.max_tanimoto, rows.macro_ap, alpha=.7, label=name)
        ax.legend()
        ax.set(xlabel="Largest training-neighbor Tanimoto", ylabel="Per-compound AP",
               title="Retrospective replay · applicability and recovery")
        fig.savefig(output / "replay_applicability.png", dpi=250)
        plt.close(fig)


def track_member05(output, historical, result):
    import mlflow

    mlflow.set_tracking_uri((output / "mlflow").as_uri())
    mlflow.set_experiment("CellScope Member 05 retrospective evaluation")
    with mlflow.start_run(run_name="retrospective-member05") as run:
        mlflow.set_tags({"run_kind": "retrospective", "replay_status": result["status"],
                         "historical_notebook_sha256": historical["sha256"], **result.get("hashes", {})})
        mlflow.log_params({"bootstrap_seed": 42, "bootstrap_repetitions": 2000})
        for partition, metrics in result.get("summary", {}).items():
            mlflow.log_metrics({f"replay_{partition}_{key}": row["mean"] for key, row in metrics.items()})
        for partition in ("validation", "test"):
            row = next(item for item in historical["tables"][partition] if item["model"] == "chem_knn")
            mlflow.log_metric(f"historical_{partition}_macro_ap", row["macro_ap"])
        if result.get("configuration"):
            mlflow.log_params(result["configuration"])
        if "seconds" in result:
            mlflow.log_metric("replay_seconds", result["seconds"])
        for file in output.iterdir():
            if file.is_file() and file.name != "knn_deployment_artifact.json":
                mlflow.log_artifact(str(file))
        (output / "retrospective_run_id.txt").write_text(run.info.run_id + "\n")


def replay_integrated_gradients(root, results, output):
    """Replay one frozen scalar neural output with an independently recorded reference score."""
    spec_path = results / "checkpoints/neural_attribution.replay.json"
    if not spec_path.is_file():
        return {"status":"blocked", "reason":"No frozen compatible neural attribution contract found."}

    spec = json.loads(spec_path.read_text())
    checkpoint_name = spec["checkpoint"]
    if Path(checkpoint_name).name != checkpoint_name or not checkpoint_name.endswith(".npz"):
        raise ValueError("Use a numeric NPZ checkpoint stored in checkpoints.")
    checkpoint = spec_path.parent / checkpoint_name
    if (checkpoint.stat().st_size > 40_000_000 or file_hash(checkpoint) != spec["checkpoint_sha256"]
            or file_hash(root / "06_Data_Splits/data_splits.csv") != spec["splits_sha256"]):
        raise ValueError("Neural checkpoint size or artifact lineage failed validation.")
    assignment = pd.read_csv(root / "06_Data_Splits/data_splits.csv", dtype=str)
    if set(assignment.loc[assignment.structural_group.eq(spec["query_group"]), "split"]) != {"validation"}:
        raise ValueError("The attribution example must use an identified validation compound.")
    names = spec["feature_names"]
    query = np.asarray(spec["query"], dtype=np.float32)
    baseline = np.asarray(spec["training_baseline"], dtype=np.float32)
    if not spec["baseline_description"] or query.shape != (len(names),) or baseline.shape != query.shape or len(set(names)) != len(names):
        raise ValueError("Explicit feature order and training baseline are required.")
    if not np.isfinite(query).all() or not np.isfinite(baseline).all():
        raise ValueError("Nonfinite input or baseline.")
    layers = []
    width = len(names)
    with np.load(checkpoint, allow_pickle=False) as weights:
        if not 1 <= len(spec["layers"]) <= 12:
            raise ValueError("Unsupported network depth.")
        for index, activation in enumerate(spec["layers"]):
            weight, bias = weights[f"weight_{index}"], weights[f"bias_{index}"]
            if (weight.ndim != 2 or weight.shape[1] != width or bias.shape != (weight.shape[0],)
                    or not np.isfinite(weight).all() or not np.isfinite(bias).all()):
                raise ValueError("Incompatible frozen linear layer.")
            if activation not in {"relu", "identity"}:
                raise ValueError("Only linear and ReLU replay is supported.")
            layers.append((weight.astype(float), bias.astype(float), activation))
            width = weight.shape[0]
    names_out = spec["output_gene_ids"]
    if len(names_out) != width or len(set(names_out)) != width:
        raise ValueError("Frozen output gene ordering disagrees with the checkpoint.")
    index = names_out.index(spec["target_gene"])
    def forward(samples):
        masks = []
        for weight, bias, activation in layers:
            samples = samples @ weight.T + bias
            active = samples > 0 if activation == "relu" else np.ones_like(samples, dtype=bool)
            masks.append(active)
            samples = np.where(active, samples, 0)
        return samples, masks

    path = baseline + np.linspace(0, 1, 129)[:, None] * (query - baseline)
    values, masks = forward(path)
    x_value = float(values[-1, index])
    if not np.isclose(x_value, spec["saved_validation_logit"], atol=1e-5, rtol=1e-5):
        raise ValueError("Reconstructed neural output does not match the saved validation logit.")
    gradients = np.zeros_like(values)
    gradients[:, index] = 1
    for (weight, _, _), mask in zip(reversed(layers), reversed(masks), strict=True):
        gradients = (gradients * mask) @ weight
    terms = (query - baseline) * ((gradients[:-1] + gradients[1:]) / 2).mean(axis=0)
    delta = x_value - float(values[0, index])
    if not np.isfinite(terms).all() or not np.isclose(terms.sum(), delta, atol=.002, rtol=.02):
        raise ValueError("Integrated Gradients did not meet the completeness tolerance.")
    data = {"status":"replayed", "query":spec["query_group"], "target_gene":spec["target_gene"],
            "logit_delta":delta, "baseline":spec["baseline_description"], "checkpoint_sha256":spec["checkpoint_sha256"],
            "completeness_residual":float(delta - terms.sum()), "features":dict(zip(names, map(float, terms), strict=True))}
    (output / "neural_integrated_gradients.json").write_text(json.dumps(data, allow_nan=False))
    return {"status":"replayed", "completeness_residual":data["completeness_residual"]}
