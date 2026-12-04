"""SadaBill Streamlit app: upload a bill, see its details, ask questions, generate the CSVs.

Run from the source/ folder:  streamlit run app.py
Uses the same extraction, facts and answering code as the batch command.
"""

from __future__ import annotations

import json
from html import escape
from pathlib import Path

import pandas as pd
import streamlit as st

from sadabill.answer import answer_question
from sadabill.batch import run_batch
from sadabill.config import REPO_DIR, ConfigError, get_settings
from sadabill.extract import Extraction, NotABillError, extract_bill
from sadabill.compare import compare_bills, summary_sentence
from sadabill import deploy
from sadabill.explain import explain
from sadabill.facts import CHARGE_LABELS, TAX_LABELS
from sadabill.imaging import IMAGE_SUFFIXES, ImageError, prepare_image
from sadabill.llm import ModelError
from sadabill import ui_theme as ui
from sadabill.ui_theme import css
from sadabill.validate import validate_outputs
from sadabill.presentation import key_date_cards, nice_date, pkr

st.set_page_config(page_title="SadaBill: electricity bill decoder", page_icon="⚡", layout="wide")
st.markdown(css(), unsafe_allow_html=True)
try:
    deploy.load_secrets_into_env(st.secrets)
except Exception:  # noqa: BLE001 - no secrets file when running locally
    pass
PUBLIC = deploy.public_mode()

SUGGESTED_QUESTIONS = [
    "How much of my bill is taxes?",
    "Why is my bill this amount, line by line?",
    "How does this month's usage compare with my history?",
    "How many months in my history went above 200 units?",
    "How much extra will I pay if I pay after the due date?",
    "What is my average cost per unit?",
]
FRIENDLY_ERRORS = (ImageError, NotABillError, ModelError, ConfigError)


def show(value) -> str:
    return "Not shown" if value is None else str(value)


# ---------- sidebar ----------
settings = None
try:
    settings = get_settings()
except ConfigError as exc:
    st.sidebar.error(str(exc))

with st.sidebar:
    has_key = bool(settings and settings.has_api_key)
    key_note = ("Ready" if has_key else "Not configured on this server") if PUBLIC else (
        "Anthropic key found" if has_key else "Missing: add it to source/.env")
    sidebar = [ui.section_label("Setup"),
               ui.rows([ui.row("key", "Bill reader" if PUBLIC else "API key", key_note, dot=not has_key)])]
    if settings:
        sidebar.append(ui.rows([ui.row("cpu", "Models", f"Reads with {settings.extraction_model}; answers with "
                                       f"{settings.answer_model}. All maths in Python.")]))
    sidebar += [ui.section_label("Privacy"), ui.rows([
        ui.row("shield", "What we never read", "Names, addresses, CNIC, account, reference, consumer and meter "
               "numbers"),
        ui.row("upload", "Where your image goes", "Sent to the Anthropic API for reading; not stored by this app"),
    ]), ui.section_label("About"), ui.rows([
        ui.row("info", "Independent", "Not affiliated with K-Electric, LESCO or IESCO. For disputes, contact your "
               "utility or NEPRA"),
    ])]
    st.markdown("".join(sidebar), unsafe_allow_html=True)
    if not has_key and not PUBLIC:
        st.caption("Copy `source/.env.example` to `source/.env`, set `ANTHROPIC_API_KEY`, then restart.")

st.markdown(ui.hero(), unsafe_allow_html=True)

if not deploy.passcode_ok(st.session_state.get("passcode")):
    with st.form("passcode_form"):
        st.markdown("### Enter the passcode")
        st.caption("This shared demo is invite-only. Ask the person who sent you the link for the passcode.")
        entered = st.text_input("Passcode", type="password")
        if st.form_submit_button("Open SadaBill", type="primary"):
            st.session_state["passcode"] = entered
            if deploy.passcode_ok(entered):
                st.rerun()
            st.error("That passcode didn't match. Check it and try again.")
    st.stop()


def read_bill(image):
    """Extract a bill, counting it against the public per-visit cap when hosted."""
    deploy.check_budget(st.session_state, "reads")
    return extract_bill(image, settings=settings)


if PUBLIC:
    tab_decode, tab_compare = st.tabs(["Decode a bill", "Compare two bills"])
    tab_batch = None
else:
    tab_decode, tab_compare, tab_batch = st.tabs(["Decode a bill", "Compare two bills", "Generate results (batch)"])


# ---------- decode tab ----------
def _sample_bills() -> list[Path]:
    folder = REPO_DIR / "data" / "train" / "bills"
    return sorted(p for p in folder.glob("*") if p.suffix.lower() in IMAGE_SUFFIXES) if folder.exists() else []


CHARGE_ICONS = {"energy": "bolt", "fixed": "calendar", "fpa": "scale", "quarterly_adjustment": "scale",
                "surcharge": "percent", "meter_rent": "gauge", "subsidy": "sparkle"}


def _line_rows(lines: list[dict], labels: dict, icons: dict, default_icon: str) -> str:
    items = []
    for line in lines:
        amount = line["amount"]
        credit = amount is not None and amount < 0
        items.append(ui.row(icons.get(line["type"], default_icon), labels.get(line["type"], line["type"]),
                            "Credit" if credit else None, value=pkr(amount), positive=credit,
                            explanation=explain(line["type"], amount)))
    return ui.rows(items)


def render_details(ext: Extraction) -> None:
    l1 = ext.level1
    if ext.flagged:
        status = ui.tag(f"{len(ext.flagged)} number(s) to check", "alert").replace("sb-tag", "sb-tag sb-warn", 1)
    elif ext.checks:
        status = ui.tag(f"Checks passed {sum(c['ok'] for c in ext.checks)}/{len(ext.checks)}", "check")
        status = status.replace("sb-tag", "sb-tag sb-ok", 1)
    else:
        status = ""
    chips = [ui.tag(f"{show(l1['units_consumed'])} units", "bolt")] + ([status] if status else [])
    st.markdown(ui.balance("Payable by due date", pkr(l1["payable_within_due_date"]), chips),
                unsafe_allow_html=True)
    st.markdown(ui.date_widgets(key_date_cards(l1)), unsafe_allow_html=True)

    if ext.flagged:
        st.warning("Some numbers on this bill don't add up after a second reading, so check them against the "
                   "paper bill:\n\n" + "\n".join(f"- {c['message']}" for c in ext.flagged))
    if ext.image_quality == "poor":
        st.warning("The image is hard to read in places. Fields that couldn't be read are shown as 'Not shown'.")

    month = nice_date(l1["bill_month"]) if l1["bill_month"] else None
    summary = " · ".join(str(v) for v in (l1["provider"], l1["tariff"], month) if v) or "Your bill"
    if l1["sanctioned_load_kw"] is not None:
        summary += f" · {l1['sanctioned_load_kw']} kW load"
    st.markdown(ui.summary_card("This month's bill", summary, [
        ("receipt", "Charges", pkr(l1["total_charges"])),
        ("percent", "Taxes", pkr(l1["total_taxes"])),
        ("clock", "Arrears", pkr(l1["arrears"])),
        ("alert", "After due date", pkr(l1["payable_after_due_date"])),
    ]), unsafe_allow_html=True)

    left, right = st.columns(2, gap="large")
    with left:
        st.markdown(ui.section_label("Charges", f"Total {pkr(l1['total_charges'])}"), unsafe_allow_html=True)
        if l1["charges"]:
            st.markdown(_line_rows(l1["charges"], CHARGE_LABELS, CHARGE_ICONS, "receipt"), unsafe_allow_html=True)
        else:
            st.caption("No separate charge lines were printed or readable.")
        st.markdown(ui.section_label("Taxes and duties", f"Total {pkr(l1['total_taxes'])}"), unsafe_allow_html=True)
        if l1["taxes"]:
            st.markdown(_line_rows(l1["taxes"], TAX_LABELS, {}, "percent"), unsafe_allow_html=True)
        else:
            st.caption("No separate tax lines were printed or readable.")
    with right:
        st.markdown(ui.section_label("Meter"), unsafe_allow_html=True)
        st.markdown(ui.rows([
            ui.row("arrow_down", "Previous reading", value=show(l1["previous_reading"])),
            ui.row("arrow_up", "Current reading", value=show(l1["current_reading"])),
            ui.row("bolt", "Units consumed", value=show(l1["units_consumed"])),
        ]), unsafe_allow_html=True)
        st.markdown(ui.section_label("Totals"), unsafe_allow_html=True)
        st.markdown(ui.rows([
            ui.row("receipt", "Current bill", value=pkr(l1["current_bill"])),
            ui.row("check", "Payable within due date", value=pkr(l1["payable_within_due_date"])),
            ui.row("alert", "Payable after due date", value=pkr(l1["payable_after_due_date"])),
        ]), unsafe_allow_html=True)

    history = [h for h in ext.history if h.get("units") is not None and h.get("month")]
    if history:
        st.markdown(ui.section_label("Usage history", "Units per month, as printed"), unsafe_allow_html=True)
        chart = pd.DataFrame({"Month": [h["month"] for h in history], "Units": [h["units"] for h in history]})
        st.bar_chart(chart, x="Month", y="Units", color=ui.CHART_BAR, sort=False)

    with st.expander("Level 1 JSON"):
        st.code(json.dumps(l1, indent=2, ensure_ascii=False), language="json")
        if ext.notes:
            st.caption(f"Reader's notes: {ext.notes}")


def render_qa(ext: Extraction, key: str) -> None:
    st.markdown("### Ask about this bill")
    st.caption("Tap a question or type your own. Every number is worked out from your bill in Python.")
    cols = st.columns(3)
    for i, q in enumerate(SUGGESTED_QUESTIONS):
        if cols[i % 3].button(q, key=f"sugg_{key}_{i}", width="stretch"):
            st.session_state[f"question_{key}"] = q
    question = st.text_input("Your question", key=f"question_{key}",
                             placeholder="For example: why is my bill higher than last month?")
    if st.button("Ask", type="primary", key=f"ask_{key}") and question.strip():
        try:
            with st.spinner("Working out the answer from your bill..."):
                deploy.check_budget(st.session_state, "questions")
                st.session_state[f"answer_{key}"] = answer_question(ext, question)
        except FRIENDLY_ERRORS + (ValueError,) as exc:
            st.error(str(exc))
    result = st.session_state.get(f"answer_{key}")
    if result:
        st.markdown(f'<div class="sb-q">{escape(result["question"])}</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="sb-answer">{escape(result["answer"])}</div>', unsafe_allow_html=True)
        if result.get("calculations"):
            with st.expander("How this was calculated"):
                for c in result["calculations"]:
                    st.markdown(f"- {c.get('purpose') or 'Calculation'}: `{c['expression']}` → {c['result']}")


with tab_decode:
    upload_col, image_col = st.columns([1, 1])
    with upload_col:
        uploaded = st.file_uploader("Upload a bill photo or scan", type=[s.strip(".") for s in IMAGE_SUFFIXES])
        samples = [] if PUBLIC else _sample_bills()
        sample = None
        if samples and not uploaded:
            choice = st.selectbox("Or pick a training bill", ["(none)"] + [p.name for p in samples])
            sample = next((p for p in samples if p.name == choice), None)

    data = uploaded.getvalue() if uploaded else (sample.read_bytes() if sample else None)
    if data:
        try:
            image = prepare_image(data)
        except ImageError as exc:
            st.error(str(exc))
            image = None
        if image:
            key = image.sha256[:16]
            with image_col:
                # Once read, fold the photo away so the results come first on a phone.
                holder = (st.expander("Show the bill photo") if st.session_state.get(f"ext_{key}")
                          else st.container())
                with holder:
                    st.image(image.pil, caption="Your bill", width="stretch",
                             alt="Photo of the uploaded electricity bill. Its details are listed below as text.")
                if image.looks_blurry:
                    st.warning("This photo looks blurry. Results may have more blanks; a sharper photo helps.")
            with upload_col:
                if st.button("Read this bill", type="primary", width="stretch"):
                    try:
                        with st.spinner("Reading the bill (about 20 to 60 seconds)..."):
                            st.session_state[f"ext_{key}"] = read_bill(image)
                        st.rerun()  # redraw with the photo folded away and the results first
                    except FRIENDLY_ERRORS as exc:
                        st.error(str(exc))
            ext = st.session_state.get(f"ext_{key}")
            if ext:
                st.divider()
                render_details(ext)
                st.divider()
                render_qa(ext, key)
    else:
        with image_col:
            st.markdown(ui.action_card("upload", "Upload a bill to start",
                                       "See every charge and tax line by line, then ask questions about it"),
                        unsafe_allow_html=True)
            st.markdown(ui.action_card("sparkle", "Ask in plain words",
                                       "Why is it this much? What if I pay late? How does it compare?"),
                        unsafe_allow_html=True)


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
    st.markdown(f'<div class="sb-answer" role="status">{escape(summary_sentence(result, pkr))}</div>',
                unsafe_allow_html=True)
    if result["swapped"]:
        st.caption("Shown oldest first, by bill month.")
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
    st.markdown(ui.table(f"Comparison of the {old_month} and {new_month} bills",
                         ["", old_month, new_month, "Change", "Change %"], body), unsafe_allow_html=True)
    st.caption("Every number is computed in Python from the two bills as printed. Line types that appear on "
               "only one bill show PKR 0 on the other.")


with tab_compare:
    st.markdown("### Compare two bills")
    st.caption("Upload two bills, for example last month and this month, to see what changed and why.")
    col_a, col_b = st.columns(2)
    exts = []
    for col, label, slot in ((col_a, "First bill", "a"), (col_b, "Second bill", "b")):
        with col:
            up = st.file_uploader(label, type=[x.strip(".") for x in IMAGE_SUFFIXES], key=f"cmp_up_{slot}")
            if up:
                try:
                    img = prepare_image(up.getvalue())
                except ImageError as exc:
                    st.error(str(exc))
                    img = None
                if img:
                    with st.expander(f"Show the {label.lower()} photo"):
                        st.image(img.pil, width="stretch", alt=f"Photo of the {label.lower()}.")
                    exts.append((img, f"ext_{img.sha256[:16]}"))
    if len(exts) == 2:
        if exts[0][1] == exts[1][1]:
            st.warning("Both uploads are the same image. Upload two different bills to compare.")
        else:
            ready = all(st.session_state.get(k) for _, k in exts)
            if not ready and st.button("Read both bills", type="primary", width="stretch"):
                try:
                    for i, (img, k) in enumerate(exts, start=1):
                        if not st.session_state.get(k):
                            with st.spinner(f"Reading bill {i} of 2 (about 20 to 60 seconds each)..."):
                                st.session_state[k] = read_bill(img)
                    st.rerun()
                except FRIENDLY_ERRORS as exc:
                    st.error(str(exc))
            if ready:
                render_compare(st.session_state[exts[0][1]], st.session_state[exts[1][1]])
    else:
        st.markdown(ui.action_card("scale", "Upload two bills",
                                   "See which charges and taxes went up or down, and by how much"),
                    unsafe_allow_html=True)


# ---------- batch tab ----------
if tab_batch is not None:
    with tab_batch:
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
