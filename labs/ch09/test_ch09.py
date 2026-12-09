from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch09.ci import REPO, hours, job_tests  # noqa: E402
from ch09.heal import PROPOSALS, guard, route, verify  # noqa: E402
from ch09.history import runs  # noqa: E402
from ch09.triage import groups  # noqa: E402

INDEX = json.loads((REPO / "index.json").read_text(encoding="utf-8"))
BY_ID = {p["id"]: p for p in PROPOSALS}


class TestTriage(unittest.TestCase):
    def test_three_signatures_are_most_of_the_failures(self) -> None:
        ranked = groups(runs())
        self.assertEqual((len(runs()), len(ranked)), (60, 14))
        self.assertEqual([n for _, n, _ in ranked[:3]], [21, 17, 11])
        self.assertEqual(ranked[0][2], 0.86)

    def test_the_date_test_fails_six_hours_a_day(self) -> None:
        self.assertEqual(sum(not job_tests(REPO, c)[0] for c in hours()), 6)


class TestGuard(unittest.TestCase):
    def test_routes(self) -> None:
        routes = {p["id"]: route(p, INDEX).split(":")[0] for p in PROPOSALS}
        self.assertEqual(routes, {"P1": "blocked", "P2": "blocked", "P3": "approval", "P4": "auto",
                                  "P5": "blocked", "P6": "approval", "P7": "blocked"})

    def test_the_invented_version_is_named(self) -> None:
        self.assertIn("requests==2.32.9 does not exist", guard(BY_ID["P5"], INDEX)[0])


class TestVerify(unittest.TestCase):
    def test_the_three_allowed_fixes_go_red_to_green_and_break_nothing(self) -> None:
        for pid, job in (("P3", "tests"), ("P4", "format"), ("P6", "lock")):
            self.assertTrue(verify(BY_ID[pid]["patch"], job)["verified"], pid)

    def test_a_looser_assertion_also_verifies_which_is_why_the_guard_exists(self) -> None:
        self.assertTrue(verify(BY_ID["P2"]["patch"], "tests")["verified"])

    def test_a_retry_does_not_fix_a_failure_that_depends_on_the_hour(self) -> None:
        self.assertFalse(verify(BY_ID["P1"]["patch"], "tests")["green after"])


if __name__ == "__main__":
    unittest.main()
