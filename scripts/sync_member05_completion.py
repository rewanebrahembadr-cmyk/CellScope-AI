"""Generate the self-contained Member 05 completion notebook."""

import argparse
import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "notebooks/CellScope_AI_Member05_Completion.ipynb"

def generated():
    platform = ROOT / "platform"
    prior = json.loads((ROOT / "notebooks/CellScope_AI_Final_Demo.ipynb").read_text())
    historical = (platform / "research/member05_historical.json").read_text()
    study = (platform / "research/member05_replay.py").read_text()
    imported_lines = {line for node in ast.parse(study).body
                      if isinstance(node, ast.ImportFrom) and node.module == "chemical_knn"
                      for line in range(node.lineno, node.end_lineno + 1)}
    study = "\n".join(line for number, line in enumerate(study.splitlines(), 1) if number not in imported_lines)
    def cell(kind, name, source):
        return {"cell_type": kind, "id": name, "source": source.splitlines(keepends=True), "metadata": {},
                **({"execution_count": None, "outputs": []} if kind == "code" else {})}
    prior["metadata"]["colab"]["name"] = TARGET.name
    prior["cells"] = [
        cell("markdown", "member05-scope", """# CellScope AI — Intelligent Drug Discovery & Target Prioritization

*From Cellular Phenotypes to Molecular Insights.*

**Authors** · Rewan Ebrahem Badr (Team Leader), Saied Salah Saied, Youssef Wael Nagah, Rewan Mousa Abd Elaati, Mohamed Fathi Hamed, Mohamed Darwish Hemida

Digital Egypt Pioneers Initiative (DEPI)

## Member 05 completion and final integration
Authorize Drive and select **Run all**. The attached notebook remains the original contribution. Its saved aggregate values are historical. This workflow writes retrospective MLflow runs with explicit replay status. It runs the existing original-space demo export independently. It does not train models, publish data, execute team notebooks, or promote candidate annotations to reviewed positives."""),
        cell("code", "setup", """%pip install -q 'rdkit==2025.3.2' 'fastapi==0.115.12' 'mlflow-skinny==2.22.1'
from google.colab import drive
from pathlib import Path
drive.mount("/content/drive")
ROOT = Path("/content/drive/MyDrive")
SOURCE = ROOT / "CellScope_AI_Modeling_Handoff/V03"
"""),
        cell("markdown", "phase10", """## Phase 10 · Error analysis
Report compound-level annotation recovery, coverage, scaffold and similarity strata. Saved confidence intervals are historical. Paired comparisons require matching full-universe predictions on frozen compounds. No test tuning is performed.
## Phase 11 · Explainable AI
KNN signed/additive scoring depends on the frozen scoring rule and verified identities. Protein-level mechanism and direct binding need independent evidence. Existing raw OpenPhenom cosine explanations remain separate.
## Phase 12 · Experiment tracking
Run IDs created here are retrospective. No original training run metadata is synthesized."""),
        cell("code", "inputs", "import json\nHISTORICAL = json.loads(" + repr(historical) + ")"),
        cell("code", "scorer", (platform / "api/chemical_knn.py").read_text()),
        cell("code", "retrospective", study),
        cell("code", "evaluate", 'output, status = run_member05(ROOT, HISTORICAL)\nprint(output, status["status"], status.get("reason", ""))'),
        cell("markdown", "phase13", "## Phase 13 · Original-space research demo export"),
        *[entry for entry in prior["cells"] if entry["id"] in {"retrieval", "exporter"}],
        cell("code", "demo-export", 'try:\n    print(export_demo(SOURCE, ROOT / "CellScope_AI_Final_Demo"))\nexcept (FileNotFoundError, ValueError, KeyError) as error:\n    print(f"Cosine demo export blocked: {error}")'),
    ]
    return json.dumps(prior, indent=1, ensure_ascii=False) + "\n"

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    if parser.parse_args().check:
        if TARGET.read_text() != generated():
            raise SystemExit("Member 05 completion notebook out of sync")
    else:
        TARGET.write_text(generated())
