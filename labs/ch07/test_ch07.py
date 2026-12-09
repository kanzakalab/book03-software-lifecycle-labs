from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch07.diffs import DIFFS, GENERALIST, HELD_OUT  # noqa: E402
from ch07.review import per_specialist, run_specialists, score, with_evidence, without_style  # noqa: E402


class TestLabels(unittest.TestCase):
    def test_twenty_tuning_diffs_fourteen_issues_six_clean(self) -> None:
        self.assertEqual(len(DIFFS), 20)
        self.assertEqual(sum(len(d["issues"]) for d in DIFFS), 14)
        self.assertEqual(sum(not d["issues"] for d in DIFFS), 6)


class TestGeneralist(unittest.TestCase):
    def test_as_recorded_four_in_five_comments_are_noise(self) -> None:
        s = score(GENERALIST)
        self.assertEqual((s["comments"], s["right"], s["precision"], s["recall"]), (30, 6, 0.2, 0.43))
        self.assertEqual(s["false-positive rate"], 0.8)

    def test_evidence_and_no_style_cut_noise_but_find_nothing_new(self) -> None:
        s = score(without_style(with_evidence(GENERALIST)))
        self.assertEqual((s["comments"], s["precision"], s["recall"], s["false-positive rate"]), (9, 0.67, 0.43, 0.33))

    def test_evidence_drops_the_two_invented_lines(self) -> None:
        self.assertEqual(len(GENERALIST) - len(with_evidence(GENERALIST)), 2)


class TestSpecialists(unittest.TestCase):
    def test_on_the_tuning_diffs_they_clear_the_bar(self) -> None:
        s = score(run_specialists())
        self.assertEqual((s["comments"], s["right"], s["recall"]), (15, 14, 1.0))
        self.assertLess(s["false-positive rate"], 0.2)

    def test_the_one_false_positive_is_time_claiming_a_domain_line(self) -> None:
        self.assertEqual(per_specialist()["time"]["precision"], 0.5)

    def test_on_held_out_diffs_they_fail_it(self) -> None:
        s = score(run_specialists(diffs=HELD_OUT), HELD_OUT)
        self.assertEqual((s["comments"], s["right"], s["recall"], s["false-positive rate"]), (3, 1, 0.14, 0.67))


if __name__ == "__main__":
    unittest.main()
