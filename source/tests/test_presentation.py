from sadabill.presentation import nice_date, pkr


def test_nice_date():
    assert nice_date("2026-07-03") == "3 Jul 2026"
    assert nice_date("2026-06") == "Jun 2026"
    assert nice_date(None) == "Not shown"
    assert nice_date("13th July") == "13th July"


def test_pkr():
    assert pkr(1234.5) == "PKR 1,234.50"
    assert pkr(-91877.02) == "-PKR 91,877.02"
    assert pkr(None) == "Not shown"
