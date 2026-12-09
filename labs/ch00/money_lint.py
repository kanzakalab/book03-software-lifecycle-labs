"""A lint for money code, written with Python's ast module: rules a reviewer should not have to remember.

    python3 labs/ch00/money_lint.py
"""

from __future__ import annotations

import ast
import inspect
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch00.candidates import CANDIDATES  # noqa: E402

BANNED_CALLS = {"float": "money is never a float", "round": "round() is half-to-even; use Decimal.quantize",
                "floor": "floor is not a rounding rule", "ceil": "ceil is not a rounding rule"}
ALLOWED_IMPORTS = {"decimal", "datetime", "zoneinfo", "billing", "shared"}


def call_name(node: ast.Call) -> str | None:
    f = node.func
    return f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else None


def lint(source: str) -> list[tuple[int, str]]:
    """(line, problem) for each rule broken in a piece of money code."""
    problems = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Call):
            name = call_name(node)
            if name in BANNED_CALLS:
                problems.append((node.lineno, f"{name}(): {BANNED_CALLS[name]}"))
            if name == "now" and not node.args and not node.keywords:
                problems.append((node.lineno, "now() without a time zone: invoice dates are Asia/Dhaka"))
            if name == "quantize" and not any(k.arg == "rounding" for k in node.keywords):
                problems.append((node.lineno, "quantize() without an explicit rounding mode"))
        if isinstance(node, ast.Constant) and isinstance(node.value, float):
            problems.append((node.lineno, f"float literal {node.value}: write Decimal(\"{node.value}\")"))
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            mods = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""]
            for m in mods:
                if m.split(".")[0] not in ALLOWED_IMPORTS:
                    problems.append((node.lineno, f"import {m}: not on the billing allowlist"))
    return sorted(problems)


DRIFT = '''
import requests
from datetime import datetime
from decimal import Decimal

def send(doc):
    doc["sent_at"] = datetime.now().isoformat()
    total = Decimal(doc["total"]).quantize(Decimal("0.01"))
    return requests.post("https://edi.example/mdx1", json=doc, timeout=10)
'''


def candidate_report() -> dict[str, list[str]]:
    return {name: list(dict.fromkeys(p for _, p in lint(inspect.getsource(impl))))
            for name, impl in CANDIDATES.items()}


if __name__ == "__main__":
    for name, problems in candidate_report().items():
        print(f"{name:<19} {'; '.join(problems) or 'clean'}")
    print("\nan assistant's delivery helper:")
    for line, p in lint(DRIFT):
        print(f"  line {line}: {p}")
