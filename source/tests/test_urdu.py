"""Urdu words for the three key facts, and the widgets that show them."""

import json

from sadabill import a11y, ui_theme, widgets
from sadabill.urdu import LABEL_AFTER, LABEL_DUE, LABEL_WITHIN, date_words, key_facts_ur, number_words


def test_number_words_use_hazar_lakh_crore():
    assert number_words(0) == "صفر"
    assert number_words(99) == "ننانوے"
    assert number_words(100) == "ایک سو"
    assert number_words(999) == "نو سو ننانوے"
    assert number_words(1000) == "ایک ہزار"
    assert number_words(45570) == "پینتالیس ہزار پانچ سو ستر"
    assert number_words(99999) == "ننانوے ہزار نو سو ننانوے"
    assert number_words(100000) == "ایک لاکھ"
    assert number_words(12345678) == "ایک کروڑ تئیس لاکھ پینتالیس ہزار چھ سو اٹھہتر"


def test_date_words():
    assert date_words("2026-07-13") == "تیرہ جولائی دو ہزار چھبیس"
    assert date_words("Jul 2026") is None and date_words("") is None


def test_key_facts_in_decision_order_and_skip_missing():
    text = key_facts_ur({"payable_within_due_date": 45570.25, "due_date": "2026-07-13",
                         "payable_after_due_date": 47850})
    assert text.index(LABEL_WITHIN) < text.index(LABEL_DUE) < text.index(LABEL_AFTER)
    assert "پینتالیس ہزار پانچ سو ستر روپے" in text and "سینتالیس ہزار آٹھ سو پچاس روپے" in text
    partial = key_facts_ur({"payable_within_due_date": None, "due_date": "2026-07-13", "payable_after_due_date": None})
    assert LABEL_WITHIN not in partial and LABEL_AFTER not in partial and LABEL_DUE in partial
    assert "واجب الادا نہیں" in key_facts_ur({"payable_within_due_date": 0, "payable_after_due_date": 0})


def test_amount_card_has_three_key_fact_widgets():
    l1 = {"payable_within_due_date": 45570, "payable_after_due_date": 47850, "due_date": "2026-07-13",
          "current_bill": 45570, "arrears": 0, "provider": "LESCO", "bill_month": "2026-06"}
    w = widgets.amount_due(l1, [], [])
    html = ui_theme.amount_card(w, facts=widgets.key_facts(l1, w))
    assert "sb-kf-due" in html and "sb-kf-after" in html and LABEL_WITHIN in html
    assert "PKR 47,850" in html and "+PKR 2,280 if paid late" not in html  # tiles use plain spaces
    assert "+PKR 2,280 if paid late" in html and "sb-w1-due" not in html


def test_listen_buttons_check_for_an_urdu_voice():
    html = a11y.listen_buttons_html("Amount due: rupees 9,000.", key_facts_ur({"due_date": "2026-07-13"}))
    assert "startsWith('ur')" in html and json.dumps(a11y.NO_URDU_VOICE) in html
    assert 'aria-label="Listen in Urdu' in html and "frameElement" in html


def test_critique_fixes():
    from pathlib import Path
    app = (Path(__file__).resolve().parents[1] / "app.py").read_text()
    assert "receipt_long" not in app and "sb-top-compact" in ui_theme.hero_compact(compact=True)
    assert "sb-top-compact" not in ui_theme.hero_compact()
    # Answer-first redesign: reading starts on upload (no Explain Bill step); Ask is a visible section with the
    # part chips inside it; photo tips sit beside the upload button.
    assert 'st.button("Explain Bill"' not in app and 'st.popover("Photo tips"' in app
    assert app.index('st.subheader("Ask a question", anchor="sb-ask")') < app.index('key=f"sb_parts_{key}"')
    css = ui_theme.css()
    assert "lime = money, forest = usage, amber = cost of paying late" in css
