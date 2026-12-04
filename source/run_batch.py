"""Generate output/level1.csv and output/level2.csv for a folder of bills.

Usage (from the source/ folder):
    python run_batch.py
    python run_batch.py --bills ../data/test/bills --templates ../data/test/csv --out ../output
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from sadabill.batch import run_batch
from sadabill.config import REPO_DIR, ConfigError
from sadabill.validate import validate_outputs


def main() -> int:
    parser = argparse.ArgumentParser(description="SadaBill batch: bills folder -> level1.csv + level2.csv")
    parser.add_argument("--bills", type=Path, default=REPO_DIR / "data" / "test" / "bills",
                        help="folder with bill images named <bill_id>.png/.jpg")
    parser.add_argument("--templates", type=Path, default=REPO_DIR / "data" / "test" / "csv",
                        help="folder with the level1.csv and level2.csv templates")
    parser.add_argument("--out", type=Path, default=REPO_DIR / "output", help="where to write the results")
    parser.add_argument("--no-cache", action="store_true", help="ignore cached model results and call the API again")
    parser.add_argument("--workers", type=int, default=4, help="parallel model calls")
    args = parser.parse_args()

    def progress(done: int, total: int, msg: str) -> None:
        print(f"[{done:>3}/{total}] {msg}", flush=True)

    try:
        result = run_batch(args.bills, args.templates, args.out, progress=progress,
                           use_cache=not args.no_cache, workers=args.workers)
    except (ConfigError, FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    print(f"\nWrote {result.level1_path} ({result.bills} rows) and {result.level2_path} ({result.questions} rows)")
    for bill_id, messages in sorted(result.flagged.items()):
        print(f"Flagged {bill_id}: " + "; ".join(messages))
    problems = validate_outputs(args.out, args.templates, expected_l1=None, expected_l2=None)
    for p in problems:
        print(f"Format problem: {p}", file=sys.stderr)
    for e in result.errors:
        print(f"Error: {e}", file=sys.stderr)
    if result.errors or problems:
        print("Finished with problems (see above). Re-run to retry failed calls; cached results are reused.",
              file=sys.stderr)
        return 1
    print("All rows filled; format checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
