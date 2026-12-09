"""Recorded traffic from the legacy credit-note preview: 200 request/response pairs.

In the story these were captured at the monolith's load balancer over a week. In the lab they are produced by
`legacy()`, a line-by-line Python transcription of CreditNoteController.php using the same IEEE double arithmetic
PHP uses, so the lab needs no PHP. A null `$line` in PHP is a fatal error; Laravel answers 500 "Server Error".
"""

from __future__ import annotations

import math
import random

INVOICES = {}
_rng = random.Random(14)
for _n in range(40):
    INVOICES[f"INV-{_n:05d}"] = {
        "store_code": f"MG-{_rng.randint(1, 240):03d}",
        "lines": {i: {"unit_price": _rng.randint(5, 90000) / 100, "quantity": _rng.randint(1, 12),
                      "rate": 0.0 if _rng.random() < 0.1 else 0.15} for i in range(1, _rng.randint(2, 6) + 1)},
    }


def legacy(request: dict, today: str) -> tuple[int, dict]:
    """CreditNoteController::preview, transcribed. `today` is the recording date, d/m/Y."""
    invoice = INVOICES.get(request["invoice_no"])
    if invoice is None:
        return 404, {"error": "Invoice not found"}
    out, vat_total, total = [], 0, 0
    for l in request["lines"]:
        line = invoice["lines"].get(l["line_no"])
        if line is None:
            return 500, {"message": "Server Error"}
        if l["qty"] > line["quantity"]:
            return 422, {"error": "Quantity exceeds invoiced"}
        net = -l["qty"] * line["unit_price"]
        vat = math.floor(net * line["rate"] * 100 + 0.5) / 100
        out.append({"line_no": l["line_no"], "qty": -l["qty"], "net": net, "vat": vat})
        vat_total += vat
        total += net + vat
    return 200, {"invoice_no": request["invoice_no"], "store_code": invoice["store_code"], "date": today,
                 "lines": out, "vat_total": vat_total, "total": total}


def recordings(n: int = 200, seed: int = 41) -> list[dict]:
    rng, out = random.Random(seed), []
    for i in range(n):
        no = rng.choice(list(INVOICES)) if rng.random() > 0.03 else "INV-99999"
        lines = INVOICES.get(no, {"lines": {1: {"quantity": 1}}})["lines"]
        picked = rng.sample(sorted(lines), rng.randint(1, len(lines)))
        req = {"invoice_no": no, "lines": [{"line_no": ln, "qty": rng.randint(1, lines[ln]["quantity"])} for ln in picked]}
        if rng.random() < 0.03:
            req["lines"][0]["qty"] += 20
        if rng.random() < 0.03:
            req["lines"].append({"line_no": 9, "qty": 1})
        today = f"{(i % 7) + 13:02d}/04/2026"
        status, body = legacy(req, today)
        out.append({"id": f"R{i:03d}", "recorded_on": today, "request": req, "status": status, "response": body})
    return out
