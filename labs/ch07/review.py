"""Measure review bots against labelled diffs: precision, recall, and comments per diff.

    python3 labs/ch07/review.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch07.diffs import DIFFS, GENERALIST, HELD_OUT  # noqa: E402

BY_ID = {d["id"]: d for d in DIFFS}
ISSUES = {(d["id"], ln, cat) for d in DIFFS for ln, cat in d["issues"]}


def score(comments: list[tuple], diffs: list[dict] = DIFFS) -> dict[str, float]:
    """A comment is right if a labelled issue has the same diff, line, and category."""
    issues = {(d["id"], ln, cat) for d in diffs for ln, cat in d["issues"]}
    hits = {(d, ln, cat) for d, ln, cat, *_ in comments} & issues
    tp = sum((d, ln, cat) in issues for d, ln, cat, *_ in comments)
    n = len(comments)
    return {"comments": n, "right": tp, "false positives": n - tp,
            "precision": round(tp / n, 2) if n else 0.0, "recall": round(len(hits) / len(issues), 2),
            "false-positive rate": round((n - tp) / n, 2) if n else 0.0,
            "comments per diff": round(n / len(diffs), 2)}


# ---- specialists: each looks for one kind of problem, and must quote the line it means ----------------
def specialist(category: str, pattern: str, message: str):
    rx = re.compile(pattern)

    def review(diff: dict) -> list[tuple]:
        return [(diff["id"], i, category, message, line) for i, line in enumerate(diff["lines"], 1) if rx.search(line)]
    return review


SPECIALISTS = {
    "money": specialist("money", r"\bfloat\(|\bround\(", "money computed as a float or with round()"),
    "time": specialist("time", r"\.now\(\)|strptime\(.*%d/%m/%Y", "naive or non-ISO time"),
    "security": specialist("security", r"f\"SELECT|f'SELECT|['\"]mg_live_|phone", "injection, secret, or personal data"),
    "concurrency": specialist("concurrency", r"^\s+transport\(|cache\[\w+\] = ", "effect after an unguarded read"),
    "errors": specialist("errors", r"except Exception|requests\.post\((?!.*timeout)", "swallowed error or no timeout"),
    "domain": specialist("domain", r"code != 202|size=1000|'ascii', 'ignore'|%d/%m/%Y", "breaks an MDX-1 rule"),
    "tests": specialist("tests", r"if doc\['document_type'\] == 'CREDIT'", "new branch with no test"),
}


def run_specialists(names=None, diffs: list[dict] = DIFFS) -> list[tuple]:
    out = []
    for name, review in SPECIALISTS.items():
        if names is None or name in names:
            for d in diffs:
                out += review(d)
    return out


def with_evidence(comments: list[tuple]) -> list[tuple]:
    """Drop comments that point at a line the diff does not have: a reviewer must quote what it means."""
    return [c for c in comments if 1 <= c[1] <= len(BY_ID[c[0]]["lines"])]


def without_style(comments: list[tuple]) -> list[tuple]:
    """The team's linters own style; the bot is told not to comment on it."""
    return [c for c in comments if c[2] not in ("style", "performance")]


def per_specialist() -> dict[str, dict]:
    return {name: score([c for c in run_specialists([name])]) for name in SPECIALISTS}


if __name__ == "__main__":
    print("generalist, as recorded      ", score(GENERALIST))
    print("generalist, evidence + no style", score(without_style(with_evidence(GENERALIST))))
    print("specialists, tuning diffs    ", score(run_specialists()))
    print("specialists, held-out diffs  ", score(run_specialists(diffs=HELD_OUT), HELD_OUT))
    for name, s in per_specialist().items():
        print(f"  {name:<12} precision {s['precision']:.2f}  comments {s['comments']}")
