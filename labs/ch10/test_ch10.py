from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch10.cases import BREAKERS, OVERLAPS, broken  # noqa: E402
from ch10.plans import ASSISTANT, CLEANUP, FIXED  # noqa: E402
from ch10.policy import POLICIES, failed  # noqa: E402


class TestPlans(unittest.TestCase):
    def test_the_assistants_plan_fails_thirteen_of_fifteen(self) -> None:
        bad = failed(ASSISTANT)
        self.assertEqual(len(bad), 13)
        self.assertNotIn("p13_approved_region", bad)
        self.assertNotIn("p14_no_stateful_delete_or_replace", bad)

    def test_the_reviewed_plan_passes_all_fifteen(self) -> None:
        self.assertEqual(len(POLICIES), 15)
        self.assertEqual(failed(FIXED), {})

    def test_a_rename_that_replaces_the_database_is_blocked(self) -> None:
        self.assertEqual(failed(CLEANUP), {"p14_no_stateful_delete_or_replace": ["aws_db_instance.billing delete+create"]})


class TestPolicies(unittest.TestCase):
    def test_every_policy_has_a_case(self) -> None:
        self.assertEqual(set(BREAKERS), {p.__name__ for p in POLICIES})

    def test_each_case_fails_its_own_policy_and_only_listed_overlaps(self) -> None:
        for name in BREAKERS:
            with self.subTest(policy=name):
                self.assertEqual(sorted(failed(broken(name))), sorted([name] + OVERLAPS.get(name, [])))


if __name__ == "__main__":
    unittest.main()
