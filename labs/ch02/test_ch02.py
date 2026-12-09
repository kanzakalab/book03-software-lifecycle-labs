from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch02.adr import check  # noqa: E402
from ch02.options import evaluate, violations  # noqa: E402

HERE = Path(__file__).parent


class TestOptions(unittest.TestCase):
    R = evaluate()
    V = violations(R)

    def test_only_the_nightly_sync_meets_every_constraint(self) -> None:
        self.assertEqual([o for o, broken in self.V.items() if not broken], ["D. nightly sync to a table"])

    def test_per_document_calls_break_latency_and_the_rate_limit(self) -> None:
        resend = self.R["A. call the directory per document"]["re-send after an outage"]
        self.assertEqual(resend["directory calls in the busiest minute"], 334)

    def test_in_process_cache_fails_only_when_cold(self) -> None:
        b = self.R["B. in-process cache, 24 h"]
        self.assertEqual(b["busiest hour, caches warm"]["added p95 latency (ms)"], 0.05)
        self.assertEqual(b["deploy in the busiest hour"]["added p95 latency (ms)"], 300.05)
        self.assertEqual(b["re-send after an outage"]["directory calls in the busiest minute"], 205)

    def test_redis_meets_the_numbers_but_adds_a_system(self) -> None:
        self.assertEqual(self.V["C. shared Redis cache, 24 h"], ["new infrastructure to run = 1 > 0 (always)"])


class TestADR(unittest.TestCase):
    def test_the_assistants_draft_has_eight_problems(self) -> None:
        problems = check((HERE / "adr_draft.md").read_text(encoding="utf-8"))
        self.assertEqual(len(problems), 8)
        self.assertEqual(sum(p.startswith("component not justified") for p in problems), 3)

    def test_the_final_record_passes(self) -> None:
        self.assertEqual(check((HERE / "adr_final.md").read_text(encoding="utf-8")), [])


if __name__ == "__main__":
    unittest.main()
