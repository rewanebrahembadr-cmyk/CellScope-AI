"""Synthetic coverage for the bounded, exploratory analysis paths."""

import importlib

import pytest

np = pytest.importorskip("numpy")
pd = pytest.importorskip("pandas")
pa = pytest.importorskip("pyarrow")
pq = pytest.importorskip("pyarrow.parquet")
pytest.importorskip("scipy")
eda = importlib.import_module("cellscope.advanced_eda")


def test_seeded_alignment_and_exploratory_projection(tmp_path):
    pytest.importorskip("sklearn")
    path = tmp_path / "synthetic.parquet"
    rng = np.random.default_rng(52)
    values = rng.normal(size=(40, 4))
    keys = [f"{i:04d}" for i in range(40)]
    pq.write_table(pa.table({
        "well_id": keys[::-1],
        **{f"feature_{i}": values[::-1, i] for i in range(4)},
    }), path)
    metadata = pd.DataFrame({"well_id": keys})
    sample, matrix = eda.sample_well_embeddings(path, metadata, batch_rows=3, cap=20)
    assert np.allclose(matrix, values[sample["well_id"].astype(int)])
    same_sample, _ = eda.sample_well_embeddings(path, metadata, batch_rows=2, cap=20)
    assert sample.equals(same_sample)
    finite, inputs, variance, correlation, norms, _ = eda.embedding_profile(matrix)
    assert finite.all() and correlation.shape == (4, 4)
    assert len(variance) == 4 and len(norms) == 20
    assert eda.exploratory_projection(inputs, include_umap=False)["scores"].shape == (20, 4)
    pytest.importorskip("umap")
    projected = eda.exploratory_projection(inputs)["umap"]
    assert projected.shape == (20, 2) and np.isfinite(projected).all()


def test_controls_and_nested_plate_signal():
    metadata = pd.DataFrame({
        "treatment": ["EMPTY_control"] * 8 + ["fake_control", "gene"],
        "perturbation_type": ["CRISPR"] * 10,
        "experiment_name": ["e1"] * 4 + ["e2"] * 6,
        "plate": ["a", "a", "b", "b"] * 2 + ["a", "a"],
        "concentration": [None] * 10,
    }).astype("string")
    scores = np.array([[value, 1.0] for value in [0, 0, 2, 2, 4, 4, 6, 6, 99, 99]])
    _, missing, sizes, composition, treatments = eda.metadata_profile(metadata)
    assert missing.loc["EMPTY control", "concentration"] == 8
    assert sizes["CRISPR suffix control"] == 1 and treatments["CRISPR"]["gene"] == 1
    assert eda.categorical_association(composition)["cramers_v"] > 0
    result = eda.control_batch_effect(metadata, scores, "plate", draws=19)
    assert result["empty_control_wells"] == 8
    assert result["experiment_eta_squared"] == pytest.approx(0.8)
    assert result["plate_eta_squared"] == pytest.approx(1)
    assert 0 < result["plate_permutation_p"] <= 1


def test_dose_and_replicate_effects_at_identity_level():
    records = []
    vectors = []
    for identity in range(3):
        for dose, theta in [(1, 0.0), (10, 0.2), (1000, 0.7)]:
            for _ in range(2):
                records.append({
                    "treatment": f"c{identity}", "perturbation_type": "COMPOUND",
                    "experiment_name": "one", "concentration": str(dose),
                    "group": f"g{identity}-{dose}",
                })
                vector = np.zeros(6)
                vector[identity * 2:identity * 2 + 2] = [np.cos(theta), np.sin(theta)]
                vectors.append(vector)
    metadata = pd.DataFrame(records)
    vectors = np.array(vectors)
    dose = eda.dose_morphology(metadata, vectors, "treatment")
    assert dose["clusters"] == 3 and dose["mean"] == pytest.approx(1)
    assert dose["ci95"] == pytest.approx([1, 1])
    repeats = eda.replicate_consistency(metadata, vectors, "group", "treatment")
    assert repeats["clusters"] == 3 and repeats["mean"] == pytest.approx(1)


def test_structure_summary_has_no_structure_strings():
    pytest.importorskip("rdkit")
    metadata = pd.DataFrame({
        "treatment": ["a", "b", "c", "EMPTY_control"],
        "perturbation_type": ["COMPOUND"] * 4,
        "smiles": ["CCO", "c1ccccc1", "bad", "C"],
    })
    summary, descriptors = eda.structure_profile(metadata, "smiles")
    assert summary["unique_canonical_molecules"] == 2
    assert summary["unique_nonempty_scaffolds"] == 1
    assert summary["invalid_input_strings"] == 1
    assert descriptors.shape == (2, 2)


def test_notebook_advanced_figures_and_report(tmp_path, monkeypatch):
    import json
    from pathlib import Path

    matplotlib = pytest.importorskip("matplotlib")
    pytest.importorskip("sklearn")
    matplotlib.use("Agg")
    notebook = Path(__file__).resolve().parents[1] / "notebooks/CellScope_AI.ipynb"
    cells = ["".join(c["source"]) for c in json.loads(notebook.read_text())["cells"]
             if c["cell_type"] == "code"]
    keys = [str(i) for i in range(60)]
    values = np.random.default_rng(42).normal(size=(60, 8))
    path = tmp_path / "test.parquet"
    pq.write_table(pa.table({
        "well_id": keys, **{f"feature_{i}": values[:, i] for i in range(8)},
    }), path)
    metadata = pd.DataFrame({
        "well_id": keys, "treatment": ["EMPTY_control", "a", "gene"] * 20,
        "perturbation_type": ["CRISPR", "COMPOUND", "CRISPR"] * 20,
        "experiment_name": ["e1"] * 30 + ["e2"] * 30, "concentration": [None, "1", None] * 20,
        "plate": (["p1"] * 15 + ["p2"] * 15) * 2,
    }).astype("string")
    scope = dict(
        metadata=metadata, parquet_path=path, BATCH_ROWS=8, EDA_WELL_CAP=60, EDA_SEED=42,
        RUN_UMAP=False, GUIDE_ID_COL=None, TARGETED_WELL_CAP=50, GENE_ID_COL=None, COMPOUND_ID_COL=None, PLATE_COL="plate",
        DOSE_COMPARABLE=False, TECHNICAL_GROUP_COL=None, BIOLOGICAL_GROUP_COL=None,
        REPLICATE_IDENTITY_COL=None, SMILES_COL=None, reference_summary=None,
        pprint=lambda *args: None, display=lambda *args: None,
        metadata_summary={"missing_by_column": {"well_id": 0}},
    )

    def run(marker):
        source, = [code for code in cells if marker in code]
        exec(compile(source.replace("from IPython.display import display\n", ""),
                     notebook.name, "exec"), scope)

    monkeypatch.chdir(tmp_path)
    run("def extract_embeddings(")
    run("def cohort_labels(")
    _, scope["embedding_summary"] = scope["audit_embeddings"](
        path, metadata.well_id.value_counts(), 8,
    )
    for marker in ("dictionary, missing, cohort_sizes", "for axis, (group, counts)",
                   "advanced_ready = (", "batch = control_batch_effect(", "chemistry, descriptors"):
        run(marker)
    run('scientific_summary = {}')
    assert scope["scientific_summary"]["sampling"]["plate_controls"]["sampled_groups"] == 2
    assert "sampling-and-control-sensitivity" in scope["scientific_figures"]
    figures = scope["advanced_figures"]
    assert set(figures) == {"cohort-missingness", "treatment-and-control-coverage",
                            "embedding-quality", "projection-density", "control-batch-and-contrasts",
                            "outlier-cohort-investigation"}
    for name, figure in figures.items():
        figure.savefig(tmp_path / f"{name}.png")
    json.dumps(scope["advanced_summary"], allow_nan=False)


def test_group_aware_sampling_reserves_complete_sparse_dose_series(tmp_path):
    rows = []
    for compound in ("a", "b", "c"):
        for dose, count in ((1, 12), (10, 1), (100, 1)):
            for _ in range(count):
                rows.append((str(len(rows)), compound, dose))
    frame = pd.DataFrame(rows, columns=["well_id", "treatment", "concentration"])
    frame["perturbation_type"] = "COMPOUND"
    frame["experiment_name"] = "e"
    selected, stats = eda.group_aware_wells(
        frame, ["treatment", "experiment_name"], ["concentration"],
        cap=8, per_stratum=2, min_strata=3,
    )
    assert stats == {"eligible_groups": 3, "sampled_groups": 2, "sampled_wells": 8}
    assert selected.groupby("treatment")["concentration"].nunique().tolist() == [3, 3]
    assert eda.sampling_coverage(frame, {"targeted": selected})["targeted"]["reported_dose_strata"] == 6
    path = tmp_path / "dose.parquet"
    angles = np.log10(frame["concentration"]) / 5
    pq.write_table(pa.table({"well_id": frame["well_id"], "feature_0": np.cos(angles),
                             "feature_1": np.sin(angles)}), path)
    targeted = eda.targeted_morphology(path, frame, frame.iloc[:2], 8, 30, 42, dose_compound="treatment")
    assert targeted["contrasts"]["dose_morphology"]["clusters"] == 3
    assert targeted["coverage"]["uniform_projection"]["reported_dose_strata"] == 1
    assert targeted["coverage"]["dose_morphology"]["reported_dose_strata"] == 9
