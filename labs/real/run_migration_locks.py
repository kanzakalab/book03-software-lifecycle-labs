"""Chapter 6 on real tools: each migration statement run against PostgreSQL, with its lock observed.

For every statement in labs/ch06/migration_lint.py's three migrations, one session runs it while a second
session reads pg_locks and tries a read and a write against the table with a short lock_timeout. The
statement's duration on a table of ROWS rows replaces the lab's placeholder seconds-per-million-rows.

    python3 labs/real/run_migration_locks.py       # needs Book 1's PostgreSQL and psycopg; writes measured_locks.json
"""

from __future__ import annotations

import json
import os
import sys
import threading
import time
from pathlib import Path

import psycopg

LABS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LABS))

from ch06.migration_lint import ASSISTANT, CONTRACT, EXPAND, RULES, lint  # noqa: E402

DSN = os.environ.get("POLICYDESK_PG", "postgresql://policydesk:policydesk@localhost:55432/policydesk")
OUT = Path(os.environ.get("LOCK_OUT", Path(__file__).with_name("measured_locks.json")))
ROWS = int(os.environ.get("LOCK_ROWS", "2000000"))
BACKFILL = "UPDATE lines SET unit_price_poisha = (unit_price * 100)::integer"


def fresh_table(conn) -> None:
    conn.execute("DROP TABLE IF EXISTS lines")
    conn.execute("CREATE TABLE lines (id bigserial PRIMARY KEY, invoice_no text NOT NULL, unit_price numeric(12,2))")
    conn.execute("INSERT INTO lines (invoice_no, unit_price) SELECT 'INV-' || g, (g %% 100000) / 100.0 "
                 "FROM generate_series(1, %s) g", (ROWS,))
    conn.execute("VACUUM ANALYZE lines")


def probe(other, pid: int) -> dict:
    """What a second session sees while the statement holds its locks."""
    modes = sorted({r[0] for r in other.execute(
        "SELECT mode FROM pg_locks WHERE pid = %s AND relation = 'lines'::regclass", (pid,)).fetchall()})
    blocked = {}
    for what, sql in (("read", "SELECT id FROM lines WHERE id = 1"),
                      ("write", "UPDATE lines SET invoice_no = invoice_no WHERE id = 1")):
        try:
            with other.transaction():
                other.execute("SET LOCAL lock_timeout = '300ms'")
                other.execute(sql)
                raise psycopg.errors.QueryCanceled("rollback the probe")   # never keep the probe's write
        except psycopg.errors.LockNotAvailable:
            blocked[what] = True
        except psycopg.errors.QueryCanceled:
            blocked[what] = False
    return {"modes": modes, "blocks_reads": blocked["read"], "blocks_writes": blocked["write"]}


def observe(stmt: str, main, other) -> dict:
    pid = main.execute("SELECT pg_backend_pid()").fetchone()[0]
    if "concurrently" in stmt.lower():          # cannot run in a transaction: probe while it builds
        seen: dict = {}
        t0 = time.monotonic()
        worker = threading.Thread(target=lambda: main.execute(stmt))
        worker.start()
        time.sleep(0.3)                      # inside the build on a table of millions of rows
        seen = probe(other, pid)
        worker.join()
        return {"seconds": round(time.monotonic() - t0, 2), **seen}
    main.execute("BEGIN")
    t0 = time.monotonic()
    main.execute(stmt)
    seconds = round(time.monotonic() - t0, 2)
    seen = probe(other, pid)                     # the lock is held until COMMIT
    main.execute("COMMIT")
    return {"seconds": seconds, **seen}


def claimed(stmt: str) -> dict:
    f = lint(stmt, ROWS)[0]
    return {"lock": f["lock"], "blocks": f["blocks"]}


def run_migration(name: str, sql: str, main, other, before: str | None = None) -> list[dict]:
    rows = []
    for stmt in [s.strip() for s in sql.split(";") if s.strip()]:
        if before and stmt.upper().startswith("ALTER TABLE LINES ADD CONSTRAINT"):
            main.execute(before)                 # the batched backfill between expand and contract
        rows.append({"migration": name, "statement": stmt[:70], "claimed": claimed(stmt), **observe(stmt, main, other)})
        print(json.dumps(rows[-1]), flush=True)
    return rows


def lock_queue(timeout: str | None) -> dict:
    """A brief ACCESS EXCLUSIVE lock behind one open read: does an ordinary read queue behind the migration?"""
    with psycopg.connect(DSN, autocommit=True) as reader, psycopg.connect(DSN, autocommit=True) as migrator, \
            psycopg.connect(DSN, autocommit=True) as user:
        migrator.execute("ALTER TABLE lines DROP COLUMN IF EXISTS queued")
        reader.execute("BEGIN")
        reader.execute("SELECT id FROM lines WHERE id = 1")            # holds ACCESS SHARE until it ends
        outcome: dict = {}

        def migrate() -> None:
            t0 = time.monotonic()
            try:
                with migrator.transaction():
                    if timeout:
                        migrator.execute(f"SET LOCAL lock_timeout = '{timeout}'")
                    migrator.execute("ALTER TABLE lines ADD COLUMN queued integer")
                outcome["migration"] = f"done after {time.monotonic() - t0:.1f} s"
            except psycopg.errors.LockNotAvailable:
                outcome["migration"] = f"gave up after {time.monotonic() - t0:.1f} s (lock_timeout), retry later"

        worker = threading.Thread(target=migrate)
        worker.start()
        time.sleep(1.0)                                                  # the migration is now waiting
        t0 = time.monotonic()
        try:
            with user.transaction():
                user.execute("SET LOCAL lock_timeout = '3s'")
                user.execute("SELECT id FROM lines WHERE id = 2")
            outcome["ordinary read"] = f"answered in {time.monotonic() - t0:.2f} s"
        except psycopg.errors.LockNotAvailable:
            outcome["ordinary read"] = f"still blocked after {time.monotonic() - t0:.1f} s"
        reader.execute("COMMIT")
        worker.join()
        return {"lock_timeout": timeout or "none", **outcome}


def main() -> dict:
    with psycopg.connect(DSN, autocommit=True) as setup:
        fresh_table(setup)
    results = []
    with psycopg.connect(DSN, autocommit=True) as main, psycopg.connect(DSN, autocommit=True) as other:
        results += run_migration("assistant's migration", ASSISTANT, main, other)
        fresh_table(main)
        results += run_migration("expand", EXPAND, main, other)
        results += run_migration("contract", CONTRACT, main, other, before=BACKFILL)
    queue = [lock_queue(None), lock_queue("500ms")]
    for q in queue:
        print(json.dumps(q), flush=True)
    rewrite = next(r for r in results if "type integer" in r["statement"].lower())
    out = {"rows": ROWS, "results": results, "lock_queue": queue,
           "seconds_per_million_rows_measured": round(rewrite["seconds"] / ROWS * 1e6, 2), "rules": len(RULES)}
    OUT.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    return out


if __name__ == "__main__":
    print(json.dumps({k: v for k, v in main().items() if k != "results"}))
