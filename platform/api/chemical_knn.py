"""Checkpoint replay for explicitly documented bit-vector Tanimoto scorers."""

from math import isfinite

import numpy as np


def morgan(smiles, chirality=False):
    from rdkit import Chem
    from rdkit.Chem import rdFingerprintGenerator

    molecule = Chem.MolFromSmiles(smiles)
    if molecule is None:
        raise ValueError("Invalid canonical structure.")
    generator = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048, includeChirality=chirality)
    return generator.GetFingerprintAsNumPy(molecule).astype(bool)


def validate_arrays(fingerprints, positives):
    if (fingerprints.ndim != 2 or fingerprints.shape[1] != 2048 or not 1 <= len(fingerprints) <= 3000
            or not np.isin(fingerprints, [0, 1]).all() or not np.any(fingerprints, axis=1).all()):
        raise ValueError("Expected nonempty 2048-bit Morgan fingerprints.")
    if (positives.ndim != 2 or len(positives) != len(fingerprints)
            or not 1 <= positives.shape[1] <= 2000 or not np.isin(positives, [0, 1]).all()):
        raise ValueError("Expected a binary positive-evidence indicator matrix. Zero denotes no recorded positive.")


def score_neighbors(query, fingerprints, positives, *, k, weighting, tie_break):
    if type(k) is not int or not 1 <= k <= len(fingerprints):
        raise ValueError("Invalid original neighbor count.")
    query = query.astype(bool)
    intersection = np.count_nonzero(fingerprints & query, axis=1)
    union = np.count_nonzero(fingerprints | query, axis=1)
    if not query.any() or np.any(union == 0):
        raise ValueError("Cannot score an empty fingerprint.")
    similarities = intersection / union
    indices = np.arange(len(similarities))
    if tie_break == "argsort_reverse":
        neighbors = np.argsort(similarities)[::-1][:k]
    elif tie_break == "row_ascending":
        neighbors = np.lexsort((indices, -similarities))[:k]
    elif tie_break == "include_kth_ties":
        cutoff = np.partition(similarities, len(similarities) - k)[len(similarities) - k]
        neighbors = np.lexsort((indices, -similarities))
        neighbors = neighbors[similarities[neighbors] >= cutoff]
    else:
        raise ValueError("The original tie rule must be supported.")
    weights = similarities[neighbors].copy()
    if weighting == "uniform_mean":
        weights[:] = 1 / len(weights)
    elif weighting == "similarity_mean":
        total = weights.sum()
        if total == 0:
            raise ValueError("Similarity-weighted mean undefined for zero-similarity neighbors.")
        weights /= total
    elif weighting != "similarity_sum":
        raise ValueError("The original weighting rule must be supported.")
    terms = positives[neighbors] * weights[:, None]
    return terms.sum(axis=0), neighbors, similarities[neighbors], terms


def retrieval_metrics(scores, genes, positives):
    if not positives or not set(positives) <= set(genes) or not all(isfinite(x) for x in scores):
        raise ValueError("Eligible annotated targets and finite scores are required.")
    order = np.lexsort((np.asarray(genes), -np.asarray(scores)))
    hit = np.isin(np.asarray(genes)[order], list(positives))
    positions = np.flatnonzero(hit) + 1
    return {
        "macro_ap": float(np.mean(np.arange(1, len(positions) + 1) / positions)),
        "recall_at_5": float(hit[:5].sum() / len(positives)),
        "recall_at_10": float(hit[:10].sum() / len(positives)),
        "mrr": float(1 / positions[0]),
    }


def bootstrap_mean(values, seed=42, repetitions=2000):
    vector = np.asarray(values, dtype=float)
    rng = np.random.default_rng(seed)
    samples = np.array([rng.choice(vector, size=len(vector), replace=True).mean() for _ in range(repetitions)])
    return np.quantile(samples, [0.025, 0.975]).tolist()


def historical_tanimoto(queries, fingerprints, positives, k=10):
    """The original Member 04 scorer, including its denominator epsilon."""
    a = np.asarray(queries, dtype=np.float64)
    b = np.asarray(fingerprints, dtype=np.float64)
    intersection = a @ b.T
    similarities = intersection / (a.sum(1, keepdims=True) + b.sum(1)[None] - intersection + 1e-9)
    cutoff = -np.sort(-similarities, axis=1)[:, k - 1:k]
    weights = np.where(similarities >= cutoff, similarities, 0.0)
    return weights @ np.asarray(positives, dtype=np.float64), weights
