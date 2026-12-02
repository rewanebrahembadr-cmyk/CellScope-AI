"""Inspect a returned Drive delivery and copy a read-only research handoff."""

import ast
import hashlib
import json
import shutil
import tempfile
import zipfile
from pathlib import Path

CHECKPOINT_SUFFIXES = {".pt", ".pth", ".ckpt", ".safetensors", ".npz", ".pkl", ".pickle", ".joblib", ".skops"}


def member05_files(root):
    """Exclude Drive copy variants and transient notebook checkpoints."""
    return sorted(path for path in root.rglob("*") if path.is_file()
                  and all(not part.casefold().startswith("copy of ")
                          and part not in {".ipynb_checkpoints", "__pycache__"}
                          for part in path.relative_to(root).parts))


def inspect_member04(source):
    notebook_path = source / "01_Modeling.ipynb"
    notebook = json.loads(notebook_path.read_text())
    code = [cell for cell in notebook["cells"] if cell["cell_type"] == "code"
            and "".join(cell["source"]).strip()]
    definitions = set()
    unparsed = 0
    for cell in code:
        try:
            tree = ast.parse("".join(cell["source"]))
        except SyntaxError:
            unparsed += 1  # A returned Colab cell may contain shell or IPython magics.
            continue
        definitions.update(node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef))

    data = source / "02_Data"
    previous = source / "04_Results"
    manifest = json.loads((data / "package_manifest.json").read_text())
    required = manifest["files"]
    expected = {
        "data_splits.csv", "gene_reference_profiles.parquet", "processed_compounds.parquet",
        "morphology_features.parquet", "dose_features.parquet", "molecular_features.parquet",
        "reference_coverage.json", "feature_dictionary.json",
    }
    if expected - set(required):
        raise ValueError("Member 04 data manifest omits required research inputs.")
    if any(Path(name).name != name or name.casefold().startswith("copy of ")
           or not (data / name).is_file() or (data / name).stat().st_size == 0
           for name in required):
        raise ValueError("Member 04 has missing, empty or invalid modeling data files.")
    files = member05_files(previous)
    records = []
    checkpoints = []
    configs = {}
    for path in files:
        relative = path.relative_to(previous).as_posix()
        suffix = path.suffix.lower()
        records.append({"path": relative, "bytes": path.stat().st_size})
        if suffix == ".json" and path.stat().st_size < 1024**2:
            try:
                parsed = json.loads(path.read_text())
            except (ValueError, UnicodeError):
                continue
            if isinstance(parsed, dict):
                configs[relative] = parsed
        if suffix in CHECKPOINT_SUFFIXES:
            checkpoint = {"path": relative, "format": suffix, "status": "manual_review"}
            if suffix in {".pt", ".pth", ".ckpt", ".npz"}:
                checkpoint["zip_container"] = zipfile.is_zipfile(path)
            if suffix in {".pkl", ".pickle", ".joblib", ".skops"}:
                checkpoint["reason"] = "Serialized estimator needs trusted export or supervised reconstruction."
            checkpoints.append(checkpoint)
    for checkpoint in checkpoints:
        matched = []
        for config_path, config in configs.items():
            declared = config.get("checkpoint") or config.get("checkpoint_path")
            if declared not in {checkpoint["path"], Path(checkpoint["path"]).name}:
                continue
            if "model_kind" in config:
                matched.append((config_path, config["model_kind"]))
        if len(matched) == 1:
            checkpoint.update(config=matched[0][0], model_kind=matched[0][1])
            kind = checkpoint["model_kind"]
            if kind == "chemical_knn_npz" and checkpoint["format"] == ".npz" and checkpoint.get("zip_container"):
                checkpoint["status"] = "supported_format_requires_load_validation"
            elif (kind == "torch_sequential" and checkpoint["format"] in {".pt", ".pth", ".ckpt"}
                  and checkpoint.get("zip_container")):
                checkpoint["status"] = "supported_format_requires_load_validation"
        elif len(matched) > 1:
            checkpoint["reason"] = "Multiple frozen configurations claim this checkpoint."

    def evidence(*terms):
        return [item["path"] for item in records if any(term in item["path"].lower() for term in terms)]

    if not files:
        raise FileNotFoundError("The returned 04_Results is empty. Use the completed Member 04 delivery.")
    inventory = {
        "notebook_sha256": hashlib.sha256(notebook_path.read_bytes()).hexdigest(),
        "notebook": {"code_cells": len(code), "cells_with_saved_outputs": sum(bool(c.get("outputs")) for c in code),
                     "cells_not_parseable_as_plain_python": unparsed, "defined_functions": sorted(definitions)},
        "result_files": records, "checkpoints": checkpoints,
        "result_path_hints": {
            "validation": evidence("validation", "val_"), "test": evidence("test"),
            "metrics": evidence("metric", "performance"), "configs": evidence("config"),
            "predictions": evidence("predict", "ranking"), "ablation": evidence("ablation"),
            "scaffold": evidence("scaffold"), "bootstrap": evidence("bootstrap", "confidence"),
            "mlflow": evidence("mlflow", "mlruns"),
        },
        "notes": "Path hints guide inspection and do not verify scientific results or split provenance.",
    }
    return required, files, inventory


def package_member05(source, destination, starter, instructions):
    """Copy inspected evidence without running Member 04 code or altering its outputs."""
    required, files, inventory = inspect_member04(source)
    if destination.exists():
        old = destination / "03_Modeling_Handoff/inventory.json"
        if not old.is_file() or json.loads(old.read_text()) != inventory:
            raise ValueError("Existing Member 05 kit differs from this delivery. Preserve it and review the source.")
        for item in inventory["result_files"]:
            copied = destination / "03_Modeling_Handoff/04_Results" / item["path"]
            if not copied.is_file() or copied.stat().st_size != item["bytes"]:
                raise ValueError(f"The existing Member 05 kit is missing {item['path']}.")
        return destination
    with tempfile.TemporaryDirectory(dir=destination.parent) as temporary:
        kit = Path(temporary) / destination.name
        data = kit / "02_Data"
        evidence = kit / "03_Modeling_Handoff"
        data.mkdir(parents=True)
        evidence.mkdir()
        for name in ["package_manifest.json", *required]:
            shutil.copyfile(source / "02_Data" / name, data / name)
        shutil.copyfile(source / "01_Modeling.ipynb", evidence / "01_Modeling.ipynb")
        for entry, path in zip(inventory["result_files"], files):
            output = evidence / "04_Results" / entry["path"]
            output.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, output)
            if output.stat().st_size != entry["bytes"]:
                raise OSError(f"Incomplete result copy: {entry['path']}")
        (evidence / "inventory.json").write_text(json.dumps(inventory, indent=2) + "\n", encoding="utf-8")
        (kit / "01_Advanced_Research.ipynb").write_text(starter, encoding="utf-8")
        (kit / "04_Instructions.md").write_text(instructions, encoding="utf-8")
        for name in ("metrics", "figures", "mlflow", "checkpoints", "notes"):
            (kit / "05_Results" / name).mkdir(parents=True, exist_ok=True)
        kit.rename(destination)
    return destination
