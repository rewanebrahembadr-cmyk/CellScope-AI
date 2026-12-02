from types import SimpleNamespace

from cellscope.notebook_runtime import (
    allocate_report_part,
    restart_packages,
    scientific_insights,
)


def test_restart_after_install_detects_stale_loaded_versions():
    pins = {"numpy": "2.2.6", "rdkit": "2025.3.2", "numba": "0.61.2"}
    loaded = {"numpy": SimpleNamespace(__version__="2.4.0"),
              "rdkit": SimpleNamespace(__version__="2025.03.2")}
    assert restart_packages(pins, loaded, {k: k for k in pins}, pins.get) == ["numpy"]
    loaded["numpy"].__version__ = "2.2.6"
    assert restart_packages(pins, loaded, {k: k for k in pins}, pins.get) == []


def test_sequential_reports_preserve_previous_versions(tmp_path):
    name = "Part_03_Scientific_EDA_Completion"
    old = allocate_report_part(tmp_path, name)
    marker = old / "summary.json"
    marker.write_text("old")
    new = allocate_report_part(tmp_path, name)
    assert old.name.endswith("_V01") and new.name.endswith("_V02")
    assert marker.read_text() == "old"
    report = scientific_insights(name, {
        "completed_utc": "2026-11-28T12:00:00+00:00", "results": {"coverage": {"wells": 42}},
    })
    assert '"wells": 42' in report and "No result was produced" in report
