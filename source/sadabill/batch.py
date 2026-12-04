"""Batch mode: run every bill in a folder and write level1.csv and level2.csv from the templates.

Used by both the CLI (run_batch.py) and the app's "Generate results" button: same code path.
"""

from __future__ import annotations

import csv
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from .answer import answer_question
from .config import ConfigError, Settings, get_settings
from .extract import Extraction, NotABillError, extract_bill
from .imaging import ImageError, find_bill_image, load_image_file
from .llm import ModelError
from .schema import empty_level1

ProgressFn = Callable[[int, int, str], None]

UNREADABLE_ANSWER = (
    "The bill image could not be read, so this question can't be answered from it. "
    "No values are guessed."
)


@dataclass
class BatchResult:
    level1_path: Path
    level2_path: Path
    bills: int = 0
    questions: int = 0
    errors: list[str] = field(default_factory=list)
    flagged: dict[str, list[str]] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not self.errors


def read_template(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    if not path.exists():
        raise FileNotFoundError(f"Template not found: {path}")
    with path.open(newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        return list(reader.fieldnames or []), list(reader)


def write_csv(path: Path, columns: list[str], rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=columns, quoting=csv.QUOTE_MINIMAL)
        writer.writeheader()
        writer.writerows(rows)


def level1_json(level1: dict) -> str:
    """One-line JSON; the csv module doubles the quotes inside the cell."""
    return json.dumps(level1, ensure_ascii=False, separators=(",", ":"))


def run_batch(
    bills_dir: Path,
    templates_dir: Path,
    out_dir: Path,
    *,
    settings: Settings | None = None,
    progress: ProgressFn | None = None,
    use_cache: bool = True,
    workers: int = 4,
) -> BatchResult:
    settings = settings or get_settings()
    settings.require_api_key()
    progress = progress or (lambda done, total, msg: None)

    l1_cols, l1_rows = read_template(templates_dir / "level1.csv")
    l2_cols, l2_rows = read_template(templates_dir / "level2.csv")
    for needed, cols, name in ((["bill_id", "json"], l1_cols, "level1.csv"),
                               (["bill_id", "question_id", "question", "answer"], l2_cols, "level2.csv")):
        missing = [c for c in needed if c not in cols]
        if missing:
            raise ValueError(f"{name} template is missing columns: {', '.join(missing)}")

    result = BatchResult(out_dir / "level1.csv", out_dir / "level2.csv")
    bill_ids = list(dict.fromkeys([r["bill_id"] for r in l1_rows] + [r["bill_id"] for r in l2_rows]))
    total_steps = len(bill_ids) + len(l2_rows)
    done = 0

    # 1) Level 1: extract every bill
    extractions: dict[str, Extraction | None] = {}

    def do_extract(bill_id: str) -> tuple[str, Extraction | None, str | None]:
        path = find_bill_image(bills_dir, bill_id)
        if path is None:
            return bill_id, None, f"{bill_id}: image not found in {bills_dir}"
        try:
            return bill_id, extract_bill(load_image_file(path), bill_id=bill_id, settings=settings,
                                         use_cache=use_cache), None
        except (ImageError, NotABillError, ModelError) as exc:
            return bill_id, None, f"{bill_id}: {exc}"

    with ThreadPoolExecutor(max_workers=workers) as pool:
        for fut in as_completed([pool.submit(do_extract, b) for b in bill_ids]):
            bill_id, extraction, error = fut.result()
            extractions[bill_id] = extraction
            if error:
                result.errors.append(error)
            elif extraction and extraction.flagged:
                result.flagged[bill_id] = [c["message"] for c in extraction.flagged]
            done += 1
            progress(done, total_steps, f"Read {bill_id}")

    out_l1 = []
    for row in l1_rows:
        ext = extractions.get(row["bill_id"])
        out_l1.append({**row, "json": level1_json(ext.level1 if ext else empty_level1())})
    write_csv(result.level1_path, l1_cols, out_l1)
    result.bills = len(out_l1)

    # 2) Level 2: answer every question
    answers: dict[int, str] = {}

    def do_answer(idx: int, row: dict[str, str]) -> tuple[int, str, str | None]:
        ext = extractions.get(row["bill_id"])
        if ext is None:
            return idx, UNREADABLE_ANSWER, None
        try:
            out = answer_question(ext, row["question"], bill_id=row["bill_id"], settings=settings,
                                  use_cache=use_cache)
            return idx, out["answer"], None
        except (ModelError, ValueError) as exc:
            return idx, "", f"{row['bill_id']} {row.get('question_id', '')}: {exc}"

    with ThreadPoolExecutor(max_workers=workers + 2) as pool:
        futures = [pool.submit(do_answer, i, r) for i, r in enumerate(l2_rows)]
        for fut in as_completed(futures):
            idx, text, error = fut.result()
            if error:
                result.errors.append(error)
                text = "This answer could not be generated because the model call failed. Re-run the batch to retry."
            answers[idx] = " ".join(text.split())  # one line per cell
            done += 1
            progress(done, total_steps, f"Answered {l2_rows[idx]['bill_id']} {l2_rows[idx].get('question_id', '')}")

    out_l2 = [{**row, "answer": answers[i]} for i, row in enumerate(l2_rows)]
    write_csv(result.level2_path, l2_cols, out_l2)
    result.questions = len(out_l2)
    return result


__all__ = ["run_batch", "BatchResult", "ConfigError"]
