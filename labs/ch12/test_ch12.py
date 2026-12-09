from __future__ import annotations

import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch12.docagent import DECISION, DRAFTS, remaining, route  # noqa: E402
from ch12.drift import check, numbers  # noqa: E402


class TestDrift(unittest.TestCase):
    def test_eight_findings_of_five_kinds(self) -> None:
        kinds = Counter(f["kind"] for f in check())
        self.assertEqual(kinds, {"api": 2, "config": 3, "fact": 1, "example": 1, "path": 1})

    def test_only_the_retry_sentence_cites_the_spec(self) -> None:
        self.assertEqual([f["kind"] for f in check() if f["cites spec"]], ["fact"])

    def test_numbers_read_durations_and_skip_section_references(self) -> None:
        self.assertEqual(numbers("at 30 seconds, 2 minutes, and 10 minutes (MDX-1 section 5.1)"), [30, 120, 600])


class TestDocAgent(unittest.TestCase):
    def test_six_drafts_go_to_approval_and_one_becomes_a_question(self) -> None:
        self.assertEqual([d["id"] for d in DRAFTS if route(d) != "approval"], ["D5"])

    def test_approved_drafts_leave_only_the_spec_question(self) -> None:
        approved = [d for d in DRAFTS if route(d) == "approval"]
        self.assertEqual([f["kind"] for f in remaining(approved)], ["fact"])
        self.assertEqual(remaining(approved + [DECISION]), [])

    def test_the_agents_spec_edit_also_clears_the_check_which_is_why_it_is_routed(self) -> None:
        self.assertEqual(remaining(DRAFTS), [])


if __name__ == "__main__":
    unittest.main()
