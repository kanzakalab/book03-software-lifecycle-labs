"""Five implementations of one ticket, as an assistant might write them. One is right.

The ticket (MDX-1, Meghdut's e-invoice format): VAT is computed per line, rounded half away from
zero to whole poisha (two decimals); a line's total is net plus VAT; the invoice total is the sum of
line totals. Lines coded VAT-0X are exempt. Credit notes use negative quantities.
"""

from __future__ import annotations

import math
from decimal import ROUND_HALF_UP, Decimal

RATES = {"VAT-7B": Decimal("0.15"), "VAT-0X": Decimal("0")}
POISHA = Decimal("0.01")


def correct(lines: list[dict]) -> Decimal:
    total = Decimal("0")
    for ln in lines:
        net = Decimal(ln["price"]) * ln["qty"]
        vat = (net * RATES[ln["vat_code"]]).quantize(POISHA, rounding=ROUND_HALF_UP)
        total += net + vat
    return total


def rounds_once(lines: list[dict]) -> Decimal:
    """Adds up unrounded VAT and rounds once at the end: tidy, and not what MDX-1 says."""
    net = sum(Decimal(ln["price"]) * ln["qty"] for ln in lines)
    vat = sum(Decimal(ln["price"]) * ln["qty"] * RATES[ln["vat_code"]] for ln in lines)
    return net + vat.quantize(POISHA, rounding=ROUND_HALF_UP)


def uses_float(lines: list[dict]) -> Decimal:
    """Floats and Python's round(): binary fractions and round-half-to-even."""
    total = 0.0
    for ln in lines:
        net = float(ln["price"]) * ln["qty"]
        total += net + round(net * float(RATES[ln["vat_code"]]), 2)
    return Decimal(str(round(total, 2)))


def ignores_exemption(lines: list[dict]) -> Decimal:
    """Applies 15% to every line: the ticket's examples never had an exempt line."""
    total = Decimal("0")
    for ln in lines:
        net = Decimal(ln["price"]) * ln["qty"]
        total += net + (net * Decimal("0.15")).quantize(POISHA, rounding=ROUND_HALF_UP)
    return total


def floors_half(lines: list[dict]) -> Decimal:
    """Rounds with floor(x + 0.5): right for positive amounts, wrong for credit notes."""
    total = Decimal("0")
    for ln in lines:
        net = Decimal(ln["price"]) * ln["qty"]
        vat = Decimal(math.floor(net * RATES[ln["vat_code"]] * 100 + Decimal("0.5"))) / 100
        total += net + vat
    return total


CANDIDATES = {"correct": correct, "rounds once": rounds_once, "uses float": uses_float,
              "ignores exemption": ignores_exemption, "floors half": floors_half}
