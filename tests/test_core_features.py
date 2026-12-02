"""Regression checks for permissive core gates and conservative mapping."""

import importlib

import pytest

np = pytest.importorskip("numpy")
pd = pytest.importorskip("pandas")
pa = pytest.importorskip("pyarrow")
pq = pytest.importorskip("pyarrow.parquet")
core = importlib.import_module("cellscope.core_features")
prep = importlib.import_module("cellscope.preprocessing")


def test_runtime_mapping_preserves_conflicts_and_grouped_aliases():
    pytest.importorskip("rdkit")
    rows = [
        ("1", "COMPOUND", "A", "CCO", None, "Query Compounds + Intron control"),
        ("2", "COMPOUND", "alias", "OCC", None, "Query Compounds + Intron control"),
        ("3", "COMPOUND", "B", "CCN", None, "Query Compounds + Intron control"),
        ("4", "COMPOUND", "D", "CCC", None, "Query Compounds + Intron control"),
        ("5", "CRISPR", "g_guide1", None, "G", "Query guides"),
        ("6", "CRISPR", "EMPTY_control", None, None, "Query Compounds + Intron control"),
        ("7", "COMPOUND", "u", "CCCl", None, None),
        ("8", "COMPOUND", "unexpected", "CCCl", None, "Query guides"),
    ]
    data = pd.DataFrame(rows, columns=["well_id", "perturbation_type", "treatment",
                                      "SMILES", "gene", "well_type_label"]).astype("string")
    data["concentration"] = "1"
    data["experiment_name"] = "e"
    data["plate"] = "p"
    frame, audit = core.runtime_cohorts(data, "gene", "SMILES", "plate")
    assert frame["cohort"].tolist() == [
        "compound", "compound", "compound", "compound", "crispr", "control", "unresolved", "unresolved",
    ]
    assert audit["query_label_modality_disagreements"] == 2
    assert audit["crispr_gene_mapping"]["distinct_reported_genes"] == 1
    frame, report = core.structural_candidates(frame, "SMILES")
    assert report["retained_query_structural_groups"] == 3
    split = prep.phase05_split(frame, "structural_group", None)
    assert split.loc[split["well_id"].isin(["1", "2"]), "split"].nunique() == 1
    assert (split["dose_status"] == "unverified").all()
    core.verified_query_dose(frame)
    assert frame.loc[frame.well_id.eq("1"), "log10_dose_um"].item() == 0
    assert frame.loc[frame.well_id.eq("5"), "dose_status"].item() == "not_applicable"
    chemistry = core.molecule_features(split["canonical_structure"])
    assert all(len(desc) == 5 and len(fp) == 2048 for desc, fp in chemistry.values())
    # Reusing the same literal treatment for incompatible structures withholds both groups.
    frame.loc[frame.well_id.eq("3"), "treatment"] = "A"
    updated, report = core.structural_candidates(frame, "SMILES")
    assert report["ambiguous_treatment_aliases"] == 1
    assert updated.loc[updated.well_id.isin(["1", "2", "3"]), "cohort"].eq("compound_unresolved").all()


def test_reference_profiles_and_well_export_keep_original_space(tmp_path):
    path = tmp_path / "embedding.parquet"
    pq.write_table(pa.table({"well_id": ["a", "b", "c"], "feature_0": [1.0, 3.0, 900.0]}), path)
    frame = pd.DataFrame({"well_id": ["a", "b", "c"], "gene": ["G", None, "G"],
                          "treatment": ["g1", "g2", "compound"],
                          "cohort": ["crispr", "crispr", "compound"]})
    profiles = core.reference_profiles(path, frame, "gene", 1)
    assert profiles["G"][0].tolist() == [1.0] and profiles["G"][1] == 1
    target = tmp_path / "refs.parquet"
    assert core.export_reference_wells(path, frame, target, "gene", 2) == 2
    table = pq.read_table(target).to_pydict()
    assert table["reported_gene"] == ["G", None]
    assert table["embedding"] == [[1.0], [3.0]]


def test_fold_projection_is_unaffected_by_holdout_features():
    pytest.importorskip("sklearn")
    training = [[0, 1, 7], [1, 5, 7], [2, 3, 7]]
    first = np.array(training + [[100, 99, 7]])
    second = np.array(training + [[-100, -900, 900]])
    a = core.fit_fold_projection(first, [True, True, True, False], select_features=2)
    b = core.fit_fold_projection(second, [True, True, True, False], select_features=2)
    assert a[0].tolist() == b[0].tolist() == [1, 0]
    np.testing.assert_allclose(a[1].mean_, b[1].mean_)
    np.testing.assert_allclose(a[2].components_, b[2].components_)
