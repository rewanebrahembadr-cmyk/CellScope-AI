"""Synchronize the self-contained notebook with the maintained audit sources."""

import argparse
import ast
import json
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / "notebooks/CellScope_AI.ipynb"


def generated_sources():
    audit = (ROOT / "src/cellscope/audit.py").read_text()
    fields = next(
        ast.unparse(node.value)
        for node in ast.parse(audit).body
        if isinstance(node, ast.Assign)
        and any(isinstance(target, ast.Name) and target.id == "REQUIRED_FIELDS"
                for target in node.targets)
    )
    helpers = (ROOT / "src/cellscope/dataset_audit.py").read_text().split("\n", 1)[1].lstrip().replace(
        "from cellscope.audit import REQUIRED_FIELDS", f"REQUIRED_FIELDS = {fields}"
    )
    pins = (ROOT / "configs/notebook-requirements.txt").read_text().splitlines()
    manifest = json.loads((ROOT / "data/manifest.json").read_text())
    publishing = (ROOT / "src/cellscope/report_publishing.py").read_text().split("\n", 1)[1].lstrip()
    advanced = (ROOT / "src/cellscope/advanced_eda.py").read_text().split("\n", 1)[1].lstrip()
    for shared_import in ("import numpy as np", "import pandas as pd", "import pyarrow.parquet as pq"):
        advanced = advanced.replace(shared_import + "\n", "")
    runtime = (ROOT / "src/cellscope/notebook_runtime.py").read_text().split("\n", 1)[1].lstrip()
    runtime = runtime.replace("import json\nfrom pathlib import Path\n\n", "")
    prep = (ROOT / "src/cellscope/preprocessing.py").read_text().split("\n", 1)[1].lstrip()
    for shared_import in ("import json", "import tempfile", "from pathlib import Path",
                          "import numpy as np", "import pandas as pd", "import pyarrow as pa",
                          "import pyarrow.parquet as pq"):
        prep = prep.replace(shared_import + "\n", "")
    prep = prep.replace("from collections import Counter, defaultdict", "from collections import defaultdict")
    prep = prep.replace("from collections import defaultdict\n\n\n\n", "from collections import defaultdict\n\n\n")
    core = (ROOT / "src/cellscope/core_features.py").read_text().split("\n", 1)[1].lstrip()
    imports = ("import json", "import tempfile", "from pathlib import Path",
               "from collections import defaultdict", "import numpy as np", "import pandas as pd",
               "import pyarrow as pa", "import pyarrow.parquet as pq",
               "from cellscope.preprocessing import phase05_batches")
    for shared_import in imports:
        core = core.replace(shared_import + "\n", "")
    handoff = (ROOT / "src/cellscope/handoff.py").read_text().split("\n", 1)[1].lstrip()
    for shared_import in ("import hashlib", "import io", "import json", "from pathlib import Path",
                          "import numpy as np", "import pandas as pd", "import pyarrow as pa",
                          "import pyarrow.parquet as pq",
                          "from cellscope.core_features import molecule_features, reference_profiles",
                          "from cellscope.preprocessing import phase05_batches"):
        handoff = handoff.replace(shared_import + "\n", "")
    files = {
        "01_Research/Business_Understanding.md": "docs/phases/01-business-understanding.md",
        "01_Research/Literature_Review.md": "docs/research/literature_matrix.md",
        "01_Research/Research_Reference_Matrix.csv": "docs/research/reference_matrix.csv",
        "02_Data_Documentation/Dataset_Description.md": "docs/data/scientific_validation.md",
        "02_Data_Documentation/Data_Dictionary.csv": "docs/data/handoff_dictionary.csv",
        "09_Modeling_Instructions/Modeling_Handoff.md": "docs/research/modeling_handoff.md",
        "09_Modeling_Instructions/Evaluation_Protocol.md": "docs/research/handoff_evaluation.md",
        "09_Modeling_Instructions/Known_Limitations.md": "docs/data/dataset_access_audit.md",
        "README.md": "docs/research/modeling_handoff.md",
    }
    docs = {name: (ROOT / path).read_text() for name, path in files.items()}
    docs["01_Research/Research_Hypotheses.md"] = (ROOT / "docs/research/handoff_hypotheses.md").read_text()
    docs["07_Preprocessing/preprocessing_documentation.md"] = (
        ROOT / "docs/research/modeling_handoff.md"
    ).read_text()
    completion = (ROOT / "src/cellscope/handoff_completion.py").read_text().split("\n", 1)[1].lstrip()
    completion = completion.replace(
        "from cellscope.handoff import REFERENCE_DIGEST, REFERENCE_URL, write_handoff_json",
        """REFERENCE_URL = ("https://raw.githubusercontent.com/recursionpharma/EFAAR_benchmarking/"
                 "master/efaar_benchmarking/benchmark_annotations/compound_gene_interactions.csv")
REFERENCE_DIGEST = "7d34ef38abf665e5e243e8c0c307641f53dc080731a9aaf6c2f289527b089c71"

def write_handoff_json(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\\n", encoding="utf-8")""",
    )
    starter = (ROOT / "notebooks/CellScope_AI_Modeling.ipynb").read_text()
    completion += (
        f"\nSTARTER_NOTEBOOK = {starter!r}\n"
        'result_path, coverage, missing = complete_handoff_v03(\n'
        '    Path("/content/drive/MyDrive/CellScope_AI_Modeling_Handoff"), STARTER_NOTEBOOK,\n'
        ')\nprint("Handoff:", result_path)\nprint("Coverage:", coverage)\nprint("Remaining:", missing)\n'
    )
    completion = "def run_targeted_completion():\n" + textwrap.indent(completion, "    ")
    kit_source = (ROOT / "src/cellscope/member04_kit.py").read_text().split("\n", 1)[1].lstrip()
    kit_instructions = (ROOT / "docs/research/member04_instructions.md").read_text()
    kit_source += (
        f"\nKIT_STARTER = {starter!r}\nKIT_INSTRUCTIONS = {kit_instructions!r}\n"
        'drive_root = Path("/content/drive/MyDrive")\n'
        'location = package_member04(drive_root / "CellScope_AI_Modeling_Handoff/V03",\n'
        '                            drive_root / "CellScope_AI_Member04", KIT_STARTER, KIT_INSTRUCTIONS)\n'
        'print("Internal Team Member 04 kit:", location)\n'
    )
    kit_source = "def build_member04_kit():\n" + textwrap.indent(kit_source, "    ")
    advanced_starter = (ROOT / "notebooks/CellScope_AI_Advanced_Research.ipynb").read_text()
    advanced_guide = (ROOT / "docs/research/member05_instructions.md").read_text()
    advanced_kit = (ROOT / "src/cellscope/member05_kit.py").read_text().split("\n", 1)[1].lstrip()
    advanced_kit += (
        f"\nSTARTER = {advanced_starter!r}\nINSTRUCTIONS = {advanced_guide!r}\n"
        'drive_root = Path("/content/drive/MyDrive")\n'
        'location = package_member05(drive_root / "CellScope_AI_Member04",\n'
        '                            drive_root / "CellScope_AI_Member05", STARTER, INSTRUCTIONS)\n'
        'print("Internal Team Member 05 kit:", location)\n'
        'evidence = json.loads((location / "03_Modeling_Handoff/inventory.json").read_text())\n'
        'print("Checkpoint compatibility inventory:", evidence["checkpoints"])\n'
    )
    advanced_kit = "def build_member05_kit():\n" + textwrap.indent(advanced_kit, "    ")
    return {
        "package-member05": advanced_kit + "\n\nif PACKAGE_MEMBER05_ONLY:\n    build_member05_kit()\n",
        "package-member04": kit_source + "\n\nif PACKAGE_MEMBER04_ONLY and not PACKAGE_MEMBER05_ONLY:\n    build_member04_kit()\n",
        "complete-v02": completion + "\n\nif COMPLETE_V02_ONLY and not (PACKAGE_MEMBER04_ONLY or PACKAGE_MEMBER05_ONLY):\n    run_targeted_completion()\n",
        "handoff-helpers": handoff.lstrip(),
        "handoff-documents": f"HANDOFF_DOCUMENTS = {docs!r}\n",
        "core-feature-helpers": core.lstrip(),
        "preprocessing-helpers": prep,
        "notebook-runtime-helpers": runtime,
        "advanced-eda-helpers": advanced,
        "report-publishing-helpers": publishing,
        "audit-helpers": helpers,
        "audit-dependencies": f"REQUIREMENTS = {pins!r}\n",
        "audit-inputs": f"EXPECTED_INPUTS = {manifest['inputs']!r}\n",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    notebook = json.loads(NOTEBOOK.read_text())
    generated = generated_sources()
    seen = set()
    for cell in notebook["cells"]:
        if cell["cell_type"] == "code":
            compile("".join(cell["source"]), NOTEBOOK.name, "exec")
        key = cell["metadata"].get("id")
        if key not in generated:
            continue
        if key in seen or cell["cell_type"] != "code":
            parser.error(f"Expected one code cell for {key}")
        seen.add(key)
        content = generated[key]
        if cell["metadata"].get("skip_during_v02"):
            content = 'if not globals().get("COMPLETE_V02_ONLY", False):\n' + textwrap.indent(content, "    ")
        expected = content.splitlines(keepends=True)
        if args.check and cell["source"] != expected:
            parser.error(f"{key} is out of date. Run python scripts/sync_notebook.py.")
        cell["source"] = expected
    if seen != generated.keys():
        parser.error(f"Missing generated cells: {sorted(generated.keys() - seen)}")
    if not args.check:
        NOTEBOOK.write_text(json.dumps(notebook, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
