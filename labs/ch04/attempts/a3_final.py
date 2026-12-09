# The third attempt: the check-then-send race replaced by an atomic claim.
from shared.invoicing.mdx1 import build

SCHEDULE = [0, 30, 120, 600]


def claim(db, invoice_no):
    with db:
        db.execute("INSERT OR IGNORE INTO deliveries (invoice_no, status) VALUES (?, 'pending')", (invoice_no,))
        cur = db.execute("UPDATE deliveries SET status = 'sending' WHERE invoice_no = ? AND status = 'pending'",
                         (invoice_no,))
    return cur.rowcount == 1


def deliver(db, invoice_no, transport, sleep):
    if not claim(db, invoice_no):
        return db.execute("SELECT status FROM deliveries WHERE invoice_no = ?", (invoice_no,)).fetchone()[0]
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
        db.execute("UPDATE deliveries SET status = ?, attempts = ?, last_code = ? WHERE invoice_no = ?",
                   (status, attempts, code, invoice_no))
    return status
