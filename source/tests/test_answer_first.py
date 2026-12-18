"""Answer-first layout (Dec 2026 redesign): start screen, hero card, bento tiles and the bottom action bar."""

import json
from datetime import date
from pathlib import Path

from sadabill import answer_first as af
from sadabill import ui_theme, widgets
from sadabill.checks import run_checks

GOLDEN = Path(__file__).parent / "golden"
APP = (Path(__file__).resolve().parents[1] / "app.py").read_text()


def _bill(bill_id):
    l1 = json.loads((GOLDEN / f"{bill_id}.json").read_text())
    checks = [r.to_dict() for r in run_checks(l1)]
    return l1, widgets.amount_due(l1, checks, [], today=date(2026, 10, 1))


def test_start_screen_promises_three_answers_in_few_words():
    html = af.start_hero()
    assert '<h1 class="sb-af-h1">' in html and "never stored" in html
    for label in ("How much", "By when", "Why"):
        assert label in html
    import re
    words = re.sub(r"<[^>]+>", " ", html).split()
    assert len(words) <= 25


def test_hero_leads_with_amount_due_date_and_late_price():
    l1, w = _bill("IESCO_0004")
    html = af.answer_card(w, widgets.key_facts(l1, w))
    assert "Pay by 8 Oct 2026" in html and "PKR 3,535" in html
    assert "Late: PKR 3,812" in html and 'lang="ur"' in html
    assert 'role="heading" aria-level="2"' in html


def test_credit_bill_says_nothing_to_pay_not_a_big_number():
    l1, w = _bill("KESC_0004")
    html = af.answer_card(w, widgets.key_facts(l1, w))
    assert "Nothing to pay" in html and "sb-af-covered" in html and "Late:" not in html


def test_bento_tiles_and_missing_units():
    l1, _ = _bill("IESCO_0004")
    usage = widgets.usage(l1, [])
    html = af.bento(usage, widgets.gauge(usage), widgets.money_split(l1))
    assert "Units used" in html and "Where it goes" in html and "% power" in html
    assert af.bento({"units": "Not shown"}, None, {"segments": []}).count("sb-af-tile") == 0


def test_bar_is_in_thumb_reach_and_wired():
    css = ui_theme.css()
    assert ".st-key-sb_bar {" in css and "position: fixed" in css
    assert 'ask_col.button("Ask"' in APP and "open_chat_if_asked(ext, key)" in APP
    assert 'with st.container(key="sb_bar")' in APP and 'on_click=new_bill' in APP
    assert "bill_story_ur(ext.level1, ext.history)" in APP


def test_reading_starts_on_upload_and_results_replace_start():
    assert "Explain Bill" not in APP and "st.tabs(" not in APP
    assert APP.index("results_screen(st.session_state") < APP.index("start_screen()\n")


def test_chat_panel_bubbles_and_wiring():
    me, bot = af.bubble("Why so high?", mine=True), af.bubble("آپ کا بل زیادہ ہے")
    assert "sb-bub-me" in me and "You asked" in me
    assert 'lang="ur" dir="rtl"' in bot and 'role="status"' in bot and "SadaBill answered" in bot
    assert "<script" not in af.bubble("<script>x</script>")
    assert '@st.dialog("Ask SadaBill"' in APP and 'st.session_state.pop(f"pending_{key}", None)' in APP


def test_answer_card_has_no_maths_check_label():
    l1, w = _bill("IESCO_0004")
    w["trust"] = {"text": "1 number to check", "ok": False, "items": []}
    html = af.answer_card(w, widgets.key_facts(l1, w))
    assert "to check" not in html and "Maths checked" not in html and "sb-checks" not in html
    assert '"Maths checks"' in APP
