from sadabill.explain import EXPLANATIONS, explain
from sadabill.facts import CHARGE_LABELS, TAX_LABELS


def test_every_line_type_has_english_and_urdu():
    for line_type in list(CHARGE_LABELS) + list(TAX_LABELS):
        assert line_type in EXPLANATIONS, line_type
        ur_label, en, ur = EXPLANATIONS[line_type]
        assert ur_label and en and ur
        assert any("؀" <= ch <= "ۿ" for ch in ur + ur_label)  # Arabic-script Urdu text


def test_credit_note_and_unknown_type():
    assert "credit" in explain("fpa", -120.5)["en"]
    assert "credit" not in explain("fpa", 120.5)["en"]
    assert explain("something_new") == explain("other")
