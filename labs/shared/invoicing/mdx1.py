"""Build and validate MDX-1 documents from the invoicing database."""

from __future__ import annotations

import re
import sqlite3
import unicodedata

from shared.invoicing.money import line_total, line_vat, money, net

MAX_LINES = 500


def build(db: sqlite3.Connection, invoice_no: str) -> dict:
    kind, store, day, original = db.execute(
        "SELECT kind, store_code, invoice_date, original_invoice_no FROM invoices WHERE invoice_no = ?",
        (invoice_no,)).fetchone()
    store_name = db.execute("SELECT store_name FROM stores WHERE store_code = ?", (store,)).fetchone()[0]
    rows = db.execute("SELECT item_name, unit_price, quantity, vat_code FROM lines WHERE invoice_no = ? "
                      "ORDER BY line_no", (invoice_no,)).fetchall()
    lines = [{"item_name": unicodedata.normalize("NFC", name), "quantity": qty, "unit_price": price,
              "vat_code": code, "amount": money(net(price, qty)), "vat": money(line_vat(price, qty, code)),
              "line_total": money(line_total(price, qty, code))} for name, price, qty, code in rows]
    doc = {"document_type": kind, "supplier_invoice_no": invoice_no, "store_code": store,
           "store_name": unicodedata.normalize("NFC", store_name), "invoice_date": day, "lines": lines,
           "total": money(sum(line_total(p, q, c) for _, p, q, c in rows))}
    if original:
        doc["original_invoice_no"] = original
    return doc


def validate(doc: dict) -> list[str]:
    errors = []
    if not re.fullmatch(r"MG-\d{3}", doc.get("store_code", "")):
        errors.append("store_code")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", doc.get("invoice_date", "")):
        errors.append("invoice_date")
    if not 1 <= len(doc.get("lines", [])) <= MAX_LINES:
        errors.append("lines")
    for ln in doc.get("lines", []):
        for f in ("unit_price", "amount", "vat", "line_total"):
            if not re.fullmatch(r"-?\d+\.\d{2}", ln[f]):
                errors.append(f"lines.{f}")
    if doc.get("document_type") == "CREDIT":
        if "original_invoice_no" not in doc:
            errors.append("original_invoice_no")
        if any(ln["quantity"] >= 0 for ln in doc["lines"]):
            errors.append("credit quantities")
    return sorted(set(errors))
