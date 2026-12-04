"""Format checks for the generated CSVs (section 8.2 of the challenge guide)."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from .pii import find_pii
from .schema import LEVEL1_FIELDS, validate_level1


def _read(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open(newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        return list(reader.fieldnames or []), list(reader)


def validate_outputs(out_dir: Path, templates_dir: Path | None = None,
                     expected_l1: int | None = 10, expected_l2: int | None = 120) -> list[str]:
    problems: list[str] = []
    l1_path, l2_path = out_dir / "level1.csv", out_dir / "level2.csv"
    for p in (l1_path, l2_path):
        if not p.exists():
            problems.append(f"missing {p}")
    if problems:
        return problems

    l1_cols, l1 = _read(l1_path)
    l2_cols, l2 = _read(l2_path)
    if expected_l1 is not None and len(l1) != expected_l1:
        problems.append(f"level1.csv has {len(l1)} rows, expected {expected_l1}")
    if expected_l2 is not None and len(l2) != expected_l2:
        problems.append(f"level2.csv has {len(l2)} rows, expected {expected_l2}")

    if templates_dir:
        t1_cols, t1 = _read(templates_dir / "level1.csv")
        t2_cols, t2 = _read(templates_dir / "level2.csv")
        if l1_cols != t1_cols or l2_cols != t2_cols:
            problems.append("column names differ from the templates")
        if [r["bill_id"] for r in l1] != [r["bill_id"] for r in t1]:
            problems.append("level1.csv bill_id order differs from the template")
        keys = ("bill_id", "question_id", "question")
        if [tuple(r[k] for k in keys) for r in l2] != [tuple(r[k] for k in keys) for r in t2]:
            problems.append("level2.csv bill_id/question_id/question differ from the template")

    for row in l1:
        cell = row.get("json", "")
        if not cell.strip():
            problems.append(f"{row['bill_id']}: empty json cell")
            continue
        if "\n" in cell:
            problems.append(f"{row['bill_id']}: json is not on one line")
        try:
            obj = json.loads(cell)
        except json.JSONDecodeError:
            problems.append(f"{row['bill_id']}: json does not parse")
            continue
        if list(obj.keys()) != LEVEL1_FIELDS:
            problems.append(f"{row['bill_id']}: json fields missing or out of order")
        problems.extend(f"{row['bill_id']}: {p}" for p in validate_level1(obj))
        if find_pii(cell):
            problems.append(f"{row['bill_id']}: possible personal identifier in json")

    for row in l2:
        answer = row.get("answer", "")
        if not answer.strip():
            problems.append(f"{row['bill_id']} {row['question_id']}: empty answer")
        hits = find_pii(answer)
        if hits:
            problems.append(f"{row['bill_id']} {row['question_id']}: possible personal identifier {hits[0]!r}")
    return problems
