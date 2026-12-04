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
QUESTIONS = [
    "How much of my bill is taxes?",
    "How much extra will I pay if I pay after the due date?",
    "How does this month's usage compare with my history?",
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


def run(url: str, bill: Path, out: Path, batch: bool, mobile: bool, bill2: Path | None = None) -> None:
    size = {"width": 390, "height": 844} if mobile else {"width": 1280, "height": 800}
    tmp = Path(tempfile.mkdtemp())
    with sync_playwright() as pw:
        # SADABILL_CHROMIUM lets you point at an already installed Chromium instead of `playwright install`.
        browser = pw.chromium.launch(executable_path=os.environ.get("SADABILL_CHROMIUM") or None)
        ctx = browser.new_context(viewport=size, record_video_dir=str(tmp), record_video_size=size,
                                  device_scale_factor=2 if mobile else 1)
        page = ctx.new_page()
        page.goto(url)
        page.get_by_text("Your electricity bill, explained").wait_for(timeout=60_000)
        caption(page, "SadaBill: upload an electricity bill and understand every rupee", 4)

        caption(page, "Upload a K-Electric, LESCO or IESCO bill photo", 1)
        page.set_input_files("input[type=file]", str(bill))
        time.sleep(2.5)
        caption(page, "Claude reads the bill; all maths is done in Python", 0.5)
        page.get_by_role("button", name="Read this bill").click()
        page.get_by_text("Payable by due date").wait_for(timeout=180_000)
        time.sleep(1)

        scroll_to(page, ".sb-balance", 0.5)
        caption(page, "Amount due, units, and arithmetic checks at the top", 3)
        scroll_to(page, ".sb-dates", 0.5)
        caption(page, "Key dates: when to pay and when the late fee starts", 4)
        scroll_to(page, ".sb-card", 0.5)
        caption(page, "The bill in one card: charges, taxes, arrears, late amount", 3.5)
        scroll_to(page, ".sb-rows:has(.sb-why)", 0.5)
        caption(page, "Every charge and tax, line by line (credits in green)", 3)
        page.locator(".sb-why summary").first.click()
        caption(page, "Tap any line for a plain explanation in English and Urdu", 4)
        if page.locator("[data-testid='stVegaLiteChart'], [data-testid='stArrowVegaLiteChart']").count():
            scroll_to(page, "[data-testid='stVegaLiteChart'], [data-testid='stArrowVegaLiteChart']", 0.5)
            caption(page, "12-month usage history, as printed on the bill", 3.5)

        scroll_to(page, "text=Ask about this bill", 0.5)
        caption(page, "Ask questions in plain words", 2)
        for q in QUESTIONS:
            page.get_by_role("button", name=q).click()
            time.sleep(1)
            page.get_by_role("button", name="Ask", exact=True).click()
            page.locator(".sb-q", has_text=q).wait_for(timeout=120_000)
            scroll_to(page, ".sb-q", 0.5)
            caption(page, f"Q: {q}", 4.5)
        expander = page.get_by_text("How this was calculated")
        if expander.count():
            expander.first.click()
            caption(page, "Every number shows how it was calculated", 4)

        if bill2:
            page.get_by_role("tab", name="Compare two bills").click()
            time.sleep(1)
            caption(page, "Compare two bills to see what changed and why", 1)
            inputs = page.locator("input[type=file]")
            inputs.nth(1).set_input_files(str(bill))
            time.sleep(2)
            inputs.nth(2).set_input_files(str(bill2))
            time.sleep(2)
            page.get_by_role("button", name="Read both bills").click()
            page.locator(".sb-table").wait_for(timeout=240_000)
            scroll_to(page, ".sb-answer[role=status]", 0.5)
            caption(page, "What changed, and the line that drove it, all computed in Python", 5)
            scroll_to(page, ".sb-table", 0.5)
            caption(page, "Every charge and tax side by side", 4)

        page.get_by_role("tab", name="Generate results (batch)").click()
        time.sleep(1)
        caption(page, "Batch mode writes level1.csv and level2.csv from the challenge templates", 4)
        if batch:
            page.get_by_role("button", name="Generate results").click()
            page.get_by_text("Done").wait_for(timeout=900_000)
            caption(page, "Same code as the command line: python run_batch.py", 4)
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
    args = ap.parse_args()
    if not args.bill.exists():
        print(f"Bill not found: {args.bill}. Pass --bill with a path to a training bill image.", file=sys.stderr)
        return 1
    run(args.url, args.bill, args.out, args.batch, args.mobile, args.bill2)
    return 0


if __name__ == "__main__":
    sys.exit(main())
