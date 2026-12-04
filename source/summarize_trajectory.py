"""Write trajectory/summary.md from trajectory/llm_calls.jsonl (calls, tokens and time per purpose and model)."""

from __future__ import annotations

import json
from collections import defaultdict

from sadabill.config import get_settings

if __name__ == "__main__":
    log_dir = get_settings().log_dir
    path = log_dir / "llm_calls.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()] if path.exists() else []
    agg: dict[tuple[str, str], dict[str, float]] = defaultdict(lambda: {"calls": 0, "errors": 0, "in": 0, "out": 0, "secs": 0.0})
    for r in rows:
        a = agg[(r.get("purpose", "?"), r.get("model", "?"))]
        a["calls"] += 1
        a["errors"] += 1 if r.get("error") else 0
        usage = r.get("usage") or {}
        a["in"] += usage.get("input_tokens") or 0
        a["out"] += usage.get("output_tokens") or 0
        a["secs"] += r.get("elapsed_s") or 0
    lines = ["# LLM call summary", "", f"{len(rows)} calls logged.", "",
             "| Purpose | Model | Calls | Errors | Input tokens | Output tokens | Total seconds |",
             "|---|---|---|---|---|---|---|"]
    for (purpose, model), a in sorted(agg.items()):
        lines.append(f"| {purpose} | {model} | {a['calls']} | {a['errors']} | {a['in']} | {a['out']} | {a['secs']:.0f} |")
    log_dir.mkdir(parents=True, exist_ok=True)
    (log_dir / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
