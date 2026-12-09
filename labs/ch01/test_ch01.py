from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch01.boundaries import BOUNDARIES, coverage, disagreements  # noqa: E402
from ch01.impact import NFR_DRAFTS, changed_sections, impact, nfr_problems  # noqa: E402
from ch01.levels import plan  # noqa: E402
from ch01.specs import ambiguity_report, load, review, reviewed, trace_matrix, untestable, write_stubs  # noqa: E402


class TestAmbiguity(unittest.TestCase):
    def test_the_excerpt_raises_five_questions(self) -> None:
        text, _, _ = load()
        found = ambiguity_report(text)
        self.assertEqual(Counter(f.kind for f in found), {"vague": 2, "circular": 1, "should": 1, "and/or": 1})
        self.assertIn("4.2", [f.where for f in found if f.kind == "circular"])


class TestDraftReview(unittest.TestCase):
    F = review()

    def test_findings_by_kind(self) -> None:
        self.assertEqual(Counter(f.kind for f in self.F),
                         {"missing case": 7, "untestable": 4, "conflict": 4, "ungrounded": 1, "untraced": 1})

    def test_eight_of_ten_drafts_need_changes(self) -> None:
        self.assertEqual(sorted({f.where.split()[0] for f in self.F}),
                         ["T-301", "T-302", "T-303", "T-304", "T-306", "T-307", "T-308", "T-309"])

    def test_conflicts_name_the_section(self) -> None:
        conflicts = {f.where: f.detail for f in self.F if f.kind == "conflict"}
        self.assertIn("section 3.2", conflicts["T-302"])
        self.assertIn("not 1000", conflicts["T-307"])

    def test_testability_rules(self) -> None:
        self.assertIsNone(untestable({"given": "x", "when": "y", "then": "it is rejected"}))
        self.assertIn("vague", untestable({"given": "x", "when": "y", "then": "totals are calculated correctly"}))
        self.assertIn("no value", untestable({"given": "x", "when": "y", "then": "the page looks right"}))


class TestReviewed(unittest.TestCase):
    def test_the_reviewed_specs_pass_every_check(self) -> None:
        self.assertEqual(review(reviewed()), [])

    def test_every_requirement_is_traced(self) -> None:
        rows = trace_matrix(reviewed())
        self.assertEqual(len(rows), 17)
        self.assertTrue(all(criteria for _, _, criteria in rows))

    def test_stubs_run_and_skip_one_test_per_criterion(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = write_stubs(reviewed(), Path(tmp))
            out = subprocess.run([sys.executable, "-m", "unittest", "-v", path.name], cwd=tmp,
                                 capture_output=True, text=True)
        self.assertIn("OK (skipped=23)", out.stderr)



class TestImpact(unittest.TestCase):
    OLD = (Path(__file__).parent / "mdx1_excerpt.md").read_text(encoding="utf-8")
    NEW = (Path(__file__).parent / "mdx1_v1_1_excerpt.md").read_text(encoding="utf-8")

    def test_version_1_1_changes_two_sections_and_answers_four_findings(self) -> None:
        self.assertEqual(changed_sections(self.OLD, self.NEW), ["4.2", "5.1"])
        self.assertEqual((len(ambiguity_report(self.OLD)), len(ambiguity_report(self.NEW))), (5, 1))

    def test_impact_lists_requirements_and_tests_to_revisit(self) -> None:
        rows = impact(self.OLD, self.NEW, reviewed())
        self.assertEqual([(t, r) for _, t, r, _ in rows],
                         [("T-301", "R1"), ("T-301", "R2"), ("T-303", "R2"), ("T-304", "R1"), ("T-304", "R3")])
        self.assertEqual(sum(len(tests) for *_, tests in rows), 10)

    def test_a_requirement_sourced_to_the_ticket_is_invisible_to_impact(self) -> None:
        self.assertNotIn(("T-304", "R2"), [(t, r) for _, t, r, _ in impact(self.OLD, self.NEW, reviewed())])


class TestNonFunctional(unittest.TestCase):
    def test_only_measurable_nfrs_pass(self) -> None:
        self.assertEqual([n for n, t in NFR_DRAFTS.items() if not nfr_problems(t)], ["N2", "N5"])
        self.assertIn("no share of documents", nfr_problems(NFR_DRAFTS["N3"])[0])



class TestBoundaries(unittest.TestCase):
    def test_reviewed_criteria_cover_few_boundaries(self) -> None:
        c = coverage(reviewed())
        self.assertEqual(sum(len(v) for v in BOUNDARIES.values()), 20)
        self.assertEqual((len(c["covered"]), len(c["missing"]), len(c["questions"])), (3, 12, 5))
        self.assertIn(("line count (4.1)", 501), c["missing"])
        self.assertIn(("store_code (3.1)", "mg-042"), c["questions"])

    def test_listed_verdicts_agree_with_a_strict_reading_of_the_rules(self) -> None:
        self.assertEqual(disagreements(), [])


class TestLevels(unittest.TestCase):
    def test_eight_tickets_send_money_or_contract_data(self) -> None:
        levels = {t: lv for t, lv, _ in plan()}
        self.assertEqual([t for t, lv in levels.items() if lv == 2], ["T-308", "T-310"])
        self.assertEqual(sum(lv == 1 for lv in levels.values()), 8)


if __name__ == "__main__":
    unittest.main()
