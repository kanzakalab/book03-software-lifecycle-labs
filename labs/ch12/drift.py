"""Find documentation that no longer matches the code: API fields, configuration, anchored facts, examples, paths.

    python3 labs/ch12/drift.py
"""

from __future__ import annotations

import contextlib
import doctest
import importlib
import io
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
CODE, DOCS = HERE / "code", HERE / "docs"
CONTRACT = HERE.parent / "ch03" / "contract_v1_1.json"
SPEC_CITATION = re.compile(r"\(MDX-1 section [\d.]+\)")
UNITS = {"second": 1, "seconds": 1, "minute": 60, "minutes": 60, "hour": 3600, "hours": 3600}


def finding(doc: str, line: int, kind: str, detail: str, text: str) -> dict:
    return {"doc": doc, "line": line, "kind": kind, "detail": detail, "cites spec": bool(SPEC_CITATION.search(text))}


def lines(name: str, docs: Path = DOCS) -> list[str]:
    return (docs / name).read_text(encoding="utf-8").splitlines()


def api_fields(docs: Path = DOCS) -> list[dict]:
    """Every field and status value in the contract is documented, and nothing documented is missing from it."""
    doc = lines("api.md", docs)
    props = json.loads(CONTRACT.read_text(encoding="utf-8"))["components"]["schemas"]["Document"]["properties"]
    rows = {m.group(1): (i, ln) for i, ln in enumerate(doc, 1) if (m := re.match(r"\| `(\w+)` \|", ln))}
    out = [finding("api.md", 0, "api", f"field {f} is not documented", "") for f in props if f not in rows]
    out += [finding("api.md", i, "api", f"documented field {f} is not in the contract", ln)
            for f, (i, ln) in rows.items() if f not in props]
    if "status" in rows:
        i, ln = rows["status"]
        out += [finding("api.md", i, "api", f"status value {v} is not documented", ln)
                for v in props["status"]["enum"] if f"`{v}`" not in ln]
    return out


def config(docs: Path = DOCS) -> list[dict]:
    """Environment variables the code reads, against the runbook's configuration table."""
    code = "\n".join(p.read_text(encoding="utf-8") for p in CODE.rglob("*.py"))
    read = set(re.findall(r"os\.environ(?:\.get\(|\[)\"(\w+)\"", code))
    doc = lines("runbook.md", docs)
    rows = {m.group(1): (i, ln) for i, ln in enumerate(doc, 1) if (m := re.match(r"\| `([A-Z_]+)` \|", ln))}
    out = [finding("runbook.md", 0, "config", f"{v} is read by the code and not documented", "") for v in sorted(read - rows.keys())]
    out += [finding("runbook.md", i, "config", f"{v} is documented and not read by the code", ln)
            for v, (i, ln) in rows.items() if v not in read]
    return out


def numbers(sentence: str) -> list[int]:
    """Numbers in a sentence, durations in seconds, ignoring spec section references."""
    sentence = SPEC_CITATION.sub("", sentence)
    return [int(n) * UNITS.get(unit or "", 1) for n, unit in re.findall(r"\b(\d+)\s*(seconds?|minutes?|hours?)?\b", sentence)]


def facts(docs: Path = DOCS) -> list[dict]:
    """Sentences anchored with <!-- fact: module.name --> must state the code's value."""
    sys.path.insert(0, str(CODE))
    out = []
    for name in ("runbook.md", "api.md"):
        for i, ln in enumerate(lines(name, docs), 1):
            if m := re.search(r"<!-- fact: (\w+)\.(\w+) -->", ln):
                value = getattr(importlib.import_module(m.group(1)), m.group(2))
                value = value() if callable(value) else value
                expected = value if isinstance(value, list) else [value]
                if numbers(ln.split("<!--")[0]) != expected:
                    out.append(finding(name, i, "fact", f"says {numbers(ln.split('<!--')[0])}, code has {expected}", ln))
    return out


def examples(docs: Path = DOCS) -> list[dict]:
    """Run every >>> example in the docs against the code."""
    sys.path.insert(0, str(CODE))
    out = []
    for name in ("runbook.md", "api.md"):
        with contextlib.redirect_stdout(io.StringIO()):
            result = doctest.testfile(str(docs / name), module_relative=False, report=False)
        if result.failed:
            line = next(i for i, ln in enumerate(lines(name, docs), 1) if ln.startswith(">>>"))
            out.append(finding(name, line, "example", f"{result.failed} of {result.attempted} example lines fail", ""))
    return out


def paths(docs: Path = DOCS) -> list[dict]:
    """Files the docs tell a reader to open or run must exist."""
    out = []
    for name in ("runbook.md", "api.md"):
        for i, ln in enumerate(lines(name, docs), 1):
            for p in re.findall(r"`([\w/]+\.(?:py|json|md))`", ln):
                if not (CODE / p).exists():
                    out.append(finding(name, i, "path", f"{p} does not exist", ln))
    return out


DETECTORS = [api_fields, config, facts, examples, paths]


def check(docs: Path = DOCS) -> list[dict]:
    return [f for detector in DETECTORS for f in detector(docs)]


if __name__ == "__main__":
    for f in check():
        spec = "  [cites the spec]" if f["cites spec"] else ""
        print(f"{f['doc']}:{f['line']:<3} {f['kind']:<8} {f['detail']}{spec}")
