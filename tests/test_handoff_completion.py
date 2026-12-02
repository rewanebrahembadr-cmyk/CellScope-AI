"""Validate targeted V02 creation and license-gated annotation mapping."""

import hashlib
import importlib
import io
import json
import urllib.request

import pytest

np = pytest.importorskip("numpy")
pd = pytest.importorskip("pandas")
pa = pytest.importorskip("pyarrow")
pq = pytest.importorskip("pyarrow.parquet")
completion = importlib.import_module("cellscope.handoff_completion")


def test_targeted_completion_from_v01(tmp_path, monkeypatch):
    source = tmp_path / "V01"
    for folder in ("04_Engineered_Features", "03_Processed_Data", "05_Reference_Data"):
        (source / folder).mkdir(parents=True, exist_ok=True)
    manifest = {"artifacts": [], "missing_artifacts": {
        "04_Engineered_Features/gene_reference_profiles.parquet": "pending",
    }}
    original = source / "handoff_manifest.json"
    original.write_text(json.dumps(manifest))
    (source / "04_Engineered_Features/feature_dictionary.json").write_text(
        json.dumps({"morphology_order": [f"feature_{i}" for i in range(384)]})
    )
    pd.DataFrame({
        "well_id": ["g1", "g2", "g3", "control"], "treatment": ["guide1", "guide2", "guide3", "EMPTY_control"],
        "gene": ["G", "G", "H", "G"],
    }).to_parquet(source / "03_Processed_Data/processed_crispr.parquet", index=False)
    pd.DataFrame({
        "treatment": ["DRUG_1", "AMB_a", "AMB_b"], "structural_group": ["C", "D", "E"],
        "split": ["train", "validation", "test"],
    }).to_parquet(source / "03_Processed_Data/processed_compounds.parquet", index=False)
    pq.write_table(pa.table({
        "well_id": ["g1", "g2", "g3", "control"],
        "embedding": pa.FixedSizeListArray.from_arrays(pa.array(
            np.repeat([1., 3., 4., 999.], 384).astype(np.float32)
        ), 384),
    }), source / "04_Engineered_Features/morphology_features.parquet")
    v02, coverage, missing = completion.complete_handoff_v02(tmp_path, "{}")
    assert coverage["status"] == "blocked" and len(missing) == 3
    assert json.loads(original.read_text()) == manifest
    profiles = pd.read_parquet(v02 / "04_Engineered_Features/gene_reference_profiles.parquet")
    assert profiles.loc[profiles.reported_gene.eq("G"), "embedding"].item()[0] == 2
    assert not (v02 / "05_Reference_Data/compound_gene_interactions.csv").exists()

    approvals = tmp_path / "_approved_inputs"
    approvals.mkdir()
    (approvals / "reference_approval.json").write_text(
        '{"internal_reuse_approved":true,"evidence":"fixture"}'
    )
    annotations = (b"treatment,gene_symbol,nM_value,measurement_type\n"
                   b"DRUG,G,10,ic50\nDRUG,X,10,ic50\nAMB,G,10,ic50\nDRUG,H,15,ec50\n")
    monkeypatch.setattr(completion, "REFERENCE_DIGEST", hashlib.sha256(annotations).hexdigest())
    monkeypatch.setattr(urllib.request, "urlopen", lambda *_args, **_kwargs: io.BytesIO(annotations))
    _, coverage, missing = completion.complete_handoff_v02(tmp_path, "{}")
    assert coverage["mapped_pairs_by_split"] == {"train": 2, "validation": 0, "test": 0}
    assert coverage["identifier_status"]["compound"]["ambiguous"] == 1
    assert coverage["by_split"]["train"]["candidate_ic50_positive_pairs"] == 1
    assert missing == {}
    assert json.loads(original.read_text()) == manifest
