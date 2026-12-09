"""Book 3's real-tool track. The harness pieces are tested offline; PHP runs when installed; PostgreSQL and the
model run only with POLICYDESK_REAL=1, so `make check` stays offline and fast. Appendix I prints the numbers.
"""

from __future__ import annotations

import os
import shutil
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

OPTED_IN = os.environ.get("POLICYDESK_REAL") == "1"


class TestHarnessPieces(unittest.TestCase):
    def test_model_written_tests_that_reach_outside_are_refused(self) -> None:
        from real.run_mutation_tests import screen
        self.assertEqual(screen("import os\nopen('x')\nm.__class__"), ["imports os", "touches __class__", "uses open"])
        self.assertEqual(screen("from decimal import Decimal\ndef test_a(m):\n    assert m.f() == 1"), [])

    def test_splitting_gives_each_assert_its_own_test(self) -> None:
        from real.run_mutation_tests import split_asserts
        src = "def test_a(m):\n    x = 1\n    assert x == 1\n    assert x == 2\n"
        out = split_asserts(src)
        self.assertIn("def test_a_0(m):\n    x = 1\n    assert x == 1", out)
        self.assertIn("def test_a_1(m):\n    x = 1\n    assert x == 2", out)


@unittest.skipUnless(shutil.which("php"), "needs php on PATH")
class TestRealPHP(unittest.TestCase):
    def test_the_python_transcription_matches_php_and_the_500_is_laravels(self) -> None:
        from real.run_legacy_php import main
        r = main()
        self.assertEqual(r["value_differences"], [])
        self.assertGreater(len(r["json_text_differences"]), 0)       # PHP writes 0, the port writes 0.0
        self.assertEqual(r["unknown_line_without_laravel"], [422])  # plain PHP only warns


@unittest.skipUnless(OPTED_IN, "set POLICYDESK_REAL=1 with Book 1's PostgreSQL running")
class TestRealPostgres(unittest.TestCase):
    def test_locks_match_the_lint_and_a_brief_lock_queues_reads_without_a_timeout(self) -> None:
        import tempfile
        os.environ.setdefault("LOCK_ROWS", "100000")
        os.environ["LOCK_OUT"] = str(Path(tempfile.mkdtemp()) / "locks.json")   # never overwrite the measurement
        import importlib
        import real.run_migration_locks as locks
        importlib.reload(locks)
        out = locks.main()
        for r in out["results"]:
            claimed = r["claimed"]["lock"].split(" (")[0].replace(" ", "").lower()
            if "concurrently" not in r["statement"].lower():
                self.assertIn(claimed, [m.replace("Lock", "").lower() for m in r["modes"]], r["statement"])
        none, with_timeout = out["lock_queue"]
        self.assertTrue(none["ordinary read"].startswith("still blocked"))
        self.assertTrue(with_timeout["ordinary read"].startswith("answered"))


@unittest.skipUnless(os.environ.get("POLICYDESK_REAL") == "1", "set POLICYDESK_REAL=1 (reads labs/real/measured_review.json)")
class TestRealReview(unittest.TestCase):
    def test_model_specialists_trade_precision_for_recall(self) -> None:
        import json
        m = json.loads((Path(__file__).with_name("measured_review.json")).read_text(encoding="utf-8"))
        for s in ("tuning diffs", "held-out diffs"):
            gen, spec = m[s]["generalist"], m[s]["specialists"]
            self.assertLess(spec["precision"], gen["precision"])
            self.assertGreaterEqual(spec["recall"], gen["recall"])


if __name__ == "__main__":
    unittest.main()
