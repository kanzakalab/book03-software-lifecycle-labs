"""Check AI-drafted specs before anyone builds on them, and ask the partner about the spec's gaps.

    python3 labs/ch01/specs.py
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).parent
VAGUE = ("promptly", "as appropriate", "quickly", "reasonable", "correctly", "properly", "fast",
         "user-friendly", "etc", "as needed")


@dataclass(frozen=True)
class Finding:
    where: str          # a spec section, or a ticket and requirement/criterion id
    kind: str
    detail: str


# ---- the partner's spec ------------------------------------------------------------------
def sections(text: str) -> dict[str, str]:
    """Section number -> body, from '## 4.2 Title' headings."""
    out, current = {}, None
    for line in text.splitlines():
        m = re.match(r"^## (\d+\.\d+) ", line)
        if m:
            current = m.group(1)
            out[current] = ""
        elif current:
            out[current] += line + " "
    return {k: v.strip() for k, v in out.items()}


def ambiguity_report(text: str) -> list[Finding]:
    """Wording that two careful readers could implement differently: each becomes a question."""
    found = []
    for sec, body in sections(text).items():
        for sentence in re.split(r"(?<=\.)\s+", body):
            low = sentence.lower()
            for word in VAGUE:
                if re.search(rf"\b{re.escape(word)}\b", low):
                    found.append(Finding(sec, "vague", f"'{word}' in: {sentence}"))
            if "and/or" in low:
                found.append(Finding(sec, "and/or", sentence))
            if re.search(r"\bshould\b", low):
                found.append(Finding(sec, "should", f"required or optional? {sentence}"))
            m = re.search(r"\bthe (\w+) of (?:a|the) (\w+) is the \1 of", low)
            if m:
                found.append(Finding(sec, "circular", f"'{m.group(1)}' is defined by itself: {sentence}"))
    return found


# ---- drafted specs -------------------------------------------------------------------------
CASES = {   # cases a spec with this tag must test, and words that show a criterion tests it
    "money": {"exempt line": r"vat-0x|exempt", "credit note": r"credit|negative",
              "half-poisha rounding": r"half|\.005|\.125"},
    "delivery": {"timeout": r"timeout|times out", "duplicate (409)": r"409|duplicate",
                 "rejection (4xx)": r"\b4\d\d\b|reject"},
    "text": {"decomposed input": r"decomposed|nfd|nfc", "Bangla": r"bangla"},
}

FACTS = [   # statements that contradict a fact in the MDX-1 excerpt, and the section that says so
    (r"dd/mm/yyyy|mm/dd/yyyy", "3.2", "dates are YYYY-MM-DD"),
    (r"positive quantit", "4.2", "credit notes use negative quantities"),
    (r"round(?:ed|ing)? once|on the (?:invoice |document )?total", "4.2", "VAT is rounded per line"),
    (r"delivery date", "3.2", "go-live is decided by invoice_date"),
]


def criterion_text(c: dict) -> str:
    return f"Given {c['given']}, when {c['when']}, then {c['then']}"


def untestable(c: dict) -> str | None:
    if not all(c.get(k) for k in ("given", "when", "then")):
        return "missing given, when, or then"
    then = c["then"].lower()
    vague = [w for w in VAGUE if re.search(rf"\b{re.escape(w)}\b", then)]
    if vague:
        return f"'then' is vague ({', '.join(vague)})"
    if not re.search(r"\d|\"|\b[a-z]+_[a-z_]+\b|\b(?:accepted|rejected|refused)\b", c["then"]):
        return "'then' names no value a test could compare"
    return None


def check_spec(spec: dict, ticket: dict, known_sections: set[str]) -> list[Finding]:
    t = spec["ticket"]
    reqs = {r["id"]: r for r in spec["requirements"]}
    found = []
    for c in spec["criteria"]:
        if (why := untestable(c)):
            found.append(Finding(f"{t} {c['id']}", "untestable", why))
        if c["req"] not in reqs:
            found.append(Finding(f"{t} {c['id']}", "untraced", f"tests unknown requirement {c['req']}"))
    covered = {c["req"] for c in spec["criteria"]}
    for rid, r in reqs.items():
        if rid not in covered:
            found.append(Finding(f"{t} {rid}", "untraced", f"no acceptance criterion: {r['text']}"))
        if r["source"] != "ticket" and r["source"] not in known_sections:
            found.append(Finding(f"{t} {rid}", "ungrounded", f"source '{r['source']}': {r['text']}"))
    text = " ".join([r["text"] for r in spec["requirements"]] + [criterion_text(c) for c in spec["criteria"]]).lower()
    for pattern, sec, fact in FACTS:
        if re.search(pattern, text):
            found.append(Finding(t, "conflict", f"contradicts section {sec}: {fact}"))
    for nums in re.findall(r"more than (\d+) lines", text):
        if int(nums) != 500:
            found.append(Finding(t, "conflict", f"contradicts section 4.1: at most 500 lines, not {nums}"))
    criteria = " ".join(criterion_text(c) for c in spec["criteria"]).lower()
    for tag in ticket["tags"]:
        for case, pattern in CASES[tag].items():
            if not re.search(pattern, criteria):
                found.append(Finding(t, "missing case", f"no criterion covers: {case}"))
    return found


def load() -> tuple[str, dict[str, dict], list[dict]]:
    text = (HERE / "mdx1_excerpt.md").read_text(encoding="utf-8")
    tickets = {t["id"]: t for t in json.loads((HERE / "tickets.json").read_text(encoding="utf-8"))["tickets"]}
    drafts = json.loads((HERE / "drafts.json").read_text(encoding="utf-8"))["specs"]
    return text, tickets, drafts


def review(drafts: list[dict] | None = None) -> list[Finding]:
    text, tickets, default = load()
    known = set(sections(text))
    return [f for s in (drafts or default) for f in check_spec(s, tickets[s["ticket"]], known)]


# ---- from criteria to test stubs --------------------------------------------------------
def stubs(spec: dict) -> str:
    """A test file with one skipped test per criterion, so the trace exists before the code does."""
    name = spec["ticket"].replace("-", "")
    lines = ["import unittest", "", "", f"class Test{name}(unittest.TestCase):"]
    for c in spec["criteria"]:
        lines += [f"    def test_{c['id'].lower()}_{c['req'].lower()}(self):",
                  f"        \"\"\"{spec['ticket']} {c['req']} {c['id']}: {criterion_text(c)}.\"\"\"",
                  "        self.skipTest('not implemented yet')", ""]
    return "\n".join(lines)


def trace_matrix(drafts: list[dict]) -> list[tuple[str, str, list[str]]]:
    """(ticket, requirement, criteria that test it): the table a reviewer reads first."""
    return [(s["ticket"], r["id"], [c["id"] for c in s["criteria"] if c["req"] == r["id"]])
            for s in drafts for r in s["requirements"]]


def write_stubs(specs: list[dict], directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "test_mdx1_specs.py"
    path.write_text("\n\n".join(stubs(s) for s in specs) + "\n", encoding="utf-8")
    return path


def reviewed() -> list[dict]:
    return json.loads((HERE / "reviewed.json").read_text(encoding="utf-8"))["specs"]


if __name__ == "__main__":
    import sys
    if len(sys.argv) == 3 and sys.argv[1] == "--stubs":
        print(write_stubs(reviewed(), Path(sys.argv[2])))
        raise SystemExit
    text, _, drafts = load()
    print("Questions for Meghdut (ambiguity report on the MDX-1 excerpt):")
    for f in ambiguity_report(text):
        print(f"  {f.where:<5} {f.kind:<9} {f.detail[:78]}")
    print("\nFindings on the drafted specs:")
    for f in review():
        print(f"  {f.where:<10} {f.kind:<13} {f.detail[:62]}")
    print(f"\nFindings on the reviewed specs: {len(review(reviewed()))}")
