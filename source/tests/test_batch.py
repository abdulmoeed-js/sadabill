import csv
import json

from sadabill import batch as batch_mod
from sadabill.extract import Extraction
from sadabill.schema import LEVEL1_FIELDS
from sadabill.validate import validate_outputs
from tests.test_extract import _png, settings  # noqa: F401  (fixture)
from tests.test_facts import HISTORY, LEVEL1


def _templates(tmp_path):
    tdir = tmp_path / "csv"
    tdir.mkdir()
    with (tdir / "level1.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["bill_id", "json"])
        w.writerows([["KESC_0002", ""], ["LESCO_0001", ""]])
    with (tdir / "level2.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["bill_id", "question_id", "question", "answer"])
        for b in ("KESC_0002", "LESCO_0001"):
            w.writerow([b, "Q1", "How much of my bill is taxes, in PKR?", ""])
            w.writerow([b, "Q2", 'What is "units consumed"?', ""])
    bills = tmp_path / "bills"
    bills.mkdir()
    (bills / "KESC_0002.png").write_bytes(_png())  # LESCO_0001 image is missing on purpose
    return tdir, bills


def test_batch_writes_valid_csvs(tmp_path, settings, monkeypatch):  # noqa: F811
    tdir, bills = _templates(tmp_path)
    ext = Extraction(level1=LEVEL1, history=HISTORY, other_facts=[], notes="", image_quality="good", raw={})
    monkeypatch.setattr(batch_mod, "extract_bill", lambda *a, **k: ext)
    monkeypatch.setattr(batch_mod, "answer_question", lambda e, q, **k: {"answer": f"Answer to: {q}\nline2"})

    out = tmp_path / "out"
    result = batch_mod.run_batch(bills, tdir, out, settings=settings)
    assert result.bills == 2 and result.questions == 4
    assert any("LESCO_0001" in e for e in result.errors)  # missing image reported, not hidden

    rows = list(csv.DictReader((out / "level1.csv").open(encoding="utf-8")))
    assert [r["bill_id"] for r in rows] == ["KESC_0002", "LESCO_0001"]
    assert list(json.loads(rows[0]["json"]).keys()) == LEVEL1_FIELDS
    assert json.loads(rows[1]["json"])["provider"] is None  # all-null JSON for the unreadable bill
    raw = (out / "level1.csv").read_text(encoding="utf-8")
    assert '""provider"":""KE""' in raw  # quotes doubled inside the cell

    l2 = list(csv.DictReader((out / "level2.csv").open(encoding="utf-8")))
    assert l2[1]["question"] == 'What is "units consumed"?'
    assert all(r["answer"] and "\n" not in r["answer"] for r in l2)
    assert validate_outputs(out, tdir, expected_l1=2, expected_l2=4) == []
