"""The invoicing service's database: SQLite, the same tables the chapters change and query."""

from __future__ import annotations

import random
import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS stores (store_code TEXT PRIMARY KEY, store_name TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS invoices (
  invoice_no TEXT PRIMARY KEY, kind TEXT NOT NULL CHECK (kind IN ('INVOICE', 'CREDIT')),
  store_code TEXT NOT NULL REFERENCES stores(store_code), invoice_date TEXT NOT NULL,
  original_invoice_no TEXT);
CREATE TABLE IF NOT EXISTS lines (
  invoice_no TEXT NOT NULL REFERENCES invoices(invoice_no), line_no INTEGER NOT NULL,
  item_name TEXT NOT NULL, unit_price TEXT NOT NULL, quantity INTEGER NOT NULL, vat_code TEXT NOT NULL,
  PRIMARY KEY (invoice_no, line_no));
CREATE TABLE IF NOT EXISTS deliveries (
  invoice_no TEXT PRIMARY KEY, status TEXT NOT NULL, attempts INTEGER NOT NULL DEFAULT 0,
  last_code INTEGER, updated_at TEXT);
"""

ITEMS = ["Rice 25 kg", "Soybean oil 5 L", "Lentils 1 kg", "Tea 400 g", "Sugar 1 kg", "Flour 2 kg",
         "Notebook", "Detergent 1 kg", "Baby formula", "School bag"]


def connect(path: str | Path = ":memory:") -> sqlite3.Connection:
    db = sqlite3.connect(str(path))
    db.executescript(SCHEMA)
    return db


def seed(db: sqlite3.Connection, invoices: int = 60, seed: int = 11) -> None:
    """Meghdut stores and a month of invoices, some exempt lines, a few credit notes."""
    rng = random.Random(seed)
    stores = [(f"MG-{i:03d}", f"Meghdut Store {i}") for i in range(1, 25)]
    db.executemany("INSERT OR IGNORE INTO stores VALUES (?, ?)", stores)
    for n in range(1, invoices + 1):
        no = f"INV-{n:05d}"
        store = rng.choice(stores)[0]
        db.execute("INSERT INTO invoices VALUES (?, 'INVOICE', ?, ?, NULL)", (no, store, f"2026-07-{1 + n % 28:02d}"))
        for ln in range(1, rng.randint(2, 8)):
            exempt = ITEMS.index(item := rng.choice(ITEMS)) in (8, 9)    # baby formula, school bags
            db.execute("INSERT INTO lines VALUES (?, ?, ?, ?, ?, ?)",
                       (no, ln, item, f"{rng.randint(50, 250000) / 100:.2f}", rng.randint(1, 12),
                        "VAT-0X" if exempt else "VAT-7B"))
    for k, n in enumerate((3, 17, 42), start=1):
        orig = f"INV-{n:05d}"
        cn = f"CN-{k:05d}"
        store, day = db.execute("SELECT store_code, invoice_date FROM invoices WHERE invoice_no = ?", (orig,)).fetchone()
        db.execute("INSERT INTO invoices VALUES (?, 'CREDIT', ?, ?, ?)", (cn, store, day, orig))
        ln = db.execute("SELECT item_name, unit_price, quantity, vat_code FROM lines WHERE invoice_no = ? "
                        "ORDER BY line_no LIMIT 1", (orig,)).fetchone()
        db.execute("INSERT INTO lines VALUES (?, 1, ?, ?, ?, ?)", (cn, ln[0], ln[1], -ln[2], ln[3]))
    db.commit()
