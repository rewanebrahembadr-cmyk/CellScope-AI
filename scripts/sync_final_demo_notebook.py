"""Generate the standalone final-demo Colab from shared retrieval/export logic."""

import argparse
import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
API = ROOT / "platform/api"
OUTPUT = ROOT / "notebooks/CellScope_AI_Final_Demo.ipynb"


def generate():
    research = (API / "research.py").read_text()
    selected = {"MoleculeQuery", "molecule"}
    molecule_code = "\n\n".join(ast.get_source_segment(research, node)
                                for node in ast.parse(research).body if getattr(node, "name", "") in selected)
    exporter = (API / "export_demo.py").read_text()
    exporter = "\n".join(line for line in exporter.splitlines() if not line.startswith(("from morphology ", "from research ", "from import_artifact ")))
    imports = (API / "import_artifact.py").read_text()
    leader_code = next(ast.get_source_segment(imports, node) for node in ast.parse(imports).body
                       if getattr(node, "name", "") == "leader_payload")
    cells = [
        ("markdown", "intro", """# CellScope AI — Intelligent Drug Discovery & Target Prioritization

*From Cellular Phenotypes to Molecular Insights.*

**Authors** · Rewan Ebrahem Badr (Team Leader), Saied Salah Saied, Youssef Wael Nagah, Rewan Mousa Abd Elaati, Mohamed Fathi Hamed, Mohamed Darwish Hemida

Digital Egypt Pioneers Initiative (DEPI)

## Internal competition demonstration
Run all and authorize Drive. This targeted Phase 13 export reuses the frozen V03 handoff.
The project leader confirmed internal academic use. This is a record of user authorization.
Public redistribution requires separate review. Keep both generated JSON files internal.
The cosine adapter uses provider-reported reference IDs. Its scores are uncalibrated similarity hypotheses.
Exposure to original foundation-model pretraining and the effect of plate or dose remain unresolved.
No training, evaluation tuning, raw-data processing, or GitHub publishing occurs here."""),
        ("code", "dependencies", """%pip install -q 'rdkit==2025.3.2' 'pydantic>=2.10,<3' 'fastapi==0.115.12'"""),
        ("code", "drive", """from google.colab import drive
from pathlib import Path
drive.mount("/content/drive")
ROOT = Path("/content/drive/MyDrive")
SOURCE = ROOT / "CellScope_AI_Modeling_Handoff/V03"
if not (SOURCE / "handoff_manifest.json").is_file():
    raise FileNotFoundError(f"Open or share the complete V03 folder at {SOURCE} and rerun.")"""),
        ("code", "retrieval", (API / "morphology.py").read_text() + "\nfrom fastapi import HTTPException\n\n" + molecule_code),
        ("code", "exporter", exporter + "\n\n" + leader_code),
        ("code", "run", """output = export_demo(SOURCE, ROOT / "CellScope_AI_Final_Demo")
print(f"Internal demo exported to {output}")
print("Load offline_demo.json in the standalone Final Demo HTML.")
print("For live retrieval, import catalog_artifact.json into the private platform.")"""),
    ]
    document = {"nbformat": 4, "nbformat_minor": 5, "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python"},
        "colab": {"name": OUTPUT.name},
    }, "cells": [
        {"cell_type": kind, "id": name, "metadata": {}, "source": body.splitlines(keepends=True),
         **({"execution_count": None, "outputs": []} if kind == "code" else {})}
        for kind, name, body in cells
    ]}
    return json.dumps(document, indent=1, ensure_ascii=False) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    content = generate()
    if parser.parse_args().check:
        if OUTPUT.read_text() != content:
            raise SystemExit("Final demo notebook is out of sync.")
    else:
        OUTPUT.write_text(content)
