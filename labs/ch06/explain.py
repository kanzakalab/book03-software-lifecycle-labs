"""Read the query plan before and after an index, instead of trusting index advice.

    python3 labs/ch06/explain.py
"""

from __future__ import annotations

import random
import sqlite3

QUERY = ("SELECT invoice_no FROM invoices WHERE store_code = ? AND invoice_date BETWEEN ? AND ? "
         "ORDER BY invoice_date")
ARGS = ("MG-042", "2026-07-01", "2026-07-31")

INDEXES = {
    "no index": None,
    "assistant's advice: invoice_date": "CREATE INDEX inv_date ON invoices (invoice_date)",
    "store_code, then invoice_date": "CREATE INDEX inv_store_date ON invoices (store_code, invoice_date)",
}


def invoices(n: int = 50_000, seed: int = 3) -> sqlite3.Connection:
    rng = random.Random(seed)
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE invoices (invoice_no TEXT PRIMARY KEY, store_code TEXT, invoice_date TEXT)")
    db.executemany("INSERT INTO invoices VALUES (?, ?, ?)",
                   ((f"INV-{i:06d}", f"MG-{rng.randint(1, 240):03d}",
                     f"2026-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}") for i in range(n)))
    return db


def plan(db: sqlite3.Connection) -> list[str]:
    return [row[-1] for row in db.execute("EXPLAIN QUERY PLAN " + QUERY, ARGS)]


def compare() -> dict[str, list[str]]:
    out = {}
    for name, ddl in INDEXES.items():
        db = invoices()
        if ddl:
            db.execute(ddl)
        out[name] = plan(db)
        assert db.execute(QUERY, ARGS).fetchall() == invoices().execute(QUERY, ARGS).fetchall()
    return out


def rows_read() -> dict[str, int]:
    """Rows each plan has to read: the whole table, the month, or only the store's month."""
    db = invoices()
    month = db.execute("SELECT count(*) FROM invoices WHERE invoice_date BETWEEN ? AND ?", ARGS[1:]).fetchone()[0]
    hits = len(db.execute(QUERY, ARGS).fetchall())
    total = db.execute("SELECT count(*) FROM invoices").fetchone()[0]
    return dict(zip(INDEXES, (total, month, hits)))


if __name__ == "__main__":
    reads = rows_read()
    for name, steps in compare().items():
        print(f"{name}: reads about {reads[name]:,} rows")
        for s in steps:
            print(f"    {s}")
