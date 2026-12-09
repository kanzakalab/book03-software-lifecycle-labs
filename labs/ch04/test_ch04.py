from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch04.harness import check, load, race, rework  # noqa: E402


class TestAttempts(unittest.TestCase):
    def test_first_attempt_fails_imports_conventions_behaviour_and_the_race(self) -> None:
        r = check("a1_no_conventions")
        self.assertEqual(len(r["imports"]), 1)
        self.assertEqual(len(r["lint"]), 3)
        self.assertEqual(len(r["behaviour"]), 4)
        self.assertTrue(any(b.startswith("409") for b in r["behaviour"]))

    def test_review_fixes_everything_but_the_race(self) -> None:
        r = check("a2_after_review")
        self.assertEqual((r["lint"], r["behaviour"]), ([], []))
        self.assertEqual(r["race"], ["2 POSTs for one document under two workers"])

    def test_the_final_attempt_is_clean(self) -> None:
        self.assertEqual(check("a3_final"), {"imports": [], "lint": [], "behaviour": [], "race": []})

    def test_conventions_up_front_still_miss_the_race(self) -> None:
        self.assertEqual(len(check("b1_with_conventions")["race"]), 1)


class TestRace(unittest.TestCase):
    def test_the_claim_holds_every_time(self) -> None:
        final = load("a3_final")
        self.assertEqual([race(final) for _ in range(5)], [1] * 5)


class TestRework(unittest.TestCase):
    def test_conventions_cut_rework(self) -> None:
        self.assertEqual(rework(["a1_no_conventions", "a2_after_review", "a3_final"])["rework ratio"], 1.71)
        self.assertEqual(rework(["b1_with_conventions", "a3_final"])["rework ratio"], 0.61)


if __name__ == "__main__":
    unittest.main()
