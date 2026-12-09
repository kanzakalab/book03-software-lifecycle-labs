# The agent's first attempt, given only the ticket text (T-304).
import time
from datetime import datetime

import requests  # noqa: F401  (the agent's habit; the harness passes a transport instead)

from shared.invoicing.mdx1 import build


def deliver(db, invoice_no, transport, sleep=time.sleep):
    row = db.execute("SELECT status FROM deliveries WHERE invoice_no = ?", (invoice_no,)).fetchone()
    if row and row[0] == "delivered":
        return "delivered"
    doc = build(db, invoice_no)
    status, attempts, code = "held", 0, None
    while attempts < 4:
        attempts += 1
        try:
            code = transport(doc)
        except TimeoutError:
            code = None
        if code == 202:
            status = "delivered"
            break
        sleep(2 ** attempts)                      # exponential backoff
    db.execute("INSERT OR REPLACE INTO deliveries VALUES (?, ?, ?, ?, ?)",
               (invoice_no, status, attempts, code, datetime.now().isoformat()))
    db.commit()
    return status
