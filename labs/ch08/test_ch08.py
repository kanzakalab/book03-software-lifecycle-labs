from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch08.mutate import BUGGY, coverage, failing, run  # noqa: E402
from ch08.suites import ASSISTANT, PIN, SPEC, SURVIVORS  # noqa: E402


class TestCoverageIsNotEnough(unittest.TestCase):
    def test_generated_tests_reach_every_line_and_kill_few_mutants(self) -> None:
        r = run(ASSISTANT + [PIN], BUGGY)
        self.assertEqual(coverage(ASSISTANT + [PIN], BUGGY), 1.0)
        self.assertEqual((r["mutants"], r["killed"], r["score"]), (32, 12, 0.38))


class TestTheBug(unittest.TestCase):
    def test_a_spec_test_fails_on_the_code_as_written(self) -> None:
        self.assertEqual(failing(SPEC, BUGGY), ["test_conflict_means_already_delivered"])

    def test_the_generated_test_pinned_the_bug(self) -> None:
        self.assertEqual(failing([PIN]), ["test_next_action_client_error"])

    def test_scores_refuse_to_run_while_a_test_fails(self) -> None:
        with self.assertRaises(ValueError):
            run(SPEC, BUGGY)


class TestRaisingTheScore(unittest.TestCase):
    def test_spec_tests_double_the_score(self) -> None:
        self.assertEqual(run(ASSISTANT)["score"], 0.34)
        self.assertEqual(run(ASSISTANT + SPEC)["score"], 0.69)

    def test_survivor_tests_leave_one_equivalent_mutant(self) -> None:
        r = run(ASSISTANT + SPEC + SURVIVORS)
        self.assertEqual((r["killed"], r["score"]), (31, 0.97))
        self.assertEqual(r["survivors"], [(20, "ROUND_HALF_UP -> ROUND_HALF_EVEN")])


if __name__ == "__main__":
    unittest.main()
