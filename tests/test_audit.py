from pathlib import Path

import pytest

from cellscope.audit import summarize_metadata

FIXTURE = Path(__file__).parent / "fixtures" / "synthetic_metadata.csv"


def test_summarizes_synthetic_metadata():
    assert summarize_metadata(FIXTURE) == {
        "wells": 3,
        "wells_by_perturbation_type": {"COMPOUND": 2, "CRISPR": 1},
        "wells_by_experiment": {"fixture-run-a": 1, "fixture-run-b": 2},
        "compound_wells_by_reported_concentration": {"1": 2},
        "missing_concentration_by_perturbation_type": {"CRISPR": 1},
    }


@pytest.mark.parametrize(
    ("suffix", "error"),
    [
        ("synthetic-a,c,COMPOUND,a,1", "duplicate well_id"),
        ("synthetic-d,c,COMPOUND,a,NaN", "invalid concentration"),
        ("synthetic-d,c,COMPOUND,a", "mismatched column count"),
        ("synthetic-d,,COMPOUND,a,1", "empty treatment"),
    ],
)
def test_rejects_invalid_rows(tmp_path, suffix, error):
    path = tmp_path / "invalid.csv"
    path.write_text(FIXTURE.read_text() + suffix + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match=error):
        summarize_metadata(path)


def test_rejects_missing_columns(tmp_path):
    path = tmp_path / "incomplete.csv"
    path.write_text("well_id,treatment\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Missing columns"):
        summarize_metadata(path)
