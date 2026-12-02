"""Copy only approved V03 artifacts into the Drive-only modeling kit."""

import hashlib
import json
import shutil
import tempfile
from pathlib import Path

KIT_INPUTS = (
    "03_Processed_Data/processed_compounds.parquet",
    "03_Processed_Data/processed_crispr.parquet",
    "04_Engineered_Features/morphology_features.parquet",
    "04_Engineered_Features/molecular_features.parquet",
    "04_Engineered_Features/gene_reference_profiles.parquet",
    "04_Engineered_Features/dose_features.parquet",
    "04_Engineered_Features/feature_dictionary.json",
    "05_Reference_Data/compound_gene_interactions.csv",
    "05_Reference_Data/mapped_interactions.parquet",
    "05_Reference_Data/identifier_mapping.csv",
    "05_Reference_Data/reference_coverage.json",
    "06_Data_Splits/data_splits.csv",
    "06_Data_Splits/split_summary.json",
    "06_Data_Splits/scaffold_groups.csv",
    "07_Preprocessing/preprocessing_parameters.json",
)


def package_member04(source, destination, starter, instructions):
    """Build the kit once and preserve completed results on repeated runs."""
    manifest_path = source / "handoff_manifest.json"
    manifest_bytes = manifest_path.read_bytes()
    manifest = json.loads(manifest_bytes)
    absent = [name for name in KIT_INPUTS if (
        name not in manifest["artifacts"] or not (source / name).is_file()
        or (source / name).stat().st_size == 0
    )]
    if absent:
        raise FileNotFoundError("V03 is missing required artifacts: " + ", ".join(absent))
    identity = {
        "source_version": "V03", "source_manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
        "files": [Path(name).name for name in KIT_INPUTS],
        "internal_academic_use_only": True,
    }
    if destination.exists():
        existing = destination / "02_Data/package_manifest.json"
        if not existing.is_file() or json.loads(existing.read_text()) != identity:
            raise ValueError("Existing kit differs from V03. Preserve it and review before replacing.")
        if any(not (destination / "02_Data" / name).is_file() for name in identity["files"]):
            raise FileNotFoundError("Existing kit is incomplete. Recover it before using it.")
        if not all((destination / name).is_file() for name in ("01_Modeling.ipynb", "03_Instructions.md")):
            raise FileNotFoundError("Existing kit is missing its notebook or guide.")
        if not (destination / "04_Results").is_dir():
            raise FileNotFoundError("Existing kit is missing its results directory.")
        return destination
    with tempfile.TemporaryDirectory(dir=destination.parent) as temporary:
        kit = Path(temporary) / destination.name
        data = kit / "02_Data"
        data.mkdir(parents=True)
        for path in KIT_INPUTS:
            output = data / Path(path).name
            shutil.copyfile(source / path, output)
            if output.stat().st_size != (source / path).stat().st_size:
                raise OSError(f"Incomplete copy: {path}")
        (data / "package_manifest.json").write_text(json.dumps(identity, indent=2) + "\n")
        (kit / "01_Modeling.ipynb").write_text(starter, encoding="utf-8")
        (kit / "03_Instructions.md").write_text(instructions, encoding="utf-8")
        for folder in ("checkpoints", "metrics", "figures", "mlflow"):
            (kit / "04_Results" / folder).mkdir(parents=True)
        kit.rename(destination)
    return destination
