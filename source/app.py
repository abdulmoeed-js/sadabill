"""SadaBill Streamlit app: upload a bill, see its details, ask questions, generate the CSVs.

Run from the source/ folder:  streamlit run app.py
Uses the same extraction, facts and answering code as the batch command.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st

from sadabill.answer import answer_question
from sadabill.batch import run_batch
from sadabill.config import REPO_DIR, ConfigError, get_settings
from sadabill.extract import Extraction, NotABillError, extract_bill
from sadabill.facts import CHARGE_LABELS, TAX_LABELS
from sadabill.imaging import IMAGE_SUFFIXES, ImageError, prepare_image
from sadabill.llm import ModelError
from sadabill.ui_theme import css
from sadabill.validate import validate_outputs

st.set_page_config(page_title="SadaBill: electricity bill decoder", page_icon="⚡", layout="wide")
st.markdown(css(), unsafe_allow_html=True)

SUGGESTED_QUESTIONS = [
    "How much of my bill is taxes?",
    "Why is my bill this amount, line by line?",
    "How does this month's usage compare with my history?",
    "How many months in my history went above 200 units?",
    "How much extra will I pay if I pay after the due date?",
    "What is my average cost per unit?",
]
FRIENDLY_ERRORS = (ImageError, NotABillError, ModelError, ConfigError)


def pkr(value) -> str:
    if value is None:
        return "Not shown"
    text = f"{abs(value):,.2f}".removesuffix(".00")
    return f"{'-' if value < 0 else ''}PKR {text}"


def show(value) -> str:
    return "Not shown" if value is None else str(value)


# ---------- sidebar ----------
settings = None
try:
    settings = get_settings()
except ConfigError as exc:
    st.sidebar.error(str(exc))

with st.sidebar:
    st.markdown("### Setup")
    if settings and settings.has_api_key:
        st.success("Anthropic API key found")
    else:
        st.error("No API key. Copy `source/.env.example` to `source/.env` and set `ANTHROPIC_API_KEY`, then restart.")
    if settings:
        st.caption(f"Reads bills with `{settings.extraction_model}`; words answers with `{settings.answer_model}`. "
                   "All maths is done in Python.")
    st.markdown("### Privacy")
    st.caption("Names, addresses, CNIC, account, reference, consumer and meter numbers are never extracted or "
               "shown. Bill images are sent to the Anthropic API for reading and are not stored by this app.")
    st.caption("SadaBill is independent and not affiliated with K-Electric, LESCO or IESCO. "
               "For billing disputes, contact your utility or NEPRA.")

st.markdown('<div class="sb-hero"><h1>SadaBill</h1><p>Your electricity bill, explained. '
            'K-Electric, LESCO and IESCO.</p></div>', unsafe_allow_html=True)

tab_decode, tab_batch = st.tabs(["Decode a bill", "Generate results (batch)"])


# ---------- decode tab ----------
def _sample_bills() -> list[Path]:
    folder = REPO_DIR / "data" / "train" / "bills"
    return sorted(p for p in folder.glob("*") if p.suffix.lower() in IMAGE_SUFFIXES) if folder.exists() else []


def render_details(ext: Extraction) -> None:
    l1 = ext.level1
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Payable by due date", pkr(l1["payable_within_due_date"]))
    m2.metric("Due date", show(l1["due_date"]))
    m3.metric("Units used", show(l1["units_consumed"]))
    m4.metric("This month's bill", pkr(l1["current_bill"]))

    if ext.flagged:
        st.warning("Some numbers on this bill don't add up after a second reading, so check them against the "
                   "paper bill:\n\n" + "\n".join(f"- {c['message']}" for c in ext.flagged))
    elif ext.checks:
        st.success(f"Arithmetic checks passed ({sum(c['ok'] for c in ext.checks)} of {len(ext.checks)}).")
    if ext.image_quality == "poor":
        st.warning("The image is hard to read in places. Fields that couldn't be read are shown as 'Not shown'.")

    left, right = st.columns(2)
    with left:
        st.markdown("#### Bill details")
        details = {
            "Provider": l1["provider"], "Tariff": l1["tariff"], "Sanctioned load (kW)": l1["sanctioned_load_kw"],
            "Bill month": l1["bill_month"], "Reading date": l1["reading_date"], "Issue date": l1["issue_date"],
            "Due date": l1["due_date"], "Previous reading": l1["previous_reading"],
            "Current reading": l1["current_reading"], "Units consumed": l1["units_consumed"],
        }
        st.dataframe(pd.DataFrame({"Field": details.keys(), "Value": [show(v) for v in details.values()]}),
                     hide_index=True, width="stretch")
        st.markdown("#### Amounts")
        amounts = {
            "Total charges": l1["total_charges"], "Total taxes": l1["total_taxes"],
            "Current bill": l1["current_bill"], "Arrears": l1["arrears"],
            "Payable within due date": l1["payable_within_due_date"],
            "Payable after due date": l1["payable_after_due_date"],
        }
        st.dataframe(pd.DataFrame({"Item": amounts.keys(), "Amount": [pkr(v) for v in amounts.values()]}),
                     hide_index=True, width="stretch")
    with right:
        st.markdown("#### Charges")
        if l1["charges"]:
            st.dataframe(pd.DataFrame({
                "Charge": [CHARGE_LABELS.get(c["type"], c["type"]) for c in l1["charges"]],
                "Amount": [pkr(c["amount"]) for c in l1["charges"]],
            }), hide_index=True, width="stretch")
        else:
            st.caption("No separate charge lines were printed or readable.")
        st.markdown("#### Taxes and duties")
        if l1["taxes"]:
            st.dataframe(pd.DataFrame({
                "Tax": [TAX_LABELS.get(t["type"], t["type"]) for t in l1["taxes"]],
                "Amount": [pkr(t["amount"]) for t in l1["taxes"]],
            }), hide_index=True, width="stretch")
        else:
            st.caption("No separate tax lines were printed or readable.")

    history = [h for h in ext.history if h.get("units") is not None and h.get("month")]
    if history:
        st.markdown("#### Usage history (units per month, as printed)")
        chart = pd.DataFrame({"Month": [h["month"] for h in history], "Units": [h["units"] for h in history]})
        st.bar_chart(chart, x="Month", y="Units", color="#0F766E")

    with st.expander("Level 1 JSON"):
        st.code(json.dumps(l1, indent=2, ensure_ascii=False), language="json")
        if ext.notes:
            st.caption(f"Reader's notes: {ext.notes}")


def render_qa(ext: Extraction, key: str) -> None:
    st.markdown("### Ask about this bill")
    cols = st.columns(3)
    for i, q in enumerate(SUGGESTED_QUESTIONS):
        if cols[i % 3].button(q, key=f"sugg_{key}_{i}", width="stretch"):
            st.session_state[f"question_{key}"] = q
    question = st.text_input("Your question", key=f"question_{key}",
                             placeholder="For example: why is my bill higher than last month?")
    if st.button("Ask", type="primary", key=f"ask_{key}") and question.strip():
        try:
            with st.spinner("Working out the answer from your bill..."):
                st.session_state[f"answer_{key}"] = answer_question(ext, question)
        except FRIENDLY_ERRORS + (ValueError,) as exc:
            st.error(str(exc))
    result = st.session_state.get(f"answer_{key}")
    if result:
        st.markdown(f"**Q: {result['question']}**")
        st.markdown(f'<div class="sb-answer">{result["answer"]}</div>', unsafe_allow_html=True)
        if result.get("calculations"):
            with st.expander("How this was calculated"):
                for c in result["calculations"]:
                    st.markdown(f"- {c.get('purpose') or 'Calculation'}: `{c['expression']}` → {c['result']}")


with tab_decode:
    upload_col, image_col = st.columns([1, 1])
    with upload_col:
        uploaded = st.file_uploader("Upload a bill photo or scan", type=[s.strip(".") for s in IMAGE_SUFFIXES])
        samples = _sample_bills()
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
            with image_col:
                st.image(image.pil, caption="Your bill", width="stretch")
                if image.looks_blurry:
                    st.warning("This photo looks blurry. Results may have more blanks; a sharper photo helps.")
            key = image.sha256[:16]
            with upload_col:
                if st.button("Read this bill", type="primary", width="stretch"):
                    try:
                        with st.spinner("Reading the bill (about 20 to 60 seconds)..."):
                            st.session_state[f"ext_{key}"] = extract_bill(image, settings=settings)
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
            st.info("Upload a K-Electric, LESCO or IESCO bill to see its details and ask questions about it.")


# ---------- batch tab ----------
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
