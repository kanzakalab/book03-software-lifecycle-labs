"""Two Python ports of the credit-note preview, both written with an assistant from CreditNoteController.php.

port_v1: the assistant's first port, from the PHP alone.
port_v2: after characterization tests: the legacy contract kept, two approved fixes made.
"""

from __future__ import annotations

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from ch14.recordings import INVOICES

POISHA = Decimal("0.01")


def _vat(net: Decimal, rate: float) -> Decimal:
    return (net * Decimal(str(rate))).quantize(POISHA, rounding=ROUND_HALF_UP)


def port_v1(request: dict, today: date) -> tuple[int, dict]:
    invoice = INVOICES.get(request["invoice_no"])
    if invoice is None:
        return 404, {"error": "Invoice not found"}
    out, vat_total, total = [], Decimal(0), Decimal(0)
    for l in request["lines"]:
        line = invoice["lines"].get(l["line_no"])
        if line is None:
            return 422, {"error": f"Unknown line {l['line_no']}"}
        if l["qty"] > line["quantity"]:
            return 422, {"error": "Quantity exceeds invoiced"}
        net = -l["qty"] * Decimal(str(line["unit_price"]))
        vat = _vat(net, line["rate"])
        out.append({"line_no": l["line_no"], "qty": -l["qty"], "net": f"{net:.2f}", "vat": f"{vat:.2f}"})
        vat_total += vat
        total += net + vat
    return 200, {"invoice_no": request["invoice_no"], "store_code": invoice["store_code"], "date": today.isoformat(),
                 "currency": "BDT", "lines": out, "vat_total": f"{vat_total:.2f}", "total": f"{total:.2f}"}


def port_v2(request: dict, today: date) -> tuple[int, dict]:
    invoice = INVOICES.get(request["invoice_no"])
    if invoice is None:
        return 404, {"error": "Invoice not found"}
    out, vat_total, total = [], Decimal(0), Decimal(0)
    for l in request["lines"]:
        line = invoice["lines"].get(l["line_no"])
        if line is None:
            return 422, {"error": f"Unknown line {l['line_no']}"}          # approved fix: was a 500
        if l["qty"] > line["quantity"]:
            return 422, {"error": "Quantity exceeds invoiced"}
        net = -l["qty"] * Decimal(str(line["unit_price"]))
        vat = _vat(net, line["rate"])                                          # approved fix: half away from zero
        out.append({"line_no": l["line_no"], "qty": -l["qty"], "net": float(net), "vat": float(vat)})
        vat_total += vat
        total += net + vat
    return 200, {"invoice_no": request["invoice_no"], "store_code": invoice["store_code"],
                 "date": today.strftime("%d/%m/%Y"), "lines": out, "vat_total": float(vat_total), "total": float(total)}
