#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
python -m ruff check .
python scripts/sync_notebook.py --check
python -m pytest -q
cellscope-audit tests/fixtures/synthetic_metadata.csv
