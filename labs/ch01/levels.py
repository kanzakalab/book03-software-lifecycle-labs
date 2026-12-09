"""How much checking each ticket gets: Chapter 0's three levels, decided from the spec, in writing.

    python3 labs/ch01/levels.py
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch01.specs import HERE, reviewed  # noqa: E402

LEVELS = {
    1: ("money, contracts, data", ["reference or reconciliation", "properties", "money lint", "named human gate"]),
    2: ("behaviour users depend on", ["tests with measured strength", "review"]),
    3: ("everything else", ["automatic gates", "quick review"]),
}
SIGNALS = [   # (level, words in the spec that put a ticket there), checked in this order
    (2, r"report|\bpage\b|panel|email"),   # shows or summarizes data; sends nothing to Meghdut
    (1, r"\bvat\b|amount|total|credit|quantit|supplier_invoice_no|store_code|store_name|invoice_date|split"),
]


def level_of(spec: dict, tags: list[str]) -> int:
    text = " ".join([r["text"] for r in spec["requirements"]] + [c["then"] for c in spec["criteria"]]).lower()
    if "money" in tags or "delivery" in tags:
        return 1
    for level, pattern in SIGNALS:
        if re.search(pattern, text):
            return level
    return 3


def plan() -> list[tuple[str, int, list[str]]]:
    tickets = {t["id"]: t for t in json.loads((HERE / "tickets.json").read_text(encoding="utf-8"))["tickets"]}
    return [(s["ticket"], (lv := level_of(s, tickets[s["ticket"]]["tags"])), LEVELS[lv][1]) for s in reviewed()]


if __name__ == "__main__":
    for ticket, level, gates in plan():
        print(f"{ticket}  level {level} ({LEVELS[level][0]}): {', '.join(gates)}")
