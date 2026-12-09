"""Replay recorded legacy traffic against a port, normalise what does not matter, and explain every difference.

    python3 labs/ch14/characterize.py
"""

from __future__ import annotations

import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch14.ports import port_v1, port_v2  # noqa: E402
from ch14.recordings import recordings  # noqa: E402

# Differences the team decided to make on purpose, with who approved them.
APPROVED = {
    "rounding": "credit-note VAT rounds half away from zero, as MDX-1 requires (Arif; decision log)",
    "status 500 -> 422": "an unknown line number is a client error, not a crash (Kolin)",
}


def same_number(a, b) -> bool:
    """Legacy float noise such as -4435.400000000001 is not a difference."""
    return isinstance(a, (int, float)) and isinstance(b, (int, float)) and round(a, 6) == round(b, 6)


def diff(old, new, path: str = "") -> list[str]:
    """Categories of difference between two JSON values."""
    if isinstance(old, dict) and isinstance(new, dict):
        out = [f"missing field {path}{k}" for k in old.keys() - new.keys()]
        out += [f"extra field {path}{k}" for k in new.keys() - old.keys()]
        for k in old.keys() & new.keys():
            out += diff(old[k], new[k], f"{path}{k}.")
        return out
    if isinstance(old, list) and isinstance(new, list):
        return [d for a, b in zip(old, new) for d in diff(a, b, path)] + (["list length"] if len(old) != len(new) else [])
    if same_number(old, new) or old == new:
        return []
    if type(old) is not type(new) and not (isinstance(old, (int, float)) and isinstance(new, (int, float))):
        return [f"type {path.rstrip('.')}"]
    if path == "date.":
        return ["date format"]
    field = path.rstrip(".").split(".")[-1]
    if field in ("vat", "vat_total", "total") and abs(old - new) <= (0.0100001 if field == "vat" else 0.0600001):
        return ["rounding"]                                    # a poisha a line, at most six lines
    return [f"value {path.rstrip('.')}"]


def compare(port) -> dict:
    """Per recording: the difference categories. Unexplained: recordings with any category not approved."""
    by_category, unexplained = Counter(), []
    for rec in recordings():
        today = datetime.strptime(rec["recorded_on"], "%d/%m/%Y").date()       # replay on the recording's own day
        status, body = port(rec["request"], today)
        cats = set(diff(rec["response"], body)) if status == rec["status"] else {f"status {rec['status']} -> {status}"}
        by_category.update(cats)
        if cats - APPROVED.keys():
            unexplained.append(rec["id"])
    return {"recordings": len(recordings()), "unexplained": len(unexplained),
            "categories": dict(sorted(by_category.items(), key=lambda kv: (-kv[1], kv[0])))}


if __name__ == "__main__":
    for name, port in (("port_v1", port_v1), ("port_v2", port_v2)):
        print(name, compare(port))
