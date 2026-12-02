"""Synthetic Phase 05 validation and train-only scaling."""

import importlib

import pytest

np = pytest.importorskip("numpy")
pd = pytest.importorskip("pandas")
pa = pytest.importorskip("pyarrow")
pq = pytest.importorskip("pyarrow.parquet")
prep = importlib.import_module("cellscope.preprocessing")


def fixture():
    rows = []
    for i in range(8):
        for j in range(2):
            rows.append((f"{i}-{j}", "c", f"id{i}", "same",
                         "shared" if i < 2 else f"r{i}", f"e{i}", "10" if j else "0"))
    rows.extend([("crispr", "g", None, "same", None, "e3", None),
                 ("control", "x", None, "same", None, "e3", None)])
    return pd.DataFrame(rows, columns=["well_id", "category", "id", "plate", "rep",
                                      "experiment_name", "concentration"])


def test_guarded_preprocessing_and_train_scaling(tmp_path):
    metadata = fixture()
    frame = prep.phase05_metadata(metadata, "category", {"c": "compound", "g": "crispr",
                                  "x": "control"}, "id", "plate", "rep")
    assert frame["experiment_plate"].nunique() == 8
    assert frame.loc[frame.well_id.eq("crispr"), "dose_status"].item() == "not_applicable"
    assert frame.loc[frame.well_id.eq("0-1"), "log10_dose_um"].item() == 1
    assert frame.loc[frame.well_id.eq("0-0"), "dose_status"].item() == "zero"
    compounds = prep.phase05_split(frame, "id", "rep")
    assert compounds.groupby("rep")["split"].nunique().max() == 1
    assert set(compounds["split"]) == {"train", "validation", "test"}
    raw = tmp_path / "raw.parquet"
    output = tmp_path / "result.parquet"
    train_ids = set(compounds.loc[compounds.split.eq("train"), "well_id"])
    values = np.array([float(i if key in train_ids else i + 1000)
                       for i, key in enumerate(metadata.well_id)])
    pq.write_table(pa.table({"well_id": metadata.well_id, "feature_0": values}), raw)
    report = prep.prepare_phase05(raw, frame, compounds, output, batch_rows=3)
    data = pq.read_table(output).to_pandas()
    train = np.vstack(data.loc[data.split.eq("train"), "embedding"])
    assert train.mean() == pytest.approx(0, abs=1e-6)
    assert train.std() == pytest.approx(1, abs=1e-6)
    assert np.vstack(data.loc[data.split.eq("test"), "embedding"]).min() > 10
    assert report["training_wells_fitted"] == len(train)
    assert report["retained_compound_wells"] == 16
    assert "split" not in metadata
    with pytest.raises(ValueError, match="training-exclusive"):
        prep.prepare_phase05(raw, frame, compounds, None, "plate_control")


def test_scaffold_guard_preserves_components():
    frame = prep.phase05_metadata(fixture(), "category", {"c": "compound", "g": "crispr",
                                  "x": "control"}, "id", "plate", "rep")
    with pytest.raises(ValueError, match="requires a valid authorized scaffold"):
        prep.phase05_split(frame, "id", "rep", "scaffold")
    frame["scaffold"] = frame["id"].map({f"id{i}": f"s{i // 2}" for i in range(8)})
    compounds = prep.phase05_split(frame, "id", "rep", "scaffold")
    assert compounds.groupby("scaffold")["split"].nunique().max() == 1


def test_structure_identity_conflicts_are_rejected():
    pytest.importorskip("rdkit")
    data = fixture().astype("string")
    data["smiles"] = "CCO"
    with pytest.raises(ValueError, match="Resolve aliases first"):
        prep.phase05_metadata(data, "category", {"c": "compound", "g": "crispr",
                              "x": "control"}, "id", "plate", "rep", "smiles")


def test_control_fit_only_uses_approved_training_plate(tmp_path):
    rows = [
        ("a1", "c", "a", "p", "ra", "train_exp", "1"),
        ("a2", "c", "a", "p", "ra", "train_exp", "2"),
        ("b1", "c", "b", "p", "rb", "held_exp", "1"),
        ("ctrl1", "x", None, "p", None, "train_exp", None),
        ("ctrl2", "x", None, "p", None, "train_exp", None),
        ("excluded", "y", None, "p", None, "train_exp", None),
        ("held", "x", None, "p", None, "held_exp", None),
    ]
    metadata = pd.DataFrame(rows, columns=fixture().columns).astype("string")
    frame = prep.phase05_metadata(metadata, "category", {"c": "compound",
                                  "x": "control", "y": "control"}, "id", "plate", "rep",
                                  reference_control_types=("x",))
    compounds = frame.loc[frame.cohort.eq("compound")].copy()
    compounds["split"] = ["train", "train", "test"]
    path = tmp_path / "raw.parquet"
    pq.write_table(pa.table({"well_id": frame.well_id, "feature_0": [1, 2, 10, 1, 2, 9999, 9999]}), path)
    report = prep.prepare_phase05(path, frame, compounds, None, "plate_control", batch_rows=2)
    assert report["training_control_wells_fitted"] == 2
    assert report["control_centered_training_plates"] == 1
    assert report["after_by_split"]["test"]["global_control_fallback_wells"] == 1
