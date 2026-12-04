from sadabill import extract as extract_mod
from sadabill.checks import hard_failures, run_checks
from sadabill.imaging import prepare_image
from sadabill.schema import build_level1
from tests.test_extract import _fake_response, _png, settings  # noqa: F401  (fixture)
from tests.test_schema import _raw


def _good_raw(**overrides):
    raw = _raw(
        charges=[
            {"label": "Energy", "section": "Charges", "type": "energy", "printed_amount": "2,860.62"},
        ],
        total_charges="2,860.62",
        total_taxes="540.21",
        current_bill="3,400.83",
        arrears="0",
        payable_within_due_date="3,401",
        payable_after_due_date=["3,600"],
        due_date={"printed": "05-Apr-26", "iso": "2026-04-05"},
    )
    raw.update(overrides)
    return raw


def test_all_checks_pass_on_consistent_bill():
    results = run_checks(build_level1(_good_raw()))
    assert [r.name for r in results if not r.ok] == []
    assert {r.name for r in results} >= {"readings_match_units", "charges_add_up", "taxes_add_up"}


def test_reading_mismatch_is_hard_failure():
    results = run_checks(build_level1(_good_raw(units_consumed="200")))
    assert [r.name for r in hard_failures(results)] == ["readings_match_units"]


def test_meter_multiplier_is_accepted():
    results = run_checks(build_level1(_good_raw(units_consumed="302")))  # diff 151 x 2
    assert not hard_failures(results)


def test_retry_used_when_it_fixes_the_bill(settings, monkeypatch):  # noqa: F811
    responses = [_fake_response(_good_raw(units_consumed="200")), _fake_response(_good_raw())]
    purposes = []

    def fake_call(**kwargs):
        purposes.append(kwargs["purpose"])
        return responses.pop(0)

    monkeypatch.setattr(extract_mod, "call_model", fake_call)
    result = extract_mod.extract_bill(prepare_image(_png()), settings=settings)
    assert purposes == ["extract", "extract_retry"]
    assert result.level1["units_consumed"] == 151
    assert result.attempts == 2
    assert result.flagged == []


def test_still_wrong_after_retry_is_flagged_not_fixed(settings, monkeypatch):  # noqa: F811
    monkeypatch.setattr(extract_mod, "call_model", lambda **k: _fake_response(_good_raw(units_consumed="200")))
    result = extract_mod.extract_bill(prepare_image(_png()), settings=settings)
    assert result.level1["units_consumed"] == 200  # kept as printed/read, not recalculated
    assert [c["name"] for c in result.flagged] == ["readings_match_units"]


def test_credit_covering_bill_is_not_flagged():
    # KESC_0004 pattern: net-metering credit exceeds the bill, so "Amount Due" is printed as 0.
    results = run_checks(build_level1(_good_raw(arrears="91,877.02CR", payable_within_due_date="0")))
    check = next(r for r in results if r.name == "payable_matches_bill_plus_arrears")
    assert check.ok
