"""Metamorphic relations: change the input in a known way and check how the output must change.
No expected answers needed, but every relation must come from the spec, not from intuition.

    python3 labs/ch00/metamorphic.py
"""

from __future__ import annotations

import random
import sys
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch00.candidates import CANDIDATES, correct  # noqa: E402
from ch00.oracles import Impl, random_invoice  # noqa: E402


def reorder(inv: list[dict]) -> tuple[list[dict], callable]:
    """Reversing the lines leaves the total unchanged."""
    return list(reversed(inv)), lambda before: before


def add_exempt(inv: list[dict]) -> tuple[list[dict], callable]:
    """Adding an exempt line of 123.45 adds exactly 123.45."""
    extra = {"price": "123.45", "qty": 1, "vat_code": "VAT-0X"}
    return inv + [extra], lambda before: before + Decimal("123.45")


def split_units(inv: list[dict]) -> tuple[list[dict], callable]:
    """Splitting every line into lines of quantity one leaves the total unchanged (or does it?)."""
    units = [dict(ln, qty=1 if ln["qty"] > 0 else -1) for ln in inv for _ in range(abs(ln["qty"]))]
    return units, lambda before: before


RELATIONS = {"reorder lines": reorder, "add exempt line": add_exempt, "split into units": split_units}


def holds(impl: Impl, relation, n: int = 500, seed: int = 3) -> float:
    """Share of random invoices on which the relation holds for this implementation."""
    rng = random.Random(seed)
    ok = 0
    for _ in range(n):
        inv = random_invoice(rng, credit=rng.random() < 0.3)
        changed, expect = relation(inv)
        ok += impl(changed) == expect(impl(inv))
    return round(ok / n, 3)


def table() -> dict[str, dict[str, float]]:
    return {name: {r: holds(impl, fn) for r, fn in RELATIONS.items()} for name, impl in CANDIDATES.items()}


if __name__ == "__main__":
    t = table()
    print(f"{'candidate':<19}" + "".join(f"{r:>18}" for r in RELATIONS))
    for name, row in t.items():
        print(f"{name:<19}" + "".join(f"{v:>18.1%}" for v in row.values()))
