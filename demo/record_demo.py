"""Record the SadaBill demo video (under 3 minutes) from the real, running app.

It drives a browser through the shot list in demo/SCRIPT.md and saves a .webm video with on-screen
captions. Nothing is faked: the app reads the bill with your API key, so run it where source/.env is set.

One-time setup (dev only, not part of the app's requirements):
    pip install playwright
    playwright install chromium

Run:
    cd source && streamlit run app.py          # terminal 1
    python demo/record_demo.py                  # terminal 2, from the repo root

Options:
    --url http://localhost:8501   app address
    --bill data/train/bills/KESC_0008.png   bill to upload (any training bill)
    --out demo/sadabill-demo.webm            where the video goes
    --bill2 data/train/bills/KESC_0004.png  also show the compare tab with this second bill
    --batch                                  also run the batch tab (needs data/test/bills and data/test/csv;
                                             with a warm cache this takes seconds, cold it can take minutes)
    --mobile                                 record at phone size (390 x 844) instead of 1280 x 800
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

REPO = Path(__file__).resolve().parents[1]
QUESTIONS_TYPED = [
    "How much fuel adjustment am I being charged, and for which month?",
    "If I consume the same units as last month, what would my bill be roughly?",
]

CAPTION_JS = """
(text) => {
  let el = document.getElementById('sb-demo-caption');
  if (!el) {
    el = document.createElement('div');
    el.id = 'sb-demo-caption';
    el.style.cssText = 'position:fixed;left:50%;bottom:28px;transform:translateX(-50%);z-index:99999;' +
      'background:#1D3208;color:#fff;font:600 18px/1.4 Inter,system-ui,sans-serif;padding:12px 22px;' +
      'border-radius:9999px;box-shadow:0 4px 16px rgba(14,15,12,.2);max-width:90vw;text-align:center;';
    document.body.appendChild(el);
  }
  el.textContent = text;
  el.style.display = text ? 'block' : 'none';
}
"""


def caption(page: Page, text: str, hold: float = 2.5) -> None:
    page.evaluate(CAPTION_JS, text)
    time.sleep(hold)


def scroll_to(page: Page, selector: str, hold: float = 3.0) -> None:
    loc = page.locator(selector).first
    loc.wait_for(state="visible", timeout=30_000)
    loc.evaluate("el => el.scrollIntoView({behavior: 'smooth', block: 'start'})")
    time.sleep(hold)


TERMINAL_HTML = """<!doctype html><html><head><meta charset="utf-8"><title>Terminal</title><style>
body{margin:0;background:#0E0F0C;color:#E8F5DA;font:16px/1.55 ui-monospace,Menlo,Consolas,monospace}
header{background:#1D3208;color:#AEE57E;padding:10px 18px;font:600 14px Inter,system-ui,sans-serif}
pre{margin:0;padding:22px 26px;white-space:pre-wrap}.p{color:#AEE57E}</style></head>
<body><header>Terminal: start the app (README, "Run the app")</header><pre id="t"></pre></body></html>"""


def _terminal(page: Page, lines: list[str]) -> None:
    """Show the real commands and the app's real start-up output, typed out line by line."""
    page.set_content(TERMINAL_HTML)
    for line in lines:
        page.evaluate("(l) => { const t = document.getElementById('t'); "
                      "const s = document.createElement('span'); if (l.startsWith('$')) s.className = 'p'; "
                      "s.textContent = l + '\\n'; t.appendChild(s); }", line)
        time.sleep(0.6 if line.startswith("$") else 0.25)


def run(url: str, bill: Path, out: Path, batch: bool, mobile: bool, bill2: Path | None = None,
        startup_log: Path | None = None) -> None:
    # 1024 x 640 keeps the desktop layout; scale the video up 1.5x afterwards (see SCRIPT.md) so text stays readable.
    size = {"width": 390, "height": 844} if mobile else {"width": 1024, "height": 640}
    tmp = Path(tempfile.mkdtemp())
    with sync_playwright() as pw:
        # SADABILL_CHROMIUM lets you point at an already installed Chromium instead of `playwright install`.
        browser = pw.chromium.launch(executable_path=os.environ.get("SADABILL_CHROMIUM") or None)
        ctx = browser.new_context(viewport=size, record_video_dir=str(tmp), record_video_size=size,
                                  device_scale_factor=2 if mobile else 1)
        page = ctx.new_page()

        # 1. Starting the app
        log = startup_log.read_text(encoding="utf-8").splitlines() if startup_log and startup_log.exists() else []
        _terminal(page, ["$ cd source", "$ pip install -r requirements.txt", "$ cp .env.example .env   # then set your API key",
                         "$ streamlit run app.py", *[l for l in log if l.strip()][:8]])
        caption(page, "1. Start the app with the README commands", 3)

        page.goto(url)
        page.locator('.st-key-sb_upload iframe, iframe[title*="sb_bill_upload"]').first.wait_for(timeout=60_000)
        time.sleep(2)
        caption(page, "SadaBill: upload a K-Electric, LESCO or IESCO bill and understand every rupee", 3.5)

        # 2. Upload a bill, image visible
        caption(page, "2. Upload a bill photo", 1)
        frame = page.frame_locator('.st-key-sb_upload iframe, iframe[title*="sb_bill_upload"]').first
        frame.locator("input[type=file]").set_input_files(str(bill))
        page.locator(".sb-pf--ready").wait_for(timeout=60_000)
        time.sleep(1)
        caption(page, f"The bill image is shown on screen ({bill.name}, personal fields already blacked out)", 4)

        # 3. Extracted Level 1 details
        caption(page, "Claude reads the bill; every number after that is computed in Python", 0.5)
        page.locator(".st-key-sb_explain button").click()
        page.locator(".sb-w1").wait_for(timeout=180_000)
        time.sleep(1)
        scroll_to(page, ".sb-w1", 0.5)
        caption(page, "3. Extracted details: amount due, due date and the late amount", 4)
        scroll_to(page, ".sb-wcard", 0.5)
        caption(page, "Where the money goes, and this month's usage against the bill's own history", 4.5)
        page.locator('summary:has-text("Full bill details")').first.click()
        time.sleep(1)
        scroll_to(page, ".sb-sechead:has-text(\"Charges\")", 0.5)
        caption(page, "Every Level 1 field: each charge line and tax line as printed", 4.5)
        scroll_to(page, ".sb-sechead:has-text(\"Totals\")", 0.5)
        caption(page, "Totals, arrears, payable amounts, meter readings and dates", 4.5)

        # 4. Answers to a few questions about the same bill
        page.locator('summary:has-text("Ask a question")').first.click()
        time.sleep(1)
        scroll_to(page, ".stExpander:has-text(\"Ask a question\")", 0.5)
        caption(page, "4. Ask questions in plain words (tap a chip or type your own)", 2.5)
        page.get_by_role("radio", name="Late fee?").click()
        page.locator(".sb-answer[role=status]").wait_for(timeout=120_000)
        scroll_to(page, ".sb-q", 0.5)
        caption(page, "Q: How much extra if I pay late?", 5)
        for q in QUESTIONS_TYPED:
            if not page.get_by_placeholder("Or type your own question").is_visible():
                page.locator('summary:has-text("Ask a question")').first.click()
                time.sleep(0.5)
            box = page.get_by_placeholder("Or type your own question")
            box.scroll_into_view_if_needed()
            box.fill(q)
            time.sleep(0.8)
            page.get_by_role("button", name="Ask", exact=True).click()
            page.locator(".sb-q", has_text=q).wait_for(timeout=120_000)
            scroll_to(page, ".sb-q", 0.5)
            caption(page, f"Q: {q}", 6)
        calc = page.get_by_text("How this was calculated")
        if calc.count():
            calc.first.click()
            time.sleep(0.5)
            caption(page, "Every number in an answer comes from the bill or a logged calculation", 4)

        if bill2:
            page.get_by_role("tab", name="Compare").click()
            time.sleep(1)
            caption(page, "Compare two bills to see what changed and why", 3)

        # 5. Generating level1.csv and level2.csv for the test bills
        page.get_by_role("tab", name="Batch (CSV)").click()
        time.sleep(1)
        caption(page, "5. Generate level1.csv and level2.csv for the 10 test bills", 3)
        if batch:
            page.get_by_role("button", name="Generate results").click()
            page.get_by_text("Done").wait_for(timeout=900_000)
            time.sleep(1)
            caption(page, "Same code as the command line: python run_batch.py (cached reads reused)", 4)
            scroll_to(page, "[data-testid=stDataFrame]", 0.5)
            caption(page, "120 answers written into the official template, format checks passed", 5)
        caption(page, "SadaBill: your electricity bill, explained", 3)
        caption(page, "", 0.5)

        video = page.video
        ctx.close()
        browser.close()
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(video.path(), out)
    print(f"Saved {out}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url", default="http://localhost:8501")
    ap.add_argument("--bill", type=Path, default=REPO / "data" / "train" / "bills" / "KESC_0008.png")
    ap.add_argument("--out", type=Path, default=REPO / "demo" / "sadabill-demo.webm")
    ap.add_argument("--bill2", type=Path, default=None, help="second bill for the compare step (optional)")
    ap.add_argument("--batch", action="store_true")
    ap.add_argument("--mobile", action="store_true")
    ap.add_argument("--startup-log", type=Path, default=None,
                    help="text file with the real `streamlit run app.py` output, shown in the opening terminal shot")
    args = ap.parse_args()
    if not args.bill.exists():
        print(f"Bill not found: {args.bill}. Pass --bill with a path to a training bill image.", file=sys.stderr)
        return 1
    run(args.url, args.bill, args.out, args.batch, args.mobile, args.bill2, args.startup_log)
    return 0


if __name__ == "__main__":
    sys.exit(main())
