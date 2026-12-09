# The second attempt, after the harness's findings on the first: 409, 4xx, schedule, conventions.
from shared.invoicing.mdx1 import build

SCHEDULE = [0, 30, 120, 600]


def deliver(db, invoice_no, transport, sleep):
    row = db.execute("SELECT status FROM deliveries WHERE invoice_no = ?", (invoice_no,)).fetchone()
    if row and row[0] in ("delivered", "held"):
        return row[0]
    doc, status, code, elapsed, attempts = build(db, invoice_no), "held", None, 0, 0
    for at in SCHEDULE:
        sleep(at - elapsed)
        elapsed = at
        attempts += 1
        try:
            code = transport(doc)
        except TimeoutError:
            code = None
            continue
        if code in (202, 409):
            status = "delivered"
            break
        if 400 <= code < 500:
            break
    with db:
        db.execute("INSERT OR REPLACE INTO deliveries (invoice_no, status, attempts, last_code) VALUES (?, ?, ?, ?)",
                   (invoice_no, status, attempts, code))
    return status
