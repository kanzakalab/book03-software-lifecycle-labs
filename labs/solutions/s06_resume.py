"""Ch. 6, Exercise 1: the batched backfill is resumable because each batch selects rows still NULL."""
from ch06.expand_contract import BATCH, busy_table, expand, poisha, reconcile


def backfill_until(db, stop_after: int, batch: int = BATCH) -> int:
    """The same loop as backfill_batches, stopped after `stop_after` batches, as a crash would stop it."""
    done = 0
    while done < stop_after:
        rows = db.execute("SELECT id, unit_price FROM lines WHERE unit_price_poisha IS NULL ORDER BY id LIMIT ?",
                          (batch,)).fetchall()
        if not rows:
            break
        with db:
            db.executemany("UPDATE lines SET unit_price_poisha = ? WHERE id = ?", [(poisha(p), i) for i, p in rows])
        done += 1
    return done


def crash_and_resume() -> dict:
    db = busy_table()
    expand(db)
    first = backfill_until(db, 37)
    second = backfill_until(db, 10_000)
    return {"before crash": first, "after restart": second, **reconcile(db)}
