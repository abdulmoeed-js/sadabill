"""SadaBill Streamlit app: upload a bill, see its details, ask questions, generate the CSVs.

Run from the source/ folder:  streamlit run app.py
Uses the same extraction, facts and answering code as the batch command.
"""

from __future__ import annotations

import json
from contextlib import nullcontext
from html import escape
from pathlib import Path

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from sadabill.answer import answer_question
from sadabill.batch import run_batch
from sadabill.config import REPO_DIR, ConfigError, get_settings
from sadabill.extract import Extraction, NotABillError, extract_bill
from sadabill.compare import compare_bills, summary_sentence
from sadabill import a11y, analytics, deploy, share
from sadabill.explain import explain_short, row_speech
from sadabill.facts import CHARGE_LABELS, TAX_LABELS
from sadabill.imaging import IMAGE_SUFFIXES, ImageError, prepare_image
from sadabill.llm import ModelError
from sadabill import ui_theme as ui
from sadabill import widgets
from sadabill import answer_first as af
from sadabill.ui_theme import css
from sadabill.upload import bill_upload
from sadabill.urdu import bill_story_ur, is_urdu_script, speakable_ur
from sadabill.speech import providers as voice
from sadabill.speech import st_widgets as speech_ui
from sadabill.speech.html import say_button
from sadabill.validate import validate_outputs
from sadabill.presentation import nice_date, pkr

st.set_page_config(page_title="SadaBill: electricity bill decoder", page_icon="🧾", layout="wide")
st.markdown(css(), unsafe_allow_html=True)
try:
    deploy.load_secrets_into_env(st.secrets)
except Exception:  # noqa: BLE001 - no secrets file when running locally
    pass
PUBLIC = deploy.public_mode()

FRIENDLY_ERRORS = (ImageError, NotABillError, ModelError, ConfigError)


def show(value) -> str:
    return "Not shown" if value is None else str(value)


# ---------- settings (no sidebar: display, privacy and setup live in a small panel at the foot of the page) ----------
settings = None
settings_error = None
try:
    settings = get_settings()
except ConfigError as exc:
    settings_error = str(exc)
has_key = bool(settings and settings.has_api_key)

if st.session_state.get("large_text"):
    st.markdown(a11y.larger_text_css(), unsafe_allow_html=True)



def setup_notice() -> None:
    if settings_error:
        st.error(settings_error)
    elif not has_key:
        st.warning("The bill reader isn't set up on this server yet." if PUBLIC else
                   "No Anthropic key: copy `source/.env.example` to `source/.env`, set `ANTHROPIC_API_KEY`, then "
                   "restart.")


def settings_panel() -> None:
    """Footer: one plain trust line, and a folded panel with larger text, privacy, setup and accessibility."""
    with st.container(key="sb_settings"), st.expander("Display settings, privacy & about"):
        st.markdown(ui.footer_note(), unsafe_allow_html=True)
        st.toggle("Larger text", key="large_text", help="Makes all text and buttons about 20% bigger.")
        rows = [ui.row("shield", "What we never read", "Names, addresses, CNIC, account, reference, consumer and "
                       "meter numbers"),
                ui.row("upload", "Where your image goes", "Sent to the Anthropic API for reading; not stored by "
                       "this app"),
                ui.row("info", "Independent", "Not affiliated with K-Electric, LESCO or IESCO. For disputes, "
                       "contact your utility or NEPRA")]
        if settings and not PUBLIC:
            rows.append(ui.row("cpu", "Models", f"Reads with {settings.extraction_model}; answers with "
                               f"{settings.answer_model}. All maths in Python."))
        st.markdown(ui.rows(rows), unsafe_allow_html=True)
        st.markdown("**Accessibility**")
        st.write(a11y.ACCESSIBILITY_NOTE)


def read_bill(image):
    """Extract a bill, counting it against the public per-visit cap when hosted."""
    deploy.check_budget(st.session_state, "reads")
    return extract_bill(image, settings=settings)


# One job per screen: start (snap a bill) -> results. Compare and Batch are side trips with a way back.
MODE = st.session_state.get("sb_mode", "read")
if PUBLIC and MODE == "batch":
    MODE = "read"


def go(mode: str) -> None:
    st.session_state["sb_mode"] = mode
    if mode == "compare":
        analytics.queue(st.session_state, "compare")


def new_bill() -> None:
    """Back to the start screen with an empty uploader (a fresh key, so the old photo's chip is gone)."""
    st.session_state.pop("sb_current", None)
    st.session_state["sb_nonce"] = st.session_state.get("sb_nonce", 0) + 1
    st.session_state["sb_mode"] = "read"


def back_bar(title: str) -> None:
    with st.container(key="sb_head"):  # same header row as the results screen
        st.markdown(af.brand_bar() + f'<h1 class="sb-sr-only">{escape(title)}</h1>', unsafe_allow_html=True)
        st.button("Back", key=f"sb_back_{title}", icon=":material/arrow_back:", on_click=go, args=("read",))


# ---------- decode tab ----------
def _sample_bills() -> list[Path]:
    folder = REPO_DIR / "data" / "train" / "bills"
    return sorted(p for p in folder.glob("*") if p.suffix.lower() in IMAGE_SUFFIXES) if folder.exists() else []


CHARGE_ICONS = {"energy": "bolt", "fixed": "calendar", "fpa": "scale", "quarterly_adjustment": "scale",
                "surcharge": "percent", "meter_rent": "gauge", "subsidy": "sparkle"}


def _meter_lines(lines: list[dict], labels: dict, icons: dict, default_icon: str) -> list[dict]:
    out = []
    for line in lines:
        amount = line["amount"]
        short = explain_short(line["type"], amount)
        out.append({"icon": icons.get(line["type"], default_icon), "label": labels.get(line["type"], line["type"]),
                    "amount": amount, "amount_text": pkr(amount), "en": short["en"], "ur": short["ur"],
                    "say_html": _row_listen(line["type"], labels.get(line["type"]), (amount or 0) < 0)})
    return out


def _row_listen(line_type: str, label: str | None, credit: bool) -> str:
    """L3: a listen button per row, in each language (CSS shows the one that matches the language switch).

    Plays a ready-made clip when one ships (speech/clips), else the phone's voice reads the same words."""
    ur = say_button(speakable_ur(row_speech(line_type, "ur-PK", credit)), "ur-PK", "سنیں",
                    src=voice.clip_url(line_type, "ur-PK", credit), css_class="sb-mr-ur")
    en = say_button(row_speech(line_type, "en-PK", credit, label), "en-PK", "Listen",
                    src=voice.clip_url(line_type, "en-PK", credit), css_class="sb-mr-en")
    return en + ur


def render_details(ext: Extraction, key: str | None = None) -> None:
    """Answer first: what to pay and by when, two bento tiles, then the bridge chart (beside them on desktop)."""
    l1 = ext.level1
    amount, usage = widgets.amount_due(l1, ext.checks, ext.flagged), widgets.usage(l1, ext.history)
    summary = a11y.spoken_summary(amount, usage)
    if key and not st.session_state.get(f"announced_{key}"):
        # Say the result once to screen readers, without moving focus; later reruns stay quiet.
        st.session_state[f"announced_{key}"] = True
        st.markdown(a11y.announce_html("Bill read. " + summary + " Details follow."), unsafe_allow_html=True)
    if ext.image_quality == "poor":
        st.warning("The photo is hard to read in places. Anything that couldn't be read says 'Not shown'.")
    speech_ui.enable_say_buttons()
    left, right = st.columns([5, 6], gap="large")
    with left:
        listen_en = say_button(summary, "en-PK", "Listen")
        st.markdown(af.answer_card(amount, widgets.key_facts(l1, amount), listen_en), unsafe_allow_html=True)
        if key:  # pick 4: pass the answer on, the way bills travel in families (no personal data in it)
            st.container(key="sb_share").link_button("Send to family · فیملی کو بھیجیں", share.whatsapp_link(share.family_message(l1, ext.history)),
                           icon=":material/share:", width="stretch", help="Opens WhatsApp with a short summary. "
                           "It has no name, address or reference number.")
        st.markdown(af.bento(usage, widgets.gauge(usage), widgets.money_split(l1)), unsafe_allow_html=True)
    with right:
        st.markdown(ui.bridge_card(widgets.bridge(l1)), unsafe_allow_html=True)
        if key:
            render_qa(ext, key)


def action_bar(ext: Extraction, key: str) -> None:
    """Fixed to the bottom of the screen, in thumb reach: the whole bill in Urdu, Ask, New bill.

    L2 + L1: the Urdu story plays in the server voice when one is set up, else the phone's."""
    story = bill_story_ur(ext.level1, ext.history)
    with st.spinner("Preparing the Urdu voice...") if voice.server_voice_on() else nullcontext():
        clip = voice.speak(story, "ur-PK")
    with st.container(key="sb_bar"):
        listen_col, ask_col, new_col = st.columns(3)
        listen_col.markdown(say_button(story, "ur-PK", "سنیں", src=clip.data_url if clip else None),
                            unsafe_allow_html=True)
        ask_col.button("Ask", key="sb_ask_bar", icon=":material/mic:",
                       on_click=lambda: st.session_state.update({f"sb_chat_open_{key}": True}))
        new_col.button("New bill", key="sb_new", icon=":material/add:", on_click=new_bill)


def render_full_details(ext: Extraction, photo_html: str | None = None) -> None:
    """Every line, reading and date on the bill, plus the photo. Folded by default so the first view stays short."""
    l1 = ext.level1
    usage_w = widgets.usage(l1, ext.history)
    with st.expander("All charges, readings and the bill photo", icon=":material/list_alt:"):
        month = nice_date(l1["bill_month"]) if l1["bill_month"] else None
        summary = " · ".join(str(v) for v in (l1["provider"], l1["tariff"], month) if v) or "Your bill"
        if l1["sanctioned_load_kw"] is not None:
            summary += f" · {l1['sanctioned_load_kw']} kW load"
        st.caption(summary)
        speech_ui.enable_say_buttons()
        st.markdown(ui.lang_toggle(), unsafe_allow_html=True)
        charges = _meter_lines(l1["charges"], CHARGE_LABELS, CHARGE_ICONS, "receipt")
        taxes = _meter_lines(l1["taxes"], TAX_LABELS, {}, "percent")
        biggest = max([abs(x["amount"] or 0) for x in charges + taxes] or [0])
        st.markdown(ui.section_label("Charges", f"Total {pkr(l1['total_charges'])}") + "<p class='sb-muted'>Tap a "
                    "line to see what it is.</p>", unsafe_allow_html=True)
        if charges:
            st.markdown(ui.meter_rows(charges, biggest), unsafe_allow_html=True)
        else:
            st.caption("No separate charge lines were printed or readable.")
        st.markdown(ui.section_label("Taxes and duties", f"Total {pkr(l1['total_taxes'])}"), unsafe_allow_html=True)
        if taxes:
            st.markdown(ui.meter_rows(taxes, biggest, kind="tax"), unsafe_allow_html=True)
        else:
            st.caption("No separate tax lines were printed or readable.")
        if usage_w and usage_w["bars"]:
            st.markdown(ui.section_label("Last 12 months") + ui.usage_card(usage_w), unsafe_allow_html=True)
        st.markdown(ui.section_label("Totals"), unsafe_allow_html=True)
        st.markdown(ui.rows([
            ui.row("receipt", "This month's bill", value=pkr(l1["current_bill"])),
            ui.row("clock", "Arrears or credit carried over", value=pkr(l1["arrears"])),
            ui.row("check", "Payable within due date", value=pkr(l1["payable_within_due_date"])),
            ui.row("alert", "Payable after due date", value=pkr(l1["payable_after_due_date"])),
        ]), unsafe_allow_html=True)
        st.markdown(ui.section_label("Meter and dates"), unsafe_allow_html=True)
        st.markdown(ui.rows([
            ui.row("arrow_down", "Previous reading", value=show(l1["previous_reading"])),
            ui.row("arrow_up", "Current reading", value=show(l1["current_reading"])),
            ui.row("gauge", "Meter read on", value=nice_date(l1.get("reading_date"))),
            ui.row("calendar", "Bill issued on", value=nice_date(l1.get("issue_date"))),
        ]), unsafe_allow_html=True)
        st.markdown(ui.section_label("Your bill in Urdu") + '<p class="sb-af-story" lang="ur" dir="rtl">'
                    + escape(bill_story_ur(l1, ext.history)) + "</p>", unsafe_allow_html=True)
        checks = widgets.check_list(ext.checks)
        if checks:  # the maths checks live here, not as a label on the answer card
            st.markdown(ui.section_label("Maths checks") + ui.rows([
                ui.row("check" if c["ok"] else "alert", c["label"],
                       None if c["ok"] else "Check this against the paper bill") for c in checks]),
                unsafe_allow_html=True)
        if photo_html:
            st.markdown(ui.section_label("Bill photo") + photo_html, unsafe_allow_html=True)
        if ext.notes:
            st.caption(f"Reader's notes: {ext.notes}")


def _ask_from_chip(key: str, widget: str, questions: dict) -> None:
    """A tapped chip (inline or in the chat) becomes the next question, and the chat opens to answer it."""
    picked = st.session_state.get(widget)
    if picked:
        st.session_state[f"pending_{key}"] = questions[picked]
        st.session_state[f"sb_chat_open_{key}"] = True
        st.session_state[widget] = None  # so the same chip can be tapped again later


def _send_typed(key: str) -> None:
    typed = st.session_state.get(f"question_{key}", "").strip()
    if typed:
        st.session_state[f"pending_{key}"] = typed
        st.session_state[f"question_{key}"] = ""


def _chat_turn(turn: dict) -> None:
    """One question and its answer as chat bubbles, with a listen button in the answer's own language."""
    result = turn
    st.markdown(af.bubble(result["question"], mine=True), unsafe_allow_html=True)
    st.markdown(af.bubble(result["answer"]), unsafe_allow_html=True)
    if is_urdu_script(result["answer"]):  # S2 answers in Urdu script are read by an Urdu voice, numbers worded
        spoken = speakable_ur(result["answer"])
        with st.spinner("Preparing the Urdu voice...") if voice.server_voice_on() else nullcontext():
            clip = voice.speak(spoken, "ur-PK")
        components.html(a11y.read_aloud_html(result["answer"], "ur-PK", "جواب سنیں", speak_text=spoken,
                                             audio_src=clip.data_url if clip else None), height=52)
    else:
        components.html(a11y.read_aloud_html(result["answer"], label="Read the answer aloud"), height=52)
    if result.get("calculations"):
        with st.expander("How this was calculated"):
            for c in result["calculations"]:
                st.markdown(f"- {c.get('purpose') or 'Calculation'}: `{c['expression']}` → {c['result']}")


@st.dialog("Ask SadaBill", width="medium", icon=":material/forum:")
def chat_panel(ext: Extraction, key: str) -> None:
    """Direction B's chat, opened from the bar or a chip: answers as bubbles, chips, the mic and a text box.

    Runs as a fragment, so asking only redraws the panel and the panel stays open."""
    history = st.session_state.setdefault(f"chat_{key}", [])
    pending = st.session_state.pop(f"pending_{key}", None)
    if pending:
        result = _answer(ext, pending)
        if result:
            history.append(result)
    st.markdown(af.chat_intro(), unsafe_allow_html=True)
    for turn in history:
        _chat_turn(turn)
    parts = widgets.part_questions(widgets.money_split(ext.level1))
    part_chips = {p["label"]: p["question"] for p in parts}
    chips = {**{k: v for k, v in widgets.STARTER_CHIPS.items() if k.rstrip("?") not in part_chips}, **part_chips}
    st.pills("Quick questions", list(chips), key=f"sb_chatchips_{key}", label_visibility="collapsed",
             on_change=_ask_from_chip, args=(key, f"sb_chatchips_{key}", chips))
    with st.container(key=f"sb_composer_{key}"):
        # S1: speak the question (Urdu or English). The words heard fill the box, to check before sending.
        heard = speech_ui.mic_input(f"sb_mic_{key}")
        if heard:
            st.session_state[f"question_{key}"] = heard.text
        st.text_input("Your question", key=f"question_{key}", placeholder="Type in English or اردو",
                      label_visibility="collapsed")
        st.button("Send · بھیجیں", type="primary", key=f"ask_{key}", on_click=_send_typed, args=(key,),
                  width="stretch")


def render_qa(ext: Extraction, key: str) -> None:
    """Questions (the brief requires them) live in the chat panel. On the page: one-tap chips that open it."""
    with st.container(key=f"sb_askwrap_{key}"):
        st.subheader("Ask a question", anchor="sb-ask")
        st.pills("Quick questions", list(widgets.STARTER_CHIPS), key=f"sb_chips_{key}", label_visibility="collapsed",
                 on_change=_ask_from_chip, args=(key, f"sb_chips_{key}", widgets.STARTER_CHIPS))
        st.button("Chat with SadaBill · بات کریں", key=f"sb_openchat_{key}", icon=":material/mic:",
                  on_click=lambda: st.session_state.update({f"sb_chat_open_{key}": True}))


def open_chat_if_asked(ext: Extraction, key: str) -> None:
    if st.session_state.pop(f"sb_chat_open_{key}", False):
        chat_panel(ext, key)


def _answer(ext: Extraction, question: str) -> dict | None:
    try:
        with st.spinner("Working out the answer from your bill..."):
            deploy.check_budget(st.session_state, "questions")
            analytics.queue(st.session_state, "ask")
            return answer_question(ext, question)
    except FRIENDLY_ERRORS + (ValueError,) as exc:
        st.error(str(exc))
        return None


def start_screen() -> None:
    """Headline, three promised answers, and one big action in the thumb zone. Reading starts on upload."""
    st.markdown(af.brand_bar(), unsafe_allow_html=True)
    setup_notice()
    start = st.container(key="sb_start")
    left, right = start.columns([6, 5], gap="large", vertical_alignment="center")
    hero = left.empty()
    hero.markdown(af.start_hero(), unsafe_allow_html=True)
    nonce = st.session_state.get("sb_nonce", 0)
    with right, st.container(key="sb_startcta"):
        # Sent over the websocket, not Streamlit's upload endpoint, which 400s on multi-instance hosts.
        uploaded = bill_upload("sb_upload" if nonce == 0 else f"sb_upload_{nonce}", "Snap or upload your bill",
                               accept_shared=True)
        samples = [] if PUBLIC else _sample_bills()
        sample = None
        if samples and not uploaded:
            choice = st.selectbox("Or pick a training bill", ["(none)"] + [p.name for p in samples])
            sample = next((p for p in samples if p.name == choice), None)
        cols = st.columns(2 if PUBLIC else 3)
        cols[0].button("Compare 2 bills", key="sb_go_compare", on_click=go, args=("compare",), width="stretch")
        with cols[1], st.popover("Photo tips", width="stretch"):
            st.markdown("\n".join(f"- {tip}" for tip in a11y.PHOTO_TIPS))
        if not PUBLIC:
            cols[2].button("Batch (CSV)", key="sb_go_batch", on_click=go, args=("batch",), width="stretch")

    data = uploaded.getvalue() if uploaded else (sample.read_bytes() if sample else None)
    if not data:
        return
    try:
        image = prepare_image(data)
    except ImageError as exc:
        analytics.queue(st.session_state, "fail/photo")
        st.error(str(exc))
        return
    key = image.sha256[:16]
    if not st.session_state.get(f"ext_{key}"):
        hero.markdown(ui.reading_card(), unsafe_allow_html=True)
        try:
            st.session_state[f"ext_{key}"] = read_bill(image)
        except FRIENDLY_ERRORS as exc:
            analytics.queue(st.session_state, "fail/not-a-bill" if isinstance(exc, NotABillError)
                            else "fail/limit" if isinstance(exc, ConfigError) else "fail/error")
            hero.markdown(af.start_hero(), unsafe_allow_html=True)
            st.error(str(exc))
            return
        analytics.queue(st.session_state, analytics.read_event(st.session_state[f"ext_{key}"].level1.get("provider")))
    st.session_state["sb_current"] = key
    st.session_state[f"img_{key}"] = image
    st.rerun()  # redraw as the results screen


def results_screen(key: str) -> None:
    ext, image = st.session_state[f"ext_{key}"], st.session_state.get(f"img_{key}")
    amount = widgets.amount_due(ext.level1, ext.checks, ext.flagged)
    # One header row: brand and bill on the left, actions on the right on desktop.
    # On a phone the actions float in the thumb zone instead (fixed position, CSS).
    with st.container(key="sb_head"):
        st.markdown(af.brand_bar(amount["context"]) + '<h1 class="sb-sr-only">Your bill, explained</h1>',
                    unsafe_allow_html=True)
        action_bar(ext, key)
    if image is not None and image.looks_blurry:
        st.warning(a11y.BLURRY_MESSAGE)
    render_details(ext, key)  # includes the Ask section, beside the answer on desktop
    photo_html = ui.bill_photo(image.pil, caption="Your bill", alt="Photo of the uploaded electricity bill. "
                               "Its details are listed above as text.") if image is not None else None
    render_full_details(ext, photo_html)
    open_chat_if_asked(ext, key)


# ---------- compare tab ----------
def _cell(kind: str, value) -> str:
    if value is None:
        return "Not shown"
    if kind == "money":
        return pkr(value)
    if kind == "units":
        return f"{value:,g}"
    return nice_date(value) if kind == "text" and isinstance(value, str) and value[:2] == "20" else str(value)


def _change(kind: str, row: dict) -> tuple[str, str]:
    ch, chp = row["change"], row["change_pct"]
    if kind == "text":
        return ("Same" if row["old"] == row["new"] else "Different"), ""
    if ch is None:
        return "Not shown", ""
    if ch == 0:
        return "No change", ""
    sign = "+" if ch > 0 else "-"
    text = f"{sign}{pkr(abs(ch))}" if kind == "money" else f"{sign}{abs(ch):,g}"
    return text, (f"{sign}{abs(chp):,.1f}%" if chp is not None else "")


def render_compare(ext_a: Extraction, ext_b: Extraction) -> None:
    result = compare_bills(ext_a.level1, ext_b.level1)
    rows = result["rows"]
    m_old, m_new = result["months"]
    old_month = nice_date(m_old) if m_old else "Older bill"
    new_month = nice_date(m_new) if m_new else "Newer bill"
    if old_month == new_month:
        old_month, new_month = f"{old_month} (1)", f"{new_month} (2)"
    headline = summary_sentence(result, pkr).replace("PKR ", "PKR\u00a0")  # keep amounts on one line
    st.markdown(f'<div class="sb-answer" role="status">{escape(headline)}</div>',
                unsafe_allow_html=True)
    st.markdown(ui.compare_tiles(widgets.compare_tiles(result), old_month, new_month), unsafe_allow_html=True)
    body = []
    groups_done = set()
    for r in rows:
        group = r.get("line")
        if group and group not in groups_done:
            body.append(("sb-tr-group", ["Charges" if group == "charge" else "Taxes and duties"]))
            groups_done.add(group)
        ch, chp = _change(r["kind"], r)
        cls = "sb-tr-sub" if group else ("sb-tr-total" if r["label"] in ("This month's bill",
                                                                        "Payable by due date") else "")
        body.append((cls, [r["label"], _cell(r["kind"], r["old"]), _cell(r["kind"], r["new"]), ch, chp]))
    with st.expander("Every line compared"):
        if result["swapped"]:
            st.caption("Shown oldest first, by bill month.")
        st.markdown(ui.table(f"Comparison of the {old_month} and {new_month} bills",
                             ["", old_month, new_month, "Change", "Change %"], body), unsafe_allow_html=True)
        st.caption("Every number is computed in Python from the two bills as printed. Line types that appear on "
                   "only one bill show PKR 0 on the other.")


def compare_screen() -> None:
    back_bar("Compare two bills")
    st.caption("Upload two bills, for example last month and this month, to see what changed and why.")
    col_a, col_b = st.columns(2)
    exts = []
    for col, label, slot in ((col_a, "First bill", "a"), (col_b, "Second bill", "b")):
        with col, st.container(key=f"sb_cmpcard_{slot}"):  # one card per bill, same card as the results
            st.markdown(f"**{label}**")
            up = bill_upload(f"cmp_up_{slot}", f"Upload {label.lower()}")
            if up:
                try:
                    img = prepare_image(up.getvalue())
                except ImageError as exc:
                    st.error(str(exc))
                    img = None
                if img:
                    with st.expander(f"Show the {label.lower()} photo"):
                        st.markdown(ui.bill_photo(img.pil, alt=f"Photo of the {label.lower()}."),
                                    unsafe_allow_html=True)
                    exts.append((img, f"ext_{img.sha256[:16]}"))
    if len(exts) == 2:
        if exts[0][1] == exts[1][1]:
            st.warning("Both uploads are the same image. Upload two different bills to compare.")
        else:
            ready = all(st.session_state.get(k) for _, k in exts)
            if not ready and st.button("Read both bills", type="primary", width="stretch"):
                try:
                    waiting = st.empty()
                    for i, (img, k) in enumerate(exts, start=1):
                        if not st.session_state.get(k):
                            waiting.markdown(ui.reading_card(f"Reading bill {i} of 2", "about 20 to 60 seconds each"),
                                             unsafe_allow_html=True)
                            st.session_state[k] = read_bill(img)
                    st.rerun()
                except FRIENDLY_ERRORS as exc:
                    waiting.empty()
                    st.error(str(exc))
            if ready:
                render_compare(st.session_state[exts[0][1]], st.session_state[exts[1][1]])


# ---------- batch tab ----------
def batch_screen() -> None:
    back_bar("Batch (CSV)")
    st.markdown("Run the solution on a folder of bills and write `level1.csv` and `level2.csv` from the templates. "
                "This is the same code as `python run_batch.py`.")
    c1, c2, c3 = st.columns(3)
    bills_dir = Path(c1.text_input("Bills folder", str(REPO_DIR / "data" / "test" / "bills")))
    templates_dir = Path(c2.text_input("Templates folder", str(REPO_DIR / "data" / "test" / "csv")))
    out_dir = Path(c3.text_input("Output folder", str(REPO_DIR / "output")))
    use_cache = st.checkbox("Reuse cached results (faster, no repeat API cost)", value=True)
    if st.button("Generate results", type="primary"):
        bar = st.progress(0.0, text="Starting...")
        try:
            result = run_batch(bills_dir, templates_dir, out_dir, settings=settings, use_cache=use_cache,
                               progress=lambda d, t, m: bar.progress(d / max(t, 1), text=m))
        except FRIENDLY_ERRORS + (FileNotFoundError, ValueError) as exc:
            st.error(str(exc))
        else:
            bar.progress(1.0, text="Done")
            if result.ok:
                st.success(f"Wrote {result.bills} bills and {result.questions} answers.")
            for e in result.errors:
                st.error(e)
            for bill_id, msgs in result.flagged.items():
                st.warning(f"{bill_id}: " + "; ".join(msgs))
            problems = validate_outputs(out_dir, templates_dir, expected_l1=None, expected_l2=None)
            for p in problems:
                st.error(f"Format problem: {p}")
            for path in (result.level1_path, result.level2_path):
                st.download_button(f"Download {path.name}", path.read_bytes(), file_name=path.name, mime="text/csv")
            st.dataframe(pd.read_csv(result.level2_path), hide_index=True, width="stretch")


# ---------- router ----------
if not st.session_state.get("sb_started"):
    st.session_state["sb_started"] = True
    analytics.queue(st.session_state, "start")
if MODE == "compare":
    compare_screen()
elif MODE == "batch":
    batch_screen()
elif st.session_state.get("sb_current") and st.session_state.get(f"ext_{st.session_state['sb_current']}"):
    results_screen(st.session_state["sb_current"])
else:
    start_screen()

settings_panel()
if MODE == "read" and st.session_state.get("sb_current"):
    st.markdown('<div class="sb-af-pad" aria-hidden="true"></div>', unsafe_allow_html=True)  # room for the bar
_events = analytics.flush_html(st.session_state)  # usage counts, after everything else is drawn (pick 1)
if _events:
    with st.container(key="sb_events"):
        st.html(_events, unsafe_allow_javascript=True)
