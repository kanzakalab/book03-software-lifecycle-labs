"""Deliver MDX-1 documents to Meghdut: retry after timeouts and 5xx on a fixed schedule, count a 409 as
delivered, hold on any other 4xx, and never send the same document twice at once."""

from __future__ import annotations

import sqlite3
from typing import Callable

from shared.invoicing.mdx1 import build

SCHEDULE = [0, 30, 120, 600]      # seconds after the first try: the first send and three retries (Ch. 1)
DONE = ("delivered", "held")


def claim(db: sqlite3.Connection, invoice_no: str) -> bool:
    """Atomically move a document from pending to sending; only one caller can win."""
    with db:
        db.execute("INSERT OR IGNORE INTO deliveries (invoice_no, status) VALUES (?, 'pending')", (invoice_no,))
        cur = db.execute("UPDATE deliveries SET status = 'sending' WHERE invoice_no = ? AND status = 'pending'",
                         (invoice_no,))
    return cur.rowcount == 1


def deliver(db: sqlite3.Connection, invoice_no: str, transport, sleep: Callable[[float], None]) -> str:
    if not claim(db, invoice_no):
        return db.execute("SELECT status FROM deliveries WHERE invoice_no = ?", (invoice_no,)).fetchone()[0]
    doc, status, last, elapsed = build(db, invoice_no), "held", None, 0
    for attempt, at in enumerate(SCHEDULE, start=1):
        sleep(at - elapsed)
        elapsed = at
        try:
            last = transport(doc)
        except TimeoutError:
            last = None
            continue
        if last in (202, 409):          # 409: Meghdut already holds it, which is what we wanted
            status = "delivered"
            break
        if 400 <= last < 500:           # our document is wrong: retrying cannot help
            break
    with db:
        db.execute("UPDATE deliveries SET status = ?, attempts = ?, last_code = ? WHERE invoice_no = ?",
                   (status, attempt, last, invoice_no))
    return status
