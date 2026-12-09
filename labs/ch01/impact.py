"""When the partner's document changes: which requirements, criteria, and tests to revisit.
And a check that non-functional requirements carry numbers someone can measure.

    python3 labs/ch01/impact.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch01.specs import HERE, ambiguity_report, reviewed, sections  # noqa: E402


def changed_sections(old: str, new: str) -> list[str]:
    a, b = sections(old), sections(new)
    return sorted(s for s in a.keys() | b.keys() if a.get(s) != b.get(s))


def impact(old: str, new: str, specs: list[dict]) -> list[tuple[str, str, str, list[str]]]:
    """(section, ticket, requirement, tests to revisit) for every requirement sourced to a changed section."""
    changed = changed_sections(old, new)
    out = []
    for s in specs:
        for r in s["requirements"]:
            if r["source"] in changed:
                tests = [f"test_{c['id'].lower()}_{r['id'].lower()}" for c in s["criteria"] if c["req"] == r["id"]]
                out.append((r["source"], s["ticket"], r["id"], tests))
    return out


# ---- non-functional requirements -----------------------------------------------------------
NFR_DRAFTS = {   # what the assistant drafted for the integration as a whole
    "N1": "The export must be fast.",
    "N2": "Delivery handles 40,000 documents a month, and 3,000 in the busiest hour.",
    "N3": "Each document is delivered to Meghdut within 5 minutes of the invoice being issued.",
    "N4": "The integration should be highly available.",
    "N5": "95% of documents are accepted by Meghdut within 2 minutes of issue, measured daily.",
}
NUMBER_UNIT = r"\d[\d,]*\s*(?:%|ms|s\b|seconds?|minutes?|hours?|documents?)"


def nfr_problems(text: str) -> list[str]:
    low = text.lower()
    problems = []
    if not re.search(NUMBER_UNIT, low):
        problems.append("no number with a unit")
    if re.search(r"within|under|latency|delivered", low) and not re.search(r"\d+%|p9\d|every|each .* measured", low):
        problems.append("a time limit with no share of documents (p95? all?) or way to measure it")
    if re.search(r"\bshould\b|highly|fast\b|quickly", low):
        problems.append("a word that does not say how much")
    return problems


if __name__ == "__main__":
    old = (HERE / "mdx1_excerpt.md").read_text(encoding="utf-8")
    new = (HERE / "mdx1_v1_1_excerpt.md").read_text(encoding="utf-8")
    print("changed sections:", ", ".join(changed_sections(old, new)))
    for sec, ticket, req, tests in impact(old, new, reviewed()):
        print(f"  {sec}  {ticket} {req}: {', '.join(tests)}")
    print(f"ambiguity findings: version 1.0 {len(ambiguity_report(old))}, version 1.1 {len(ambiguity_report(new))}")
    print("\nnon-functional requirements:")
    for nid, text in NFR_DRAFTS.items():
        print(f"  {nid}  {'; '.join(nfr_problems(text)) or 'ok'}")
