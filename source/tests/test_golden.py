"""The hand-labelled training bills must pass the hard checks, and KESC_0008 must reproduce the sample answers."""

import json
from pathlib import Path

import pytest

from sadabill.checks import hard_failures, run_checks
from sadabill.facts import compute_facts
from sadabill.schema import LEVEL1_FIELDS, validate_level1

GOLDEN = Path(__file__).parent / "golden"
BILLS = sorted(p.stem for p in GOLDEN.glob("*.json"))

KESC_0008_HISTORY = [
    ("2025-04", 141), ("2025-05", 138), ("2025-06", 197), ("2025-07", 239), ("2025-08", 203), ("2025-09", 176),
    ("2025-10", 173), ("2025-11", 187), ("2025-12", 124), ("2026-01", 96), ("2026-02", 88), ("2026-03", 115),
    ("2026-04", 151),
]


def load(bill_id):
    return json.loads((GOLDEN / f"{bill_id}.json").read_text())


@pytest.mark.parametrize("bill_id", BILLS)
def test_golden_is_valid_and_consistent(bill_id):
    l1 = load(bill_id)
    assert list(l1) == LEVEL1_FIELDS
    assert validate_level1(l1) == []
    assert [r.message for r in hard_failures(run_checks(l1))] == []


def test_kesc_0008_sample_answers():
    history = [{"month": m, "month_printed": m, "units": u, "bill_amount": None, "payment": None}
               for m, u in KESC_0008_HISTORY]
    f = compute_facts(load("KESC_0008"), history)
    assert f["money"]["taxes_total_used"] == 569.62
    assert f["money"]["taxes_pct_of_current_bill"] == 16.61
    h = f["history"]
    assert h["history_table_includes_current_month"] is True
    assert h["months_listed"] == 12
    assert h["months_above_thresholds"]["above_200"]["months"] == ["July 2025 (239)", "August 2025 (203)"]
    assert h["vs_same_month_last_year"]["units"] == 141
