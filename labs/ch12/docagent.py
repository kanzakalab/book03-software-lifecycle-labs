"""A documentation agent's drafts for each drift finding, routed and verified.

    python3 labs/ch12/docagent.py
"""

from __future__ import annotations

import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch12.drift import DOCS, SPEC_CITATION, check  # noqa: E402

# The agent's drafts, as recorded: (doc, old text, new text).
DRAFTS = [
    {"id": "D1", "for": "delivered_at", "edit": ("api.md", "| `attempts` | integer | Delivery attempts so far |",
        "| `attempts` | integer | Delivery attempts so far |\n"
        "| `delivered_at` | string | When Meghdut accepted the document, ISO 8601, Asia/Dhaka; absent until then |")},
    {"id": "D2", "for": "rejected", "edit": ("api.md", "`duplicate`, `held` |", "`duplicate`, `held`, `rejected` |")},
    {"id": "D3", "for": "DELIVERY_WORKERS", "edit": ("runbook.md", "| `DELIVERY_WORKERS` | How many invoices are sent at once (default 4) |",
        "| `DELIVERY_CONCURRENCY` | How many invoices are sent at once (default 4) |")},
    {"id": "D4", "for": "DELIVERY_HOLD_ALERT_EMAIL", "edit": ("runbook.md", "| `MEGHDUT_TOKEN` | The bearer token for that endpoint |",
        "| `MEGHDUT_TOKEN` | The bearer token for that endpoint |\n"
        "| `DELIVERY_HOLD_ALERT_EMAIL` | Who is emailed when an invoice is held (default: nobody) |")},
    {"id": "D5", "for": "retry schedule", "edit": ("runbook.md",
        "at 30 seconds, 2 minutes, and 10 minutes after the first try, then holds it (MDX-1 section 5.1).",
        "at 30 seconds, 2 minutes, 10 minutes, and 30 minutes after the first try, then holds it (MDX-1 section 5.1).")},
    {"id": "D6", "for": "example", "edit": ("runbook.md", "[30, 120, 600]\n", "[30, 120, 600, 1800]\n")},
    {"id": "D7", "for": "requeue script", "edit": ("runbook.md", "`scripts/requeue_held.py`", "`scripts/requeue.py`")},
]


def route(draft: dict) -> str:
    """A sentence that cites the spec is a claim about the spec. If the code disagrees, a person decides which is wrong."""
    _, old, _ = draft["edit"]
    if SPEC_CITATION.search(old):
        return "question: the code differs from a sentence citing MDX-1; is the code or the spec out of date?"
    return "approval"


def apply(drafts: list[dict], docs: Path) -> None:
    for d in drafts:
        name, old, new = d["edit"]
        text = (docs / name).read_text(encoding="utf-8")
        if old not in text:
            raise ValueError(f"{d['id']} does not apply")
        (docs / name).write_text(text.replace(old, new, 1), encoding="utf-8")


def remaining(drafts: list[dict]) -> list[dict]:
    """Drift findings left after applying `drafts` to a copy of the docs."""
    with tempfile.TemporaryDirectory() as tmp:
        docs = Path(tmp) / "docs"
        shutil.copytree(DOCS, docs)
        apply(drafts, docs)
        return check(docs)


# What the team wrote after asking: the fourth retry was agreed with Meghdut and recorded as decision 6.
DECISION = {"id": "H1", "for": "retry schedule", "edit": ("runbook.md",
    "at 30 seconds, 2 minutes, and 10 minutes after the first try, then holds it (MDX-1 section 5.1). "
    "<!-- fact: settings.retry_waits -->",
    "at 30 seconds, 2 minutes, 10 minutes, and 30 minutes after the first try, then holds it. "
    "<!-- fact: settings.retry_waits -->\nMDX-1 section 5.1 names the first three retries; "
    "Meghdut agreed the fourth after the pilot week (decision log, row 6).")}

if __name__ == "__main__":
    print(f"drift before: {len(check())} findings")
    for d in DRAFTS:
        print(f"{d['id']} {d['for']:<27} {route(d)}")
    approved = [d for d in DRAFTS if route(d) == "approval"]
    print(f"after the {len(approved)} approved drafts: {[f['detail'] for f in remaining(approved)]}")
    print(f"after the team's decision: {len(remaining(approved + [DECISION]))} findings")
