"""Validate and summarize the metadata fields used by the provider benchmark.

Concentration counts pool compound wells across treatments and experiments.
They are descriptive counts of reported numeric values with unverified units.
Dose comparisons require verified units and grouping by compound and experiment.
"""

import argparse
import csv
import json
import logging
import os
from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path

REQUIRED_FIELDS = {
    "well_id", "treatment", "perturbation_type", "experiment_name", "concentration"
}
LOGGER = logging.getLogger(__name__)


def summarize_metadata(path: Path) -> dict[str, object]:
    """Produce descriptive counts without inferring identities or labels."""
    wells: set[str] = set()
    types: Counter[str] = Counter()
    experiments: Counter[str] = Counter()
    concentrations: Counter[str] = Counter()
    missing_concentrations: Counter[str] = Counter()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        headers = reader.fieldnames or []
        missing = REQUIRED_FIELDS.difference(headers)
        if missing:
            raise ValueError(f"Missing columns: {', '.join(sorted(missing))}")
        if len(set(headers)) != len(headers):
            raise ValueError("Duplicate CSV column names")
        for row in reader:
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"Line {reader.line_num}: mismatched column count")
            for field in sorted(REQUIRED_FIELDS - {"concentration"}):
                if not row[field].strip():
                    raise ValueError(f"Line {reader.line_num}: empty {field}")
            well = row["well_id"].strip()
            if well in wells:
                raise ValueError(f"Line {reader.line_num}: duplicate well_id {well!r}")
            wells.add(well)
            kind = row["perturbation_type"].strip()
            types[kind] += 1
            experiments[row["experiment_name"].strip()] += 1
            dose = row["concentration"].strip()
            if not dose:
                missing_concentrations[kind] += 1
                continue
            try:
                concentration = Decimal(dose)
                if not concentration.is_finite() or concentration < 0:
                    raise InvalidOperation
            except InvalidOperation as exc:
                raise ValueError(f"Line {reader.line_num}: invalid concentration") from exc
            if kind == "COMPOUND":
                concentrations[str(concentration.normalize())] += 1
    if not wells:
        raise ValueError("Metadata contains no wells")
    return {
        "wells": len(wells),
        "wells_by_perturbation_type": dict(types),
        "wells_by_experiment": dict(experiments),
        "compound_wells_by_reported_concentration": dict(concentrations),
        "missing_concentration_by_perturbation_type": dict(missing_concentrations),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "metadata", nargs="?", type=Path, default=os.getenv("CELLSCOPE_METADATA_CSV")
    )
    args = parser.parse_args()
    if args.metadata is None:
        parser.error("provide a metadata CSV path or set CELLSCOPE_METADATA_CSV")
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
    try:
        summary = summarize_metadata(args.metadata)
    except (OSError, ValueError, csv.Error) as exc:
        LOGGER.error("Metadata audit failed: %s", exc)
        return 1
    LOGGER.info("Validated %d metadata wells", summary["wells"])
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0
