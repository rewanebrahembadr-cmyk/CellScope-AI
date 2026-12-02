"""Regression checks for the historical scorer's neighbor tie behavior."""

import importlib.util
from pathlib import Path

import numpy as np
import pytest

module = Path(__file__).parents[1] / "platform/api/chemical_knn.py"
spec = importlib.util.spec_from_file_location("platform_chemical_knn", module)
scorer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scorer)


def test_kth_ties_and_additive_score():
    query = np.array([1, 0, 0], dtype=bool)
    bank = np.array([[1, 1, 0], [1, 0, 1], [0, 0, 1]], dtype=bool)
    positives = np.array([[1, 0], [1, 1], [0, 1]])
    scores, rows, similarities, terms = scorer.score_neighbors(
        query, bank, positives, k=1, weighting="similarity_mean", tie_break="include_kth_ties"
    )
    assert rows.tolist() == [0, 1]
    assert similarities.tolist() == [0.5, 0.5]
    assert scores.tolist() == [1, 0.5]
    np.testing.assert_array_equal(scores, terms.sum(axis=0))


def test_zero_similarity_is_not_positive_support():
    query = np.array([1, 0], dtype=bool)
    bank = np.array([[0, 1]], dtype=bool)
    args = (query, bank, np.array([[1]]))
    scores, *_ = scorer.score_neighbors(*args, k=1, weighting="similarity_sum", tie_break="include_kth_ties")
    assert scores.tolist() == [0]
    with pytest.raises(ValueError, match="zero-similarity"):
        scorer.score_neighbors(*args, k=1, weighting="similarity_mean", tie_break="include_kth_ties")


def test_original_historical_tanimoto_sum_preserves_boundary_and_epsilon():
    queries = np.array([[1, 0, 0]])
    bank = np.array([[1, 1, 0], [1, 0, 1], [0, 0, 1]])
    labels = np.array([[1, 0], [1, 1], [0, 1]])
    scores, weights = scorer.historical_tanimoto(queries, bank, labels, k=1)
    weight = 1 / (2 + 1e-9)
    np.testing.assert_array_equal(weights, [[weight, weight, 0]])
    np.testing.assert_array_equal(scores, [[2 * weight, weight]])
