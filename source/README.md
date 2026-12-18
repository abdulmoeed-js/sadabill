# SadaBill: Utility Bill Decoder

SadaBill reads a K-Electric, LESCO or IESCO electricity bill from a photo or scan, extracts its billing details (Level 1), answers customer questions about it in plain English (Level 2), and shows both in a Streamlit app. Entry for the 10Pearls App Challenge 001.

## Live app and demo

- **Live app:** https://sadabill.vercel.app (the same code as this repo, hosted on Vercel through `index.py` at the repo root; setup in `DEPLOY.md`). It is open to everyone and opens on the bill upload page; per-visit caps keep API spend in check.
- **Demo video:** [`demo/demo.mp4`](../demo/demo.mp4), under 3 minutes: starting the app, uploading a bill, the extracted details, answers to questions, and generating `level1.csv` and `level2.csv` for the test bills.

What the app does, beyond the required flow: a one-picture view of how the bill adds up, a usage gauge against the home's own 12-month average, a "Last 12 months" chart, tap-to-explain lines in English or Urdu with a listen button on each, a 30-second Urdu story of the whole bill read aloud, questions asked by voice (Urdu or English) and answered in the language asked, a side-by-side comparison of two bills, a phone-first layout, and WCAG 2.2 AA checks (see `ACCESSIBILITY.md`).

## Requirements

- **Python 3.12 or newer** (developed and tested on Python 3.13)
- An Anthropic API key
- Exact dependency versions are pinned in `requirements.txt`

## Setup

From the repository root:

```bash
cd source
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # then edit .env and set ANTHROPIC_API_KEY
```

Download the challenge data from app-challenge.10pearls.com into the repository's `data/` folder:

```
data/
├── train/bills/         IESCO_0004.jpg, KESC_0004.png, ...
└── test/
    ├── bills/           10 test bill images
    └── csv/             level1.csv and level2.csv templates
```

## Run the app

```bash
cd source
streamlit run app.py
```

Open http://localhost:8501. Upload a bill (or pick a training bill), press **Explain Bill**, then ask questions. The **Batch (CSV)** tab produces both CSV files.

## Generate the CSV files (batch)

```bash
cd source
python run_batch.py
```

Defaults: bills from `../data/test/bills`, templates from `../data/test/csv`, output to `../output/`. To use other folders:

```bash
python run_batch.py --bills ../data/test/bills --templates ../data/test/csv --out ../output
```

Model results are cached in `source/cache/`, so a re-run reuses them and produces the same files. Add `--no-cache` to call the API again. Then check the files:

```bash
python validate_outputs.py --out ../output --templates ../data/test/csv
```

## Run the tests

```bash
cd source
python -m pytest              # unit tests, no API calls
python eval_training.py       # extraction accuracy on the 5 training bills vs hand labels (uses the API)
```

Accessibility audit (dev only, no API key needed; see `ACCESSIBILITY.md` at the repo root):

```bash
streamlit run tools/preview_stub.py --server.headless true &   # app with the reader stubbed from hand labels
python tools/a11y_audit.py --axe path/to/axe.min.js           # axe-core WCAG A/AA checks, phone size with --mobile
```

## AI usage

| Category | What was used |
|---|---|
| Models in the solution | Anthropic **Claude Sonnet 5.5** (`claude-sonnet-5-5`) reads the bill image into the Level 1 structure (vision, structured JSON output). Anthropic **Claude Haiku 5.5** (`claude-haiku-5-5`) words the Level 2 answers from facts computed in Python, using a calculator tool. Both are set in `.env`. |
| APIs and services | Anthropic Messages API, through the official `anthropic` Python SDK. Server-side refusal fallback (`fallbacks: "default"`) is enabled for the extraction call. |
| OCR | none |
| Invoice or receipt extraction services | none (no Azure prebuilt-invoice, Textract AnalyzeExpense or Mindee) |
| AI coding tools | Claude Code (Anthropic), running Claude Opus 5.5, wrote most of the code under Abdul's direction. |
| Other AI tools | Claude (claude.ai) for the product brief and sprint plan. |

Prompts sent to the models are in `source/prompts/`. Every model call is logged (PII-scrubbed, images replaced by a hash) to `source/trajectory/llm_calls.jsonl`; see `source/trajectory/README.md` for the full trajectory pack.

## How it works

```
bill image ──► image prep (rotate from EXIF, resize, JPEG)
           ──► Claude Sonnet 5.5, structured output: every value copied AS PRINTED (strings)
           ──► Python normaliser: "Rs. 19,964" → 19964, "38209CR" → -38209, dates → ISO
           ──► arithmetic checks ──fail──► one re-read with the problem described
           ──► Level 1 JSON (+ internal usage history for Level 2)
question ──► Python facts engine (shares, averages, counts, differences, per-unit cost)
         ──► Claude Haiku 5.5 picks facts and words the answer; calculator tool for any other maths
         ──► PII scrub ──► answer
```

## Key design decisions

1. **The model reads, Python computes.** The vision model copies values exactly as printed; all conversion (currency, credits, dates) happens in a tested normaliser. All Level 2 numbers come from the facts engine or a sandboxed calculator tool, never from the model's own arithmetic.
2. **Structured outputs with a strict schema.** The extraction call uses a JSON schema, so the response always parses and always has every field. The schema has no field for names, addresses or ID numbers, so the model has nowhere to put PII.
3. **Section decides charge vs tax.** The prompt asks for the section each line is printed in, following the challenge rule.
4. **Checks, not corrections.** Readings vs units, charge and tax lines vs printed subtotals, late vs on-time amount and date order are checked. A failure triggers one re-read with the problem described. If it still fails, the bill is flagged in the app; values are never changed in code to make the maths work.
5. **`null` over guesses.** The prompt tells the model a covered or unreadable value must be `null`. Totals that are not printed stay `null` rather than being summed.
6. **Same code path everywhere.** The app's buttons call the same `extract_bill`, `answer_question` and `run_batch` functions as the CLI.
7. **Reproducible and cheap to re-run.** Results are cached by image hash, model and prompt hash. Changing a prompt invalidates the cache automatically.
8. **Rules, not layouts.** The prompt describes labels and sections for all three providers instead of positions on 5 training bills, to avoid overfitting.
9. **Uploads travel over the websocket.** Streamlit's own uploader sends the file in a separate HTTP request, which can reach a different server instance than the user's session on multi-instance hosts such as Vercel (it fails with "400 Invalid session_id"). A small component (`sadabill/upload.py`) reads the photo in the browser and sends it on the session's own websocket instead, so the same code works locally and hosted.
10. **Urdu without a model.** Urdu line explanations are fixed, reviewed text, and the Urdu read-aloud sentences (numbers in hazar, lakh and crore, and dates) are built in Python (`sadabill/urdu.py`), so no model writes Urdu figures. Speech uses the device's own Urdu voice; without one, the app shows the same sentences in large Urdu text. All speech code is a reusable package (`sadabill/speech/`, see its README) with a switch (`VOICE_PROVIDER`) for a server voice such as ElevenLabs.
11. **Answers in the customer's language.** A question in Urdu script gets an Urdu answer, Roman Urdu gets Roman Urdu, English gets English. Numbers stay as digits in the answer and are turned into Urdu words in Python before an Urdu voice reads them.

## Known limitations

- Accuracy depends on image quality. Very blurry or cropped photos produce more `null` fields.
- Bills with separate peak and off-peak meters return `null` readings when no single total reading is printed (the separate readings are kept for answers).
- Level 2 answers use only what the bill prints. Questions about tariff slab rates or future prices are answered with what the bill shows plus a clear statement of what it doesn't.
- The app sends bill images to the Anthropic API. It does not store images itself.
- SadaBill is independent and not affiliated with K-Electric, LESCO or IESCO.
- Without a server voice, Urdu read-aloud depends on the phone or browser having an Urdu voice installed; otherwise the text is shown instead. Asking by voice needs a browser with speech recognition (Chrome, Edge, Safari); elsewhere, the phone keyboard's own mic works.
- On Vercel, each live connection is closed after 5 minutes. The app reconnects by itself, but a visitor may occasionally need to upload the bill again.
- Accessibility gaps (English-only menus, no hand test with TalkBack or VoiceOver yet) are listed in `ACCESSIBILITY.md`.

## Project layout

```
index.py                   (repo root) hosts the same app on Vercel
source/
├── app.py                 Streamlit app
├── run_batch.py           batch command (CSV generation)
├── validate_outputs.py    CSV format checks
├── eval_training.py       field accuracy vs hand labels (tests/golden/)
├── prompts/               every prompt sent to a model
├── sadabill/
│   ├── config.py          settings from .env
│   ├── imaging.py         image loading and preparation
│   ├── schema.py          Level 1 schema and the model's structured-output schema
│   ├── normalize.py       amounts, credits, dates
│   ├── extract.py         Level 1 extraction, retry, cache
│   ├── checks.py          arithmetic sanity checks
│   ├── facts.py           facts engine and safe calculator
│   ├── answer.py          Level 2 answering
│   ├── batch.py           batch pipeline shared by CLI and app
│   ├── validate.py        output validator
│   ├── pii.py             identifier scrubbing
│   ├── llm.py             Anthropic API wrapper and call log
│   ├── widgets.py         numbers behind the result widgets
│   ├── urdu.py            Urdu key facts and the spoken bill story
│   ├── speech/            reusable speech: Urdu wording, voice switch, listen buttons, mic (see its README)
│   ├── upload.py          websocket bill uploader (+ upload_component/)
│   └── ui_theme.py        design tokens and HTML for the app
├── tests/                 unit tests (no API calls)
├── cache/                 cached model results
└── trajectory/            LLM call log and coding-agent prompts
```
