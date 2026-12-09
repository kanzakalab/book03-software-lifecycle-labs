"""Boundary examples generated from the spec's facts: the values on each side of every limit.
Where the spec is silent, the expected verdict is a question, not a guess.

    python3 labs/ch01/boundaries.py
"""

from __future__ import annotations

import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch01.specs import criterion_text, reviewed  # noqa: E402

ASK = "ask Meghdut"

# field: [(value, verdict from MDX-1, or ASK where the spec does not say)]
BOUNDARIES = {
    "store_code (3.1)": [("MG-000", "valid"), ("MG-999", "valid"), ("MG-42", "invalid"), ("MG-1000", "invalid"),
                         ("mg-042", ASK), (" MG-042", ASK)],
    "line count (4.1)": [(0, "invalid"), (1, "valid"), (500, "valid"), (501, "invalid")],
    "money string (4.2)": [("1.50", "valid"), ("1.5", "invalid"), ("1.505", "invalid"), ("-0.02", "valid"),
                           ("1,000.00", ASK), ("+1.50", ASK)],
    "invoice_date (3.2)": [("2026-07-01", "valid"), ("2026-7-1", "invalid"), ("2026-02-30", "invalid"),
                           ("2026-07-01T00:00:00+06:00", ASK)],
}


def valid_store(v: str) -> bool:
    return re.fullmatch(r"MG-\d{3}", v) is not None


def valid_money(v: str) -> bool:
    return re.fullmatch(r"-?\d+\.\d{2}", v) is not None


def valid_date(v: str) -> bool:
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
        return False
    try:
        date.fromisoformat(v)
        return True
    except ValueError:
        return False


VALIDATORS = {"store_code (3.1)": valid_store, "line count (4.1)": lambda n: 1 <= n <= 500,
              "money string (4.2)": valid_money, "invoice_date (3.2)": valid_date}


def disagreements() -> list[tuple[str, object, str]]:
    """Boundary examples where a strict reading of the rule disagrees with the listed verdict."""
    out = []
    for field, cases in BOUNDARIES.items():
        for value, verdict in cases:
            if verdict != ASK and (VALIDATORS[field](value) != (verdict == "valid")):
                out.append((field, value, verdict))
    return out


def pattern(field: str, value: object) -> str:
    """A count only counts as covered when a criterion says that many lines, not any number."""
    if field.startswith("line count"):
        return rf"\b{value} lines?\b"
    return rf"(?<![\w.-]){re.escape(str(value))}(?![\w.])"


def coverage(specs: list[dict]) -> dict[str, list]:
    """Which boundary values some acceptance criterion already uses, which it does not, and the questions."""
    text = " ".join(criterion_text(c) for s in specs for c in s["criteria"])
    covered, missing, questions = [], [], []
    for field, cases in BOUNDARIES.items():
        for value, verdict in cases:
            if verdict == ASK:
                questions.append((field, value))
            elif re.search(pattern(field, value), text):
                covered.append((field, value))
            else:
                missing.append((field, value))
    return {"covered": covered, "missing": missing, "questions": questions}


if __name__ == "__main__":
    c = coverage(reviewed())
    n = sum(len(v) for v in BOUNDARIES.values())
    print(f"boundary examples: {n}; covered by a criterion {len(c['covered'])}; "
          f"missing {len(c['missing'])}; questions {len(c['questions'])}")
    for field, value in c["missing"]:
        print(f"  missing   {field:<20} {value!r}")
    for field, value in c["questions"]:
        print(f"  question  {field:<20} {value!r}")
    print("validator disagreements:", disagreements() or "none")
