"""Check a design record: its shape, its claims against the model, and its components against the constraints.

    python3 labs/ch02/adr.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch02.options import CONSTRAINTS, evaluate, violations  # noqa: E402

HERE = Path(__file__).parent
REQUIRED = ["Context", "Constraints", "Options considered", "Decision", "Components", "Claims", "Consequences"]


def parse(text: str) -> dict:
    heads = dict(re.findall(r"^(Status|Date|Decider): (.*)$", text, re.M))
    parts = dict(re.findall(r"^## (.+?)\n(.*?)(?=^## |\Z)", text, re.M | re.S))
    bullets = {k: re.findall(r"^- (.+)$", v, re.M) for k, v in parts.items()}
    return {"heads": heads, "sections": parts, "bullets": bullets}


def chosen(adr: dict) -> str | None:
    m = re.match(r"\s*([A-D])\.", adr["sections"].get("Decision", ""))
    options = adr["bullets"].get("Options considered", [])
    if m:
        return next((o for o in options if o.startswith(m.group(1) + ".")), None)
    return options[0] if len(options) == 1 else None


def check(text: str) -> list[str]:
    adr = parse(text)
    problems = [f"missing section: {s}" for s in REQUIRED if s not in adr["sections"]]
    if not adr["heads"].get("Decider") or "none" in adr["heads"].get("Decider", ""):
        problems.append("no named decider")
    if len(adr["bullets"].get("Options considered", [])) < 3:
        problems.append("fewer than three options considered")
    results = evaluate()
    option = chosen(adr)
    if option in results:
        broken = violations(results)[option]
        problems += [f"chosen option breaks a constraint: {b}" for b in broken]
        worst = {m: max(s[m] for s in results[option].values()) for m in CONSTRAINTS}
        for claim in adr["bullets"].get("Claims", []):
            metric, _, value = claim.rpartition(": ")
            if metric in worst and float(value) < worst[metric]:
                problems.append(f"claim '{metric}: {value}' is optimistic; the model says {worst[metric]}")
            elif metric not in worst:
                problems.append(f"claim '{metric}' cannot be checked against the model")
    for comp in adr["bullets"].get("Components", []):
        if not any(c in comp for c in CONSTRAINTS):
            problems.append(f"component not justified by a constraint: {comp.split(':')[0]}")
    return problems


if __name__ == "__main__":
    for name in ("adr_draft.md", "adr_final.md"):
        problems = check((HERE / name).read_text(encoding="utf-8"))
        print(f"{name}: {len(problems)} problem(s)")
        for p in problems:
            print(f"  - {p}")
