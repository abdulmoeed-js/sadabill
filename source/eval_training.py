"""Run extraction on the training bills and compare every Level 1 field with the hand labels.

Usage (from source/):  python eval_training.py [--bills ../data/train/bills] [--no-cache]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from sadabill.config import REPO_DIR, ConfigError
from sadabill.extract import extract_bill
from sadabill.imaging import find_bill_image, load_image_file
from sadabill.llm import ModelError
from sadabill.schema import LEVEL1_FIELDS

GOLDEN = Path(__file__).parent / "tests" / "golden"


def _norm_lines(lines):
    return sorted((l["type"], round(float(l["amount"]), 2)) for l in lines or [])


def _same(field, a, b) -> bool:
    if field in ("charges", "taxes"):
        return _norm_lines(a) == _norm_lines(b)
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) < 0.005
    return a == b


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bills", type=Path, default=REPO_DIR / "data" / "train" / "bills")
    ap.add_argument("--no-cache", action="store_true")
    args = ap.parse_args()
    total = correct = 0
    for gold_path in sorted(GOLDEN.glob("*.json")):
        bill_id = gold_path.stem
        gold = json.loads(gold_path.read_text())
        image_path = find_bill_image(args.bills, bill_id)
        if not image_path:
            print(f"{bill_id}: image not found, skipped")
            continue
        try:
            ext = extract_bill(load_image_file(image_path), bill_id=bill_id, use_cache=not args.no_cache)
        except (ConfigError, ModelError) as exc:
            print(f"{bill_id}: {exc}")
            return 2
        misses = [f for f in LEVEL1_FIELDS if not _same(f, ext.level1[f], gold[f])]
        total += len(LEVEL1_FIELDS)
        correct += len(LEVEL1_FIELDS) - len(misses)
        flags = f" | flagged: {[c['name'] for c in ext.flagged]}" if ext.flagged else ""
        print(f"{bill_id}: {len(LEVEL1_FIELDS) - len(misses)}/{len(LEVEL1_FIELDS)} fields match "
              f"(attempts {ext.attempts}){flags}")
        for f in misses:
            print(f"    {f}: got {json.dumps(ext.level1[f])}  expected {json.dumps(gold[f])}")
        print(f"    history months read: {len(ext.history)}")
    if total:
        print(f"\nOverall: {correct}/{total} fields ({100 * correct / total:.1f}%)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
