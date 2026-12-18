"""Accessibility audit: open the app (stubbed reader), read a bill, ask nothing, and run axe-core on each state.

Dev-only. Needs Playwright with Chromium and a local copy of axe-core (npm i axe-core):
    streamlit run tools/preview_stub.py --server.headless true &          # in one terminal
    python tools/a11y_audit.py --axe node_modules/axe-core/axe.min.js       # in another
Exits non-zero if axe finds serious or critical WCAG 2.x A/AA problems in SadaBill's own markup.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

SOURCE = Path(__file__).resolve().parents[1]
TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]


def audit(page: Page, axe_js: str, name: str) -> list[dict]:
    page.add_script_tag(content=axe_js)
    result = page.evaluate("tags => axe.run(document, {runOnly: {type: 'tag', values: tags}})", TAGS)
    found = []
    for v in result["violations"]:
        nodes = [n["target"] for n in v["nodes"]]
        found.append({"state": name, "id": v["id"], "impact": v["impact"], "help": v["help"], "nodes": nodes[:5],
                      "count": len(nodes)})
    return found


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:8501")
    ap.add_argument("--axe", required=True, help="path to axe.min.js")
    ap.add_argument("--bill", default=str(SOURCE.parent / "data" / "train" / "bills" / "KESC_0004.png"))
    ap.add_argument("--mobile", action="store_true", help="audit at iPhone 13 size")
    args = ap.parse_args()
    axe_js = Path(args.axe).read_text(encoding="utf-8")
    problems: list[dict] = []
    with sync_playwright() as p:
        exe = os.environ.get("CHROMIUM_PATH")
        browser = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()
        ctx = browser.new_context(**(p.devices["iPhone 13"] if args.mobile else {"viewport": {"width": 1280, "height": 900}}))
        page = ctx.new_page()
        page.goto(args.url)
        page.locator(".st-key-sb_upload").wait_for(timeout=60_000)
        problems += audit(page, axe_js, "start")
        # The uploader lives in a component iframe (it sends the photo over the websocket).
        page.frame_locator(".st-key-sb_upload iframe, iframe[title*='sb_bill_upload']").first \
            .locator("input[type=file]").set_input_files(args.bill)
        page.locator(".sb-af-hero").wait_for(timeout=60_000)  # reading starts on upload
        page.wait_for_timeout(1500)
        page.get_by_text("All charges, readings and the bill photo").click()
        page.wait_for_timeout(800)
        problems += audit(page, axe_js, "results")
        page.locator(".st-key-sb_ask_bar button").click()  # the chat panel
        page.locator("[data-testid=stDialog] [role=dialog]").wait_for(timeout=30_000)
        page.locator("[data-testid=stDialog]").get_by_text("Why so high?").first.click()
        page.locator(".sb-bub-me").wait_for(timeout=30_000)
        page.wait_for_timeout(800)
        problems += audit(page, axe_js, "chat")
        browser.close()
    for pr in problems:
        print(json.dumps(pr, ensure_ascii=False))
    bad = [pr for pr in problems if pr["impact"] in ("serious", "critical")]
    print(f"{len(problems)} rule(s) flagged, {len(bad)} serious or critical.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
