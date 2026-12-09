"""Group failed runs by a normalised signature and rank the groups.

    python3 labs/ch09/triage.py
"""

from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch09.history import runs  # noqa: E402

NOISE = [
    (re.compile(r"\d{4}-\d{2}-\d{2}"), "<date>"),
    (re.compile(r"[\w/]+\.py:\d+"), "<file>:<line>"),
    (re.compile(r"\b[\w-]+ [\d.]+ does not satisfy >=[\d.]+"), "<pkg> <old> does not satisfy >=<new>"),
]


def signature(run: dict) -> str:
    """What stays the same when the same failure happens again: the job and the log, minus dates, files, versions."""
    text = run["log"]
    for rx, placeholder in NOISE:
        text = rx.sub(placeholder, text)
    return f"{run['job']}: {text}"


def groups(history: list[dict]) -> list[tuple[str, int, float]]:
    """(signature, failures, share that passed when simply rerun), most frequent first."""
    count = Counter(signature(r) for r in history)
    reruns = Counter(signature(r) for r in history if r["passed_on_rerun"])
    return [(sig, n, round(reruns[sig] / n, 2)) for sig, n in count.most_common()]


if __name__ == "__main__":
    history = runs()
    ranked = groups(history)
    print(f"{len(history)} failed runs, {len(ranked)} signatures")
    for sig, n, rerun in ranked[:5]:
        print(f"{n:>3}  rerun passes {rerun:.0%}  {sig}")
    top3 = sum(n for _, n, _ in ranked[:3])
    print(f"top three: {top3} of {len(history)} ({top3 / len(history):.0%})")
