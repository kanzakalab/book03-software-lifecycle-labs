"""MDX-1 billing rules as the assistant wrote them. One of them has a bug the chapter finds."""

from __future__ import annotations

import re
from decimal import ROUND_HALF_UP, Decimal

POISHA = Decimal("0.01")
RATES = {"VAT-15": Decimal("0.15"), "VAT-075": Decimal("0.075"), "VAT-0X": Decimal("0")}
MAX_LINES = 500
SCHEDULE = [0, 30, 120, 600]


def line_vat(qty: int, unit_price: str, code: str) -> Decimal:
    net = Decimal(qty) * Decimal(unit_price)
    return (net * RATES[code]).quantize(POISHA, rounding=ROUND_HALF_UP)


def line_total(qty: int, unit_price: str, code: str) -> Decimal:
    net = (Decimal(qty) * Decimal(unit_price)).quantize(POISHA, rounding=ROUND_HALF_UP)
    return net + line_vat(qty, unit_price, code)


def check_lines(count: int) -> str | None:
    if count < 1:
        return "no lines"
    if count > MAX_LINES:
        return "too many lines"
    return None


def store_code_ok(code: str) -> bool:
    return re.fullmatch(r"MG-\d{3}", code) is not None


def next_action(status: int, attempt: int) -> str:
    """After attempt number `attempt` (0-based) got `status`: 'done', 'retry', or 'hold'."""
    if 400 <= status < 500:
        return "hold"
    if status == 202 or status == 409:
        return "done"
    if attempt < len(SCHEDULE) - 1:
        return "retry"
    return "hold"


def wait_before(attempt: int) -> int:
    return SCHEDULE[attempt]
