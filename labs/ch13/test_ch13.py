from __future__ import annotations

import sqlite3
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch13.archive import backfill_assistant, backfill_issued, gate, production, read_only, reconcile, staging  # noqa: E402
from ch13.upgrade import assistant_codemod, compare, exact_codemod  # noqa: E402

PROD = production()


class TestUpgrade(unittest.TestCase):
    def test_the_suggested_replacement_changes_thirty_files_and_crashes_twenty(self) -> None:
        r = compare(assistant_codemod)
        self.assertEqual((len(r["changed"]), len(r["crashed"])), (30, 20))

    def test_the_exact_replacement_changes_nothing(self) -> None:
        self.assertEqual(compare(exact_codemod), {"changed": [], "crashed": []})


class TestArchiveBackfill(unittest.TestCase):
    def test_staging_shows_nothing_wrong(self) -> None:
        snap = staging()
        self.assertEqual(reconcile(snap, backfill_assistant(snap, write=False))["wrong"], 0)

    def test_the_production_snapshot_shows_a_year_wrong(self) -> None:
        r = reconcile(PROD, backfill_assistant(PROD, write=False))
        self.assertEqual((r["invoices"], r["wrong"], r["poisha off"], r["months with errors"]), (24000, 6904, 7116, 12))
        self.assertTrue(gate(r).startswith("stop"))

    def test_issued_totals_with_allocated_lines_reconcile_to_zero(self) -> None:
        docs = backfill_issued(PROD)
        self.assertEqual(gate(reconcile(PROD, docs)), "go")
        mdx1 = backfill_assistant(PROD, write=False)
        self.assertEqual(max(abs(a - b) for k in docs for a, b in zip(docs[k]["lines"], mdx1[k]["lines"])), Decimal("0.01"))

    def test_a_read_only_role_refuses_the_write_back(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ro = read_only(PROD, tmp)
            with self.assertRaises(sqlite3.OperationalError):
                backfill_assistant(ro)
            ro.close()


if __name__ == "__main__":
    unittest.main()
