"""Four ways to check a candidate, from the ticket's own examples to a comparison with the old system."""

from __future__ import annotations

import inspect
import random
from decimal import Decimal
from typing import Callable

from ch00.candidates import correct

Impl = Callable[[list[dict]], Decimal]

# The three examples written in the ticket: ordinary amounts, all taxable, all positive.
EXAMPLES = [
    ([{"price": "1000.00", "qty": 1, "vat_code": "VAT-7B"}], Decimal("1150.00")),
    ([{"price": "1500.00", "qty": 2, "vat_code": "VAT-7B"}], Decimal("3450.00")),
    ([{"price": "12000.00", "qty": 1, "vat_code": "VAT-7B"},
      {"price": "250.00", "qty": 4, "vat_code": "VAT-7B"}], Decimal("14950.00")),
]


def random_invoice(rng: random.Random, credit: bool = False) -> list[dict]:
    lines = []
    for _ in range(rng.randint(1, 6)):
        price = f"{rng.randint(1, 50_000) / 100:.2f}"
        qty = rng.randint(1, 9) * (-1 if credit else 1)
        lines.append({"price": price, "qty": qty, "vat_code": rng.choice(["VAT-7B", "VAT-7B", "VAT-0X"])})
    return lines


def examples(impl: Impl) -> bool:
    """Passes when every example in the ticket gives the expected total."""
    return all(impl(lines) == want for lines, want in EXAMPLES)


def properties(impl: Impl, n: int = 500, seed: int = 1) -> bool:
    """Rules any correct answer obeys, checked on random invoices, with no reference answer at all."""
    rng = random.Random(seed)
    for _ in range(n):
        inv = random_invoice(rng)
        exempt = [dict(ln, vat_code="VAT-0X") for ln in inv]
        credit = [dict(ln, qty=-ln["qty"]) for ln in inv]
        net = sum(Decimal(ln["price"]) * ln["qty"] for ln in inv)
        if impl(exempt) != net:                     # an exempt invoice carries no VAT
            return False
        if impl(credit) != -impl(inv):              # a full credit note cancels its invoice exactly
            return False
    return True


def differential(impl: Impl, n: int = 1000, seed: int = 2) -> bool:
    """Same answer as the reference (the billing system's own rule) on random invoices, credits included."""
    rng = random.Random(seed)
    return all(impl(inv) == correct(inv) for inv in
               (random_invoice(rng, credit=rng.random() < 0.3) for _ in range(n)))


def static(impl: Impl) -> bool:
    """Money is never a float: a one-line review rule, applied by reading the source."""
    return "float(" not in inspect.getsource(impl)


ORACLES = {"ticket examples": examples, "properties": properties, "differential": differential,
           "static rule": static}


def first_difference(impl: Impl, n: int = 1000, seed: int = 2) -> int | None:
    """How many random invoices the comparison needs before this candidate disagrees: rare bugs need many."""
    rng = random.Random(seed)
    for i in range(1, n + 1):
        inv = random_invoice(rng, credit=rng.random() < 0.3)
        if impl(inv) != correct(inv):
            return i
    return None


def disagreement_rate(impl: Impl, n: int = 1000, seed: int = 2) -> float:
    """Share of random invoices on which this candidate gives a different total from the reference."""
    rng = random.Random(seed)
    invoices = [random_invoice(rng, credit=rng.random() < 0.3) for _ in range(n)]
    return sum(impl(inv) != correct(inv) for inv in invoices) / n
