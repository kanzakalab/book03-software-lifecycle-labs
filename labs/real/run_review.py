"""Chapter 7 on real tools: a real model reviews the chapter's twenty labelled diffs and its held-out set.

The lab's generalist comments are recorded and its specialists are patterns. Here a real model does both jobs:
as a generalist (one prompt per diff, every category allowed) and as specialists (one prompt per diff per
category, "report only <category> problems"). Each reply is JSON comments with a line and a category, scored by
the chapter's own score(): right only if a labelled issue has the same diff, line, and category. The model gets
the MDX-1 excerpt, as the team's bot did.

    python3 labs/real/run_review.py          # needs Ollama; writes labs/real/measured_review.json
"""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.request
from pathlib import Path

LABS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LABS))

from ch07.diffs import DIFFS, HELD_OUT  # noqa: E402
from ch07.review import score, without_style  # noqa: E402

URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
MODEL = os.environ.get("REVIEW_MODEL", "qwen2.5:7b-instruct")
OUT = Path(__file__).with_name("measured_review.json")
CATEGORIES = ["money", "time", "security", "concurrency", "errors", "domain", "tests", "style", "performance"]
SPEC = (LABS / "ch01" / "mdx1_excerpt.md").read_text(encoding="utf-8")


def ask(system: str, diff: dict) -> list[tuple]:
    numbered = "\n".join(f"{i}: {line}" for i, line in enumerate(diff["lines"], 1))
    body = {"model": MODEL, "stream": False, "format": "json", "options": {"temperature": 0, "seed": 7, "num_predict": 400},
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": f"Diff {diff['id']} (added lines, numbered):\n{numbered}"}]}
    req = urllib.request.Request(f"{URL}/api/chat", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as resp:
        text = json.loads(resp.read())["message"]["content"]
    try:
        items = json.loads(text).get("comments", [])
    except (ValueError, AttributeError):
        return []
    out = []
    for c in items if isinstance(items, list) else []:
        if isinstance(c, dict) and str(c.get("line", "")).isdigit() and c.get("category") in CATEGORIES:
            out.append((diff["id"], int(c["line"]), c["category"], str(c.get("message", ""))[:200]))
    return out


def generalist_prompt() -> str:
    return ("You review Python code changes for Ledgerline's MDX-1 integration. The specification:\n" + SPEC +
            "\nReport real problems only. Reply with JSON: {\"comments\": [{\"line\": <number>, \"category\": <one of "
            + ", ".join(CATEGORIES) + ">, \"message\": <one sentence>}]}. Reply {\"comments\": []} if the change is fine.")


def specialist_prompt(category: str) -> str:
    return ("You review Python code changes for Ledgerline's MDX-1 integration. The specification:\n" + SPEC +
            f"\nReport only problems of the category '{category}', nothing else. Reply with JSON: {{\"comments\": "
            f"[{{\"line\": <number>, \"category\": \"{category}\", \"message\": <one sentence>}}]}}, or {{\"comments\": []}}.")


def main() -> dict:
    result = {"model": MODEL}
    for name, diffs in (("tuning diffs", DIFFS), ("held-out diffs", HELD_OUT)):
        gen = [c for d in diffs for c in ask(generalist_prompt(), d)]
        spec = [c for cat in CATEGORIES[:7] for d in diffs for c in ask(specialist_prompt(cat), d)]
        result[name] = {"generalist": score(gen, diffs),
                        "generalist, evidence + no style": score(without_style(with_evidence_for(gen, diffs)), diffs),
                        "specialists": score(spec, diffs)}
        print(name, json.dumps(result[name]), flush=True)
    OUT.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    return result


def with_evidence_for(comments: list[tuple], diffs: list[dict]) -> list[tuple]:
    """with_evidence() for any diff set: drop comments on a line the diff does not have."""
    by_id = {d["id"]: d for d in diffs}
    return [c for c in comments if 1 <= c[1] <= len(by_id[c[0]]["lines"])]


if __name__ == "__main__":
    main()
