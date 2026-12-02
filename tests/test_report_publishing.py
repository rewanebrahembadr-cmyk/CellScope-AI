import base64
import json
from datetime import datetime, timezone

import pytest

from cellscope.report_publishing import (
    ReportPublishError,
    publish_reports,
    report_files,
)

COMPLETED = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)
REF = "heads/research-reporting"


def test_atomic_private_push_retries_without_clobbering_latest():
    blobs = []
    trees = []
    commits = []
    patches = []

    def api(method, path, payload=None):
        if path == "/":
            assert method == "GET"
            return {"private": True}
        if path == f"/git/ref/{REF}":
            return {"object": {"sha": f"head-{len(patches)}"}}
        if path.startswith("/git/commits/"):
            return {"tree": {"sha": path.rsplit("/", 1)[-1] + "-tree"}}
        if path.startswith("/contents/"):
            if len(patches) == 0 or "/eda/" in path:
                raise ReportPublishError("Missing index.", 404)
            return {"content": base64.b64encode(
                b'{"timestamp_utc":"20261129T120000-000000Z"}'
            ).decode()}
        if path == "/git/blobs":
            blobs.append(base64.b64decode(payload["content"]))
            return {"sha": f"blob-{len(blobs)}"}
        if path == "/git/trees":
            trees.append(payload)
            return {"sha": "tree"}
        if path == "/git/commits":
            commits.append(payload)
            return {"sha": "commit"}
        assert method == "PATCH" and path == f"/git/refs/{REF}"
        assert payload == {"sha": "commit", "force": False}
        patches.append(payload)
        if len(patches) == 1:
            raise ReportPublishError("Concurrent update.", 422)
        return {}

    assert publish_reports(api, COMPLETED, {
        "dataset_audit": {"metadata_rows": 10}, "eda": {"experiment_or_plate_groups": 3},
    }) == "commit"
    assert [commit["parents"] for commit in commits] == [["head-0"], ["head-1"]]
    assert trees[1]["base_tree"] == "head-1-tree"
    paths = [entry["path"] for entry in trees[1]["tree"]]
    assert "reports/dataset_audit/20261128T120000-000000Z.json" in paths
    assert "reports/dataset_audit/latest.json" not in paths
    assert "reports/eda/latest.json" in paths
    assert json.loads(blobs[0])["metrics"] == {"metadata_rows": 10}


def test_public_destination_is_rejected_before_writes():
    def api(method, path):
        assert (method, path) == ("GET", "/")
        return {"private": False}

    with pytest.raises(ReportPublishError, match="private"):
        publish_reports(api, COMPLETED, {"evaluation": {"macro_ap": 0.4}})


@pytest.mark.parametrize("metrics", [
    {"treatment": 1}, {"run_count": "restricted identifier"}, {"run_count": float("nan")},
])
def test_rejects_non_allowlisted_payloads(metrics):
    with pytest.raises(ValueError):
        report_files("experiments", COMPLETED, metrics)


def test_generated_eda_figure_and_index():
    pytest.importorskip("matplotlib")
    stamp, files = report_files(
        "eda", COMPLETED, {"treatment_experiment_dose_groups": 10}, {1: 4, 2: 6},
    )
    index = json.loads(files["reports/eda/latest.json"])
    assert index["report"] == f"reports/eda/{stamp}.json"
    assert files[index["figures"][0]].startswith(b"\x89PNG\r\n\x1a\n")


def test_notebook_works_with_missing_colab_secret(monkeypatch, capsys):
    import sys
    from pathlib import Path
    from types import ModuleType

    notebook = Path(__file__).resolve().parents[1] / "notebooks/CellScope_AI.ipynb"
    cell, = ["".join(cell["source"]) for cell in json.loads(notebook.read_text())["cells"]
             if "def publish_current_audit():" in "".join(cell["source"])]
    google = ModuleType("google")
    colab = ModuleType("google.colab")
    google.colab = colab

    class MissingSecret:
        def get(self, name):
            assert name == "CELLSCOPE_GITHUB_REPORT_TOKEN"
            raise RuntimeError("sensitive authentication diagnostic")

    colab.userdata = MissingSecret()
    monkeypatch.setitem(sys.modules, "google", google)
    monkeypatch.setitem(sys.modules, "google.colab", colab)
    scope = {"PUBLISH_AUTHORIZED_AGGREGATES": True,
             "REPORT_SECRET": "CELLSCOPE_GITHUB_REPORT_TOKEN"}
    exec(compile(cell, notebook.name, "exec"), scope)
    output = capsys.readouterr().out
    assert "Drive backup is available" in output
    assert "sensitive authentication diagnostic" not in output
