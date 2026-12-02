"""Embed the maintained leader research code in the standalone notebook."""

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / "notebooks/CellScope_AI_Leader_Research.ipynb"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    notebook = json.loads(NOTEBOOK.read_text())
    helpers, = [cell for cell in notebook["cells"] if cell["metadata"].get("id") == "leader-helpers"]
    code = (ROOT / "src/cellscope/leader_research.py").read_text().splitlines(keepends=True)[2:]
    if args.check and helpers["source"] != code:
        parser.error("Leader notebook has stale embedded code.")
    helpers["source"] = code
    for cell in notebook["cells"]:
        if cell["cell_type"] == "code":
            compile("".join(cell["source"]), NOTEBOOK.name, "exec")
    if not args.check:
        NOTEBOOK.write_text(json.dumps(notebook, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
