"""Exercise embedded notebook cells from outside the repository."""

import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

import pytest

NOTEBOOK = Path(__file__).resolve().parents[1] / "notebooks/CellScope_AI.ipynb"


def test_standalone_audit_and_report(tmp_path, monkeypatch):
    pa = pytest.importorskip("pyarrow")
    pq = pytest.importorskip("pyarrow.parquet")
    pytest.importorskip("pandas")
    pytest.importorskip("rarfile")
    cells = [cell for cell in json.loads(NOTEBOOK.read_text())["cells"]
             if cell["cell_type"] == "code"]
    monkeypatch.chdir(tmp_path)

    def run_cell(marker):
        code, = ["".join(cell["source"]) for cell in cells
                 if marker in "".join(cell["source"])]
        exec(compile(code, "CellScope_AI.ipynb", "exec"), scope)

    scope = {"__name__": "__main__"}
    run_cell("def extract_embeddings(")
    run_cell("def allocate_report_part(")
    run_cell("EXPECTED_INPUTS =")
    data = tmp_path / "drive"
    data.mkdir()
    for name in scope["EXPECTED_INPUTS"]:
        (data / name).write_text("synthetic archive placeholder")
    (data / "metadata_rxrx3_core.csv").write_text(
        "well_id,treatment,perturbation_type,experiment_name,concentration\n"
        "01,compound,COMPOUND,e,1\n"
        "02,gene,CRISPR,e,\n"
    )

    def staged_parquet(first, second, scratch, max_bytes):
        assert first.is_file() and second.is_file() and max_bytes > 0
        candidate = scratch / "synthetic.parquet"
        pq.write_table(pa.table({"well_id": ["01", "02"], "feature_0": [1.0, 2.0]}),
                       candidate)
        return candidate

    scope.update(
        DATA_DIR=data, REPORT_DIR=data / "reports", SCRATCH=tmp_path / "scratch",
        MAX_MEMBER_BYTES=1024**2, BATCH_ROWS=1, REFERENCE_CSV=None, SAVE_ADVANCED_EDA=False, SAVE_PRIOR_PARTS=True, PHASE05_APPROVED=False,
        SMILES_COL=None, time=time, tempfile=tempfile, sys=sys, json=json, shutil=shutil,
        extract_embeddings=staged_parquet, pins={}, preprocessing_summary={"status": "blocked"},
    )
    run_cell("collection_started =")
    previous_path = scope["parquet_path"]
    run_cell("collection_started =")
    assert not previous_path.exists()
    run_cell("inspection_started =")
    run_cell("reference_summary = None")
    run_cell("smiles_summary = None")
    scope["eda"] = scope["metadata_eda"](scope["metadata"])
    run_cell("resources = {")
    saved = json.loads(scope["report_path"].read_text())
    assert saved["embeddings_and_well_join"]["shared_wells"] == 2
    assert saved["metadata"]["rows"] == 2
    assert saved["eda"]["treatment_experiment_dose_groups"] == 1
    assert saved["parquet"]["sha256"]
    assert saved["reference"] is saved["smiles"] is None
    scope["extraction_run"].cleanup()
