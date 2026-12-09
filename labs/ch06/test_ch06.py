from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch06.expand_contract import backfill_assistant, backfill_batches, busy_table, expand, poisha, reconcile  # noqa: E402
from ch06.explain import compare, rows_read  # noqa: E402
from ch06.migration_lint import ASSISTANT, CONTRACT, EXPAND, ROWS, lint  # noqa: E402


class TestLockLint(unittest.TestCase):
    def test_the_assistants_migration_blocks_the_table_for_minutes(self) -> None:
        findings = lint(ASSISTANT, ROWS)
        self.assertEqual(len(findings), 4)
        self.assertEqual(sum(f["seconds"] for f in findings), 540)

    def test_expand_and_contract_block_nothing_measurable(self) -> None:
        self.assertEqual(sum(f["seconds"] for f in lint(EXPAND + CONTRACT, ROWS)), 0)
        self.assertEqual(len(lint(EXPAND + CONTRACT, ROWS)), 5)


class TestBackfill(unittest.TestCase):
    def test_exact_conversion(self) -> None:
        self.assertEqual(poisha("19674.19"), 1967419)

    def test_the_one_statement_backfill_loses_a_poisha_on_thousands_of_rows(self) -> None:
        db = busy_table()
        expand(db)
        backfill_assistant(db)
        self.assertEqual(reconcile(db), {"rows": 100000, "missing": 0, "wrong": 5881, "poisha off": 5881})

    def test_batched_decimal_backfill_reconciles_exactly(self) -> None:
        db = busy_table()
        expand(db)
        sizes = backfill_batches(db)
        self.assertEqual((len(sizes), max(sizes)), (100, 1000))
        self.assertEqual(reconcile(db)["wrong"], 0)


class TestPlans(unittest.TestCase):
    def test_the_composite_index_seeks_on_both_columns(self) -> None:
        plans = compare()
        self.assertTrue(plans["no index"][0].startswith("SCAN"))
        self.assertIn("inv_date", plans["assistant's advice: invoice_date"][0])
        self.assertIn("store_code=? AND invoice_date>?", plans["store_code, then invoice_date"][0])

    def test_rows_read_fall_by_orders_of_magnitude(self) -> None:
        r = list(rows_read().values())
        self.assertEqual(r[0], 50000)
        self.assertTrue(r[0] > 10 * r[1] > 10 * r[2])


if __name__ == "__main__":
    unittest.main()
