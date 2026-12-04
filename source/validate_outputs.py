"""Check the generated CSVs: row counts, order, no empty cells, JSON parses, all fields, no PII patterns.

Usage (from the source/ folder):
    python validate_outputs.py --out ../output --templates ../data/test/csv
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from sadabill.config import REPO_DIR
from sadabill.validate import validate_outputs

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=REPO_DIR / "output")
    parser.add_argument("--templates", type=Path, default=REPO_DIR / "data" / "test" / "csv")
    args = parser.parse_args()
    templates = args.templates if (args.templates / "level1.csv").exists() else None
    problems = validate_outputs(args.out, templates)
    for p in problems:
        print(p)
    print("OK: both CSVs pass the format checks." if not problems else f"{len(problems)} problem(s) found.")
    sys.exit(1 if problems else 0)
