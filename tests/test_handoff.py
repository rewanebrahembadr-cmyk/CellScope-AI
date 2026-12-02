import importlib
import json

import pytest

pd = pytest.importorskip("pandas")
pa = pytest.importorskip("pyarrow")
pq = pytest.importorskip("pyarrow.parquet")
handoff = importlib.import_module("cellscope.handoff")


def test_versioned_handoff_preserves_keyed_original_space(tmp_path, monkeypatch):
    pytest.importorskip("rdkit")
    monkeypatch.setattr(handoff, "EXPECTED_MORPHOLOGY_DIM", 2)
    monkeypatch.setattr(handoff, "OBSERVED_SPLIT", {
        "train": [1, 1], "validation": [1, 1], "test": [1, 1],
    })
    frame = pd.DataFrame({
        "well_id": ["a", "b", "c", "g"], "treatment": ["a", "b", "c", "guide"],
        "experiment_name": ["e"] * 4, "experiment_plate": ["p"] * 4,
        "cohort": ["compound"] * 3 + ["crispr"], "gene": [None, None, None, "GENE"],
    })
    compounds = frame.iloc[:3].assign(
        structural_group=["C", "CC", "CCC"], canonical_structure=["C", "CC", "CCC"],
        split=["train", "validation", "test"], concentration=["1", "10", None],
        dose_status=["unverified"] * 3, log10_dose_um=[None] * 3, scaffold=["<acyclic>"] * 3,
    )
    parquet = tmp_path / "raw.parquet"
    pq.write_table(pa.table({
        "well_id": ["g", "c", "b", "a"], "feature_0": [1., 2., 3., 4.], "feature_1": [1., 2., 3., 4.],
    }), parquet)
    reports = tmp_path / "reports"
    previous = reports / "Part_02_Advanced_EDA_V01"
    previous.mkdir(parents=True)
    params = {"fit_partition": "train", "feature_mean": [4., 4.]}
    root = tmp_path / "handoff"
    first, missing = handoff.export_handoff(root, parquet, frame, compounds, "gene", True, params,
                                          reports, {"README.md": "Internal"}, ["pandas==2.2.3"],
                                          "2026-11-29T12:00:00Z", {}, 2)
    manifest = json.loads((first / "handoff_manifest.json").read_text())
    assert first.name == "V01"
    assert manifest["original_eda_report_directories"]["Part_02_Advanced_EDA"] == [str(previous)]
    assert "05_Reference_Data/mapped_interactions.parquet" in missing
    assert "04_Engineered_Features/gene_reference_profiles.parquet" not in missing
    raw = pq.read_table(first / "04_Engineered_Features/morphology_features.parquet").to_pydict()
    profiles = pq.read_table(first / "04_Engineered_Features/gene_reference_profiles.parquet").to_pydict()
    assert len(set(raw["well_id"])) == 4 and profiles["embedding"] == [[1., 1.]]
    assert pq.read_table(first / "04_Engineered_Features/molecular_features.parquet").schema.field(
        "morgan_2048"
    ).type.list_size == 2048
    assert handoff.next_handoff_version(root).name == "V02"
    assert (first / "handoff_manifest.json").is_file()


def test_reference_coverage_uses_exact_approved_crosswalks(tmp_path, monkeypatch):
    import hashlib
    import io
    import urllib.request

    source = tmp_path / "approved"
    source.mkdir()
    (source / "reference_approval.json").write_text(
        '{"internal_reuse_approved":true,"evidence":"fixture"}'
    )
    (source / "compound_crosswalk.csv").write_text(
        "treatment,structural_group,evidence\nA,C,fixture\nB,CC,fixture\nB,CCC,ambiguous\n"
    )
    (source / "gene_crosswalk.csv").write_text(
        "gene_symbol,reported_gene,evidence\nX,GENE,fixture\n"
    )
    blob = b"treatment,gene_symbol,nM_value\nA,X,40\nA,Y,20\nB,X,10\n"
    monkeypatch.setattr(handoff, "REFERENCE_DIGEST", hashlib.sha256(blob).hexdigest())
    monkeypatch.setattr(urllib.request, "urlopen", lambda *_args, **_kwargs: io.BytesIO(blob))
    destination = tmp_path / "reference"
    destination.mkdir()
    splits = pd.DataFrame({"structural_group": ["C", "CC"], "split": ["train", "test"]})
    coverage = handoff.handoff_references(destination, source, splits, {"GENE"})
    assert coverage["mapped_pairs_by_split"] == {"train": 1, "validation": 0, "test": 0}
    assert coverage["ambiguous_compound_identifiers"] == 1
    assert pq.read_table(destination / "mapped_interactions.parquet").num_rows == 1
