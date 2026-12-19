"""Run the app with the bill reader stubbed from the hand labels in tests/golden (no API key needed).

For UI checks and the accessibility audit only. Every upload shows the labelled values of one training bill.
    streamlit run tools/preview_stub.py -- KESC_0004     (bill id optional; default KESC_0004)
"""

from __future__ import annotations

import json
import os
import runpy
import sys
import time
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1]
os.chdir(SOURCE)  # so .streamlit/config.toml and relative paths load as in a normal run
sys.path.insert(0, str(SOURCE))

from sadabill import answer as answer_mod  # noqa: E402
from sadabill import extract as extract_mod  # noqa: E402
from sadabill.checks import run_checks  # noqa: E402

BILL_ID = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("SADABILL_STUB_BILL", "KESC_0004")
LEVEL1 = json.loads((SOURCE / "tests" / "golden" / f"{BILL_ID}.json").read_text(encoding="utf-8"))
# Illustrative history so the usage widget has something to draw (not from the bill).
HISTORY = [{"month": f"2025-{m:02d}" if m > 6 else f"2026-{m:02d}", "units": u}
           for m, u in zip([7, 8, 9, 10, 11, 12, 1, 2, 3, 4, 5], [780, 820, 760, 540, 400, 380, 390, 420, 520, 690, 840])]


def fake_extract(image, **_kwargs):
    time.sleep(float(os.environ.get("SADABILL_STUB_DELAY", "0")))  # e.g. 8 to see the reading card
    ext = extract_mod.Extraction(level1=dict(LEVEL1), history=HISTORY, other_facts=[], notes="",
                                 image_quality="good", raw={})
    ext.checks = [r.to_dict() for r in run_checks(ext.level1)]
    return ext


def fake_answer(ext, question, **_kwargs):
    return {"question": question, "answer": "Preview only: real answers need the API key. This box shows where "
            "the answer to your question appears.", "calculations": []}


extract_mod.extract_bill = fake_extract
answer_mod.answer_question = fake_answer
runpy.run_path(str(SOURCE / "app.py"), run_name="__main__")
