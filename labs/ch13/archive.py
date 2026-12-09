"""Meghdut's archive request: re-send a year of issued invoices as MDX-1 documents. The assistant's backfill,
the reconciliation that stopped it, and the backfill that shipped.

    python3 labs/ch13/archive.py
"""

from __future__ import annotations

import random
import sqlite3
import sys
import tempfile
from collections import Counter
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from shared.invoicing.money import POISHA, RATES, line_vat, money  # noqa: E402

MONTHS = [f"M{m:02d}" for m in range(1, 13)]          # the twelve months before the archive request, oldest first
PER_MONTH = 2000

SCHEMA = """
CREATE TABLE invoices (invoice_no TEXT PRIMARY KEY, month TEXT, store_code TEXT, vat_total TEXT, total TEXT);
CREATE TABLE lines (invoice_no TEXT, line_no INTEGER, unit_price TEXT, quantity INTEGER, vat_code TEXT);
CREATE INDEX lines_by_invoice ON lines (invoice_no, line_no);
"""


def issued_vat(lines: list[tuple[str, int, str]]) -> Decimal:
    """How Ledgerline's invoices have always computed VAT: unrounded per line, rounded once on the total (Chapter 0)."""
    return sum(Decimal(p) * q * RATES[c] for p, q, c in lines).quantize(POISHA, rounding=ROUND_HALF_UP)


def per_line_vat(lines: list[tuple[str, int, str]]) -> Decimal:
    """MDX-1's rule, as the new invoicing code computes it."""
    return sum(line_vat(p, q, c) for p, q, c in lines)


def invoices(months: list[str], rule, seed: int = 3) -> sqlite3.Connection:
    """2,000 invoices a month, one to six lines each, a few credit notes, VAT computed by `rule`."""
    rng, db = random.Random(seed), sqlite3.connect(":memory:")
    db.executescript(SCHEMA)
    for month in months:
        for n in range(PER_MONTH):
            no, sign = f"INV-{month}-{n:05d}", -1 if rng.random() < 0.02 else 1
            lines = [(f"{rng.randint(10, 500000) / 100:.2f}", sign * rng.randint(1, 20),
                      "VAT-0X" if rng.random() < 0.1 else "VAT-7B") for _ in range(rng.randint(1, 6))]
            db.executemany("INSERT INTO lines VALUES (?, ?, ?, ?, ?)", [(no, i, *ln) for i, ln in enumerate(lines, 1)])
            vat = rule(lines)
            db.execute("INSERT INTO invoices VALUES (?, ?, ?, ?, ?)", (no, month, f"MG-{rng.randint(1, 240):03d}",
                       money(vat), money(sum(Decimal(p) * q for p, q, _ in lines) + vat)))
    db.commit()
    return db


def production() -> sqlite3.Connection:
    """A year of invoices as issued, and printed, and filed."""
    return invoices(MONTHS, issued_vat)


def staging() -> sqlite3.Connection:
    """Staging's invoices were created by the new invoicing code's test fixtures, not copied from production."""
    return invoices(MONTHS[-2:], per_line_vat, seed=8)


def lines_of(db: sqlite3.Connection, no: str) -> list[tuple]:
    return db.execute("SELECT line_no, unit_price, quantity, vat_code FROM lines WHERE invoice_no = ? ORDER BY line_no",
                      (no,)).fetchall()


def backfill_assistant(db: sqlite3.Connection, write: bool = True) -> dict[str, dict]:
    """The assistant's backfill: builds each document with the trusted money module, and 'keeps the database
    consistent with what Meghdut receives' by writing the recomputed totals back."""
    docs = {}
    for (no,) in db.execute("SELECT invoice_no FROM invoices ORDER BY invoice_no").fetchall():
        lines = [{"line_no": ln, "vat": line_vat(p, q, c), "net": Decimal(p) * q} for ln, p, q, c in lines_of(db, no)]
        vat = sum(l["vat"] for l in lines)
        docs[no] = {"lines": [l["vat"] for l in lines], "vat_total": money(vat),
                    "total": money(sum(l["net"] for l in lines) + vat)}
        if write:
            db.execute("UPDATE invoices SET vat_total = ?, total = ? WHERE invoice_no = ?",
                       (docs[no]["vat_total"], docs[no]["total"], no))
    return docs


def allocate(lines: list[tuple], issued: Decimal) -> list[Decimal]:
    """Per-line VAT that sums exactly to the VAT that was issued: MDX-1's per-line amounts, with the poisha
    difference given one at a time to the taxable lines whose rounding moved them furthest (largest remainder)."""
    exact = [Decimal(p) * q * RATES[c] for _, p, q, c in lines]
    vats = [e.quantize(POISHA, rounding=ROUND_HALF_UP) for e in exact]
    gap = int((issued - sum(vats)) / POISHA)
    step = POISHA if gap > 0 else -POISHA
    remainder = [e - v for e, v in zip(exact, vats)]          # positive: rounded down; negative: rounded up
    taxable = [i for i, (_, _, _, c) in enumerate(lines) if RATES[c]]
    order = sorted(taxable, key=lambda i: -remainder[i] if gap > 0 else remainder[i])
    for i in order[:abs(gap)]:
        vats[i] += step
    return vats


def backfill_issued(db: sqlite3.Connection) -> dict[str, dict]:
    """The backfill that shipped: every document carries the totals as issued; recomputes no total, writes nothing."""
    docs = {}
    for no, issued, total in db.execute("SELECT invoice_no, vat_total, total FROM invoices ORDER BY invoice_no").fetchall():
        lines = lines_of(db, no)
        vats = allocate(lines, Decimal(issued))
        vat = sum(vats)
        docs[no] = {"lines": vats, "vat_total": money(vat),
                    "total": money(sum(Decimal(p) * q for _, p, q, _ in lines) + vat)}
    return docs


def reconcile(db: sqlite3.Connection, docs: dict[str, dict]) -> dict:
    """Every document's totals against the invoice as issued. A money backfill ships at zero."""
    wrong, by_month, poisha = 0, Counter(), 0
    for no, month, vat_total, total in db.execute("SELECT invoice_no, month, vat_total, total FROM invoices"):
        if docs[no]["total"] != total or docs[no]["vat_total"] != vat_total:
            wrong += 1
            by_month[month] += 1
            poisha += abs(int((Decimal(docs[no]["total"]) - Decimal(total)) / POISHA))
    return {"invoices": len(docs), "wrong": wrong, "poisha off": poisha, "months with errors": len(by_month)}


def read_only(db: sqlite3.Connection, folder: str) -> sqlite3.Connection:
    """The archive job's connection: a copy of the snapshot opened read-only, as its database role is in production."""
    path = Path(folder) / "snapshot.db"
    with sqlite3.connect(path) as target:
        db.backup(target)
    target.close()
    return sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)


def gate(result: dict) -> str:
    return "go" if result["wrong"] == 0 else f"stop: {result['wrong']} invoices would differ from what was issued"


if __name__ == "__main__":
    prod, stage = production(), staging()
    print("staging, assistant's backfill:", reconcile(stage, backfill_assistant(stage, write=False)))
    result = reconcile(prod, backfill_assistant(prod, write=False))
    print("production snapshot, assistant's backfill (dry run):", result)
    print("gate:", gate(result))
    docs = backfill_issued(prod)
    moved = sum(d["lines"] != a for d, a in zip(docs.values(), (x["lines"] for x in backfill_assistant(prod, write=False).values())))
    print("production snapshot, issued totals with allocated lines:", reconcile(prod, docs), f"lines adjusted in {moved} invoices")
    with tempfile.TemporaryDirectory() as tmp:
        ro = read_only(prod, tmp)
        try:
            backfill_assistant(ro)
        except sqlite3.OperationalError as e:
            print("assistant's backfill on a read-only connection:", e)
        ro.close()
