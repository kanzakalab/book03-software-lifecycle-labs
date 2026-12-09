"""MDX-1 money rules: VAT per line, rounded half away from zero to the poisha; totals as sums of lines."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

RATES = {"VAT-7B": Decimal("0.15"), "VAT-0X": Decimal("0")}
POISHA = Decimal("0.01")


def net(price: str, qty: int) -> Decimal:
    return Decimal(price) * qty


def line_vat(price: str, qty: int, vat_code: str) -> Decimal:
    return (net(price, qty) * RATES[vat_code]).quantize(POISHA, rounding=ROUND_HALF_UP)


def line_total(price: str, qty: int, vat_code: str) -> Decimal:
    return net(price, qty) + line_vat(price, qty, vat_code)


def money(value: Decimal) -> str:
    """MDX-1 writes money as a string with exactly two decimals."""
    return f"{value.quantize(POISHA, rounding=ROUND_HALF_UP):.2f}"
