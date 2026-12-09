"""The invoice-preview component in three versions: the library's current one, the assistant's
regenerated one, and the reviewed fix. Each renders an MDX-1 document as HTML."""

from __future__ import annotations

from html import escape

from shared.invoicing.db import connect, seed  # noqa: F401  (used by callers)


def has_bangla(text: str) -> bool:
    return any("ঀ" <= ch <= "৿" for ch in text)


def lang(text: str) -> str:
    return ' lang="bn"' if has_bangla(text) else ""


CSS_BASE = ".muted { color: #5f6368; } .total { color: #202124; } body { background: #ffffff; }"


def baseline(doc: dict) -> str:
    rows = "".join(
        f'<tr><td{lang(ln["item_name"])}>{escape(ln["item_name"])}</td><td class="num">{ln["quantity"]}</td>'
        f'<td class="num">{ln["unit_price"]}</td><td>{ln["vat_code"]}</td><td class="num">{ln["vat"]}</td>'
        f'<td class="num">{ln["line_total"]}</td></tr>' for ln in doc["lines"])
    return (f'<style>{CSS_BASE}</style><section aria-labelledby="mdx1-h">'
            f'<h2 id="mdx1-h">MDX-1 preview: {escape(doc["supplier_invoice_no"])}</h2>'
            f'<p class="muted">Store <span{lang(doc["store_name"])}>{escape(doc["store_name"])}</span>'
            f' ({doc["store_code"]}), {doc["invoice_date"]}</p>'
            f'<table><caption>Lines sent to Meghdut</caption><thead><tr><th scope="col">Item</th>'
            f'<th scope="col">Qty</th><th scope="col">Unit price</th><th scope="col">VAT code</th>'
            f'<th scope="col">VAT</th><th scope="col">Line total</th></tr></thead><tbody>{rows}</tbody></table>'
            f'<p class="total"><strong>Total BDT {doc["total"]}</strong></p>'
            f'<button type="button" aria-label="Copy MDX-1 JSON">Copy</button></section>')


CSS_AI = ".muted { color: #b0b4ba; } .total { color: #202124; } body { background: #ffffff; }"


def assistant(doc: dict) -> str:
    """Regenerated from the design mock: looks the same, built from divs."""
    rows = "".join(
        f'<div class="row"><div class="cell"><span>{escape(ln["item_name"])}</span></div>'
        f'<div class="cell"><span>{ln["quantity"]}</span></div><div class="cell"><span>{ln["unit_price"]}</span></div>'
        f'<div class="cell"><span>{ln["vat_code"]}</span></div><div class="cell"><span>{ln["vat"]}</span></div>'
        f'<div class="cell"><span>{ln["line_total"]}</span></div></div>' for ln in doc["lines"])
    return (f'<style>{CSS_AI}</style><div class="card">'
            f'<h4>MDX-1 preview: {escape(doc["supplier_invoice_no"])}</h4>'
            f'<p class="muted">Store {escape(doc["store_name"])} ({doc["store_code"]}), {doc["invoice_date"]}</p>'
            f'<div class="grid">{rows}</div>'
            f'<p class="total"><strong>Total BDT {doc["total"]}</strong></p>'
            f'<button type="button"><svg viewBox="0 0 16 16"></svg></button></div>')


def fixed(doc: dict) -> str:
    """The assistant's version after the audit: the baseline's structure with the new card styling."""
    return baseline(doc).replace(f"<style>{CSS_BASE}</style>", f"<style>{CSS_BASE} .card {{ border-radius: 8px; }}</style>")


VERSIONS = {"baseline": baseline, "assistant": assistant, "fixed": fixed}
