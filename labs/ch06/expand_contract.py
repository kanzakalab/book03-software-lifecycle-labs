"""Expand, backfill, verify, switch, contract: a column change on a busy table, with every step checked.

    python3 labs/ch06/expand_contract.py
"""

from __future__ import annotations

import random
import sqlite3
from decimal import Decimal

ROWS, BATCH = 100_000, 1_000


def busy_table(rows: int = ROWS, seed: int = 5, path: str = ":memory:") -> sqlite3.Connection:
    """A lines table with prices stored the old way, as text with two decimals."""
    rng = random.Random(seed)
    db = sqlite3.connect(path, timeout=30)
    db.execute("CREATE TABLE lines (id INTEGER PRIMARY KEY, invoice_no TEXT, unit_price TEXT, quantity INTEGER)")
    db.executemany("INSERT INTO lines (invoice_no, unit_price, quantity) VALUES (?, ?, ?)",
                   ((f"INV-{i // 4:06d}", f"{rng.randint(1, 2_500_000) / 100:.2f}", rng.randint(1, 12))
                    for i in range(rows)))
    db.commit()
    return db


def expand(db: sqlite3.Connection) -> None:
    db.execute("ALTER TABLE lines ADD COLUMN unit_price_poisha INTEGER")      # new, empty, nullable
    db.commit()


def poisha(text: str) -> int:
    """The exact conversion: Decimal, never a float."""
    return int(Decimal(text) * 100)


def backfill_assistant(db: sqlite3.Connection) -> int:
    """The assistant's backfill: one statement, and a float on the way."""
    with db:
        cur = db.execute("UPDATE lines SET unit_price_poisha = CAST(CAST(unit_price AS REAL) * 100 AS INTEGER)")
    return cur.rowcount


def backfill_batches(db: sqlite3.Connection, batch: int = BATCH) -> list[int]:
    """Batches by primary key, each its own short transaction; returns the rows per transaction."""
    sizes, last = [], 0
    while True:
        rows = db.execute("SELECT id, unit_price FROM lines WHERE id > ? AND unit_price_poisha IS NULL "
                          "ORDER BY id LIMIT ?", (last, batch)).fetchall()
        if not rows:
            return sizes
        with db:
            db.executemany("UPDATE lines SET unit_price_poisha = ? WHERE id = ?",
                           [(poisha(p), i) for i, p in rows])
        sizes.append(len(rows))
        last = rows[-1][0]


def reconcile(db: sqlite3.Connection) -> dict[str, int]:
    """Every row's new value against the old one, converted exactly, and the money involved."""
    wrong, poisha_off, missing = 0, 0, 0
    for old, new in db.execute("SELECT unit_price, unit_price_poisha FROM lines"):
        if new is None:
            missing += 1
        elif new != poisha(old):
            wrong += 1
            poisha_off += abs(new - poisha(old))
    return {"rows": db.execute("SELECT count(*) FROM lines").fetchone()[0], "missing": missing,
            "wrong": wrong, "poisha off": poisha_off}


if __name__ == "__main__":
    a = busy_table()
    expand(a)
    print("assistant's backfill:", backfill_assistant(a), "rows in 1 transaction;", reconcile(a))
    b = busy_table()
    expand(b)
    sizes = backfill_batches(b)
    print(f"batched backfill: {sum(sizes)} rows in {len(sizes)} transactions of at most {max(sizes)};",
          reconcile(b))
    print("examples the float gets wrong:",
          [p for (p,) in a.execute("SELECT unit_price FROM lines WHERE unit_price_poisha != "
                                   "CAST(ROUND(CAST(unit_price AS REAL) * 100) AS INTEGER) LIMIT 3")])
