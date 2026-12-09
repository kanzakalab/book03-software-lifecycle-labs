"""Lock analysis for PostgreSQL migrations: which statements block a busy table, and for how long.

    python3 labs/ch06/migration_lint.py
"""

from __future__ import annotations

import re

# (pattern, lock, blocks, rewrites or scans the table while blocking it, advice). PostgreSQL 12 and later.
RULES = [
    (r"create (?:unique )?index concurrently", "SHARE UPDATE EXCLUSIVE", "only other schema changes", False,
     None),
    (r"add constraint .* not valid", "ACCESS EXCLUSIVE (brief)", "nothing measurable", False, None),
    (r"validate constraint", "SHARE UPDATE EXCLUSIVE", "only other schema changes", False,
     None),
    (r"alter table \w+ rename column", "ACCESS EXCLUSIVE (brief)", "everything, briefly", False,
     "running code still uses the old name: add the new column instead (expand/contract)"),
    (r"alter table \w+ alter column \w+ (?:set data )?type", "ACCESS EXCLUSIVE", "reads and writes", True,
     "rewrites the whole table under the strongest lock: add a new column and backfill it"),
    (r"alter table \w+ alter column \w+ set not null", "ACCESS EXCLUSIVE", "reads and writes", True,
     "scans the table under lock: add CHECK (...) NOT VALID, VALIDATE it, then SET NOT NULL"),
    (r"create (?:unique )?index (?!concurrently)", "SHARE", "writes", True,
     "blocks writes while it builds: use CREATE INDEX CONCURRENTLY"),
    (r"update \w+ set (?!.*\bwhere\b.*\blimit\b)", "ROW EXCLUSIVE + row locks", "writes to the same rows", True,
     "one transaction for the whole table: backfill in batches"),
    (r"alter table \w+ add column \w+ \w+(?: null)?\s*;", "ACCESS EXCLUSIVE (brief)", "nothing measurable", False,
     None),
    (r"alter table \w+ drop column", "ACCESS EXCLUSIVE (brief)", "nothing measurable", False,
     "safe only after no code reads or writes the column (the contract step)"),
]

SECONDS_PER_MILLION_ROWS = 20      # placeholder: measure on a copy of your own database


def lint(sql: str, rows: int) -> list[dict]:
    out = []
    for stmt in [s.strip() + ";" for s in sql.lower().split(";") if s.strip()]:
        for pattern, lock, blocks, heavy, advice in RULES:
            if re.search(pattern, stmt):
                out.append({"statement": stmt[:60], "lock": lock, "blocks": blocks,
                            "seconds": round(rows / 1e6 * SECONDS_PER_MILLION_ROWS) if heavy else 0,
                            "advice": advice})
                break
    return out


ASSISTANT = """
ALTER TABLE lines RENAME COLUMN unit_price TO unit_price_poisha;
ALTER TABLE lines ALTER COLUMN unit_price_poisha TYPE integer USING (unit_price_poisha::numeric * 100)::integer;
ALTER TABLE lines ALTER COLUMN unit_price_poisha SET NOT NULL;
CREATE INDEX lines_price_idx ON lines (unit_price_poisha);
"""

EXPAND = """
ALTER TABLE lines ADD COLUMN unit_price_poisha integer;
CREATE INDEX CONCURRENTLY lines_price_idx ON lines (unit_price_poisha);
"""
CONTRACT = """
ALTER TABLE lines ADD CONSTRAINT price_present CHECK (unit_price_poisha IS NOT NULL) NOT VALID;
ALTER TABLE lines VALIDATE CONSTRAINT price_present;
ALTER TABLE lines DROP COLUMN unit_price;
"""

ROWS = 9_000_000                   # lines in production: a year and a half of invoices


if __name__ == "__main__":
    for name, sql in (("assistant's migration", ASSISTANT), ("expand", EXPAND), ("contract", CONTRACT)):
        findings = lint(sql, ROWS)
        blocking = sum(f["seconds"] for f in findings)
        print(f"{name}: {len(findings)} statement(s), about {blocking} s with the table blocked")
        for f in findings:
            print(f"  {f['lock']:<26} {f['seconds']:>4} s  {f['statement']}")
            if f["advice"]:
                print(f"  {'':<26}        -> {f['advice']}")
