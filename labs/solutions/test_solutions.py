from __future__ import annotations

import copy
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch01.specs import load, reviewed, sections  # noqa: E402
from ch08.suites import ASSISTANT, SPEC  # noqa: E402
from ch09.ci import REPO  # noqa: E402
from ch10.cases import broken  # noqa: E402
from ch11.sbom import APPROVED, PREVIOUS, build  # noqa: E402
from solutions.s00_doubling import rejected  # noqa: E402
from solutions.s01_ascii_conflict import check_with_text_rule  # noqa: E402
from solutions.s06_resume import crash_and_resume  # noqa: E402
from solutions.s07_dedupe import before_after  # noqa: E402
from solutions.s08_line_tests import survivors_with_tests  # noqa: E402
from solutions.s09_relock import relock, relock_repo  # noqa: E402
from solutions.s10_exceptions import check_with_exceptions  # noqa: E402
from solutions.s11_affected import affected_releases  # noqa: E402
from solutions.s13_allocation import holds  # noqa: E402
from solutions.s14_dual_write import reconcile_copies  # noqa: E402
from solutions.s15_wrong_role import fifth_run  # noqa: E402

P01 = "p01_no_public_ingress_but_https_to_lb"
EXCEPTION = [{"policy": P01, "address": "aws_security_group.lb", "reason": "port 80 redirects to 443",
              "approver": "Jasim", "expires": "2026-06-30"}]


class TestSolutions(unittest.TestCase):
    def test_s00_the_doubling_property_is_false_for_per_line_rounding(self) -> None:
        self.assertIn("correct", rejected())

    def test_s01_transliteration_contradicts_section_2_3(self) -> None:
        text, tickets, _ = load()
        spec = copy.deepcopy(reviewed()[1])
        spec["requirements"][0]["text"] += " Store names are transliterated to Latin for the PDF."
        kinds = [f.detail for f in check_with_text_rule(spec, tickets[spec["ticket"]], set(sections(text)))]
        self.assertIn("contradicts section 2.3: names are sent exactly as written", kinds)

    def test_s06_a_crash_after_37_batches_resumes_to_the_same_result(self) -> None:
        self.assertEqual(crash_and_resume(), {"before crash": 37, "after restart": 63, "rows": 100000,
                                              "missing": 0, "wrong": 0, "poisha off": 0})

    def test_s07_dedupe_removes_the_one_false_positive(self) -> None:
        before, after = before_after()
        self.assertEqual((before["false positives"], after["false positives"], after["right"]), (1, 0, 14))

    def test_s08_the_schedule_survivors_are_on_a_line_no_test_runs(self) -> None:
        lines = {(line, n) for line, _, n in survivors_with_tests(ASSISTANT + SPEC)}
        self.assertIn((11, 0), lines)
        self.assertIn((42, 3), lines)

    def test_s09_relock_picks_the_newest_satisfying_version(self) -> None:
        self.assertEqual(relock_repo(REPO), "requests==2.32.3\n")
        with self.assertRaises(ValueError):
            relock("requests>=2.33", {"requests": ["2.31.0", "2.32.3"]})

    def test_s10_an_exception_holds_until_it_expires(self) -> None:
        plan = broken(P01)
        self.assertTrue(check_with_exceptions(plan, EXCEPTION, date(2026, 5, 1))["passes"])
        self.assertFalse(check_with_exceptions(plan, EXCEPTION, date(2026, 7, 1))["passes"])

    def test_s11_only_the_older_release_had_the_affected_version(self) -> None:
        self.assertEqual(affected_releases([build(PREVIOUS, "1.3.0"), build(APPROVED, "1.4.0")], "requests", {"2.31.0"}),
                         ["1.3.0"])

    def test_s13_allocation_properties_hold(self) -> None:
        self.assertTrue(holds())

    def test_s14_dual_write_reconciliation(self) -> None:
        new = [{"number": "CN-1", "total": "-115.00"}, {"number": "CN-2", "total": "-46.00"}]
        legacy = [{"number": "CN-1", "total": "-114.99"}]
        self.assertEqual(reconcile_copies(new, legacy),
                         {"missing in legacy": ["CN-2"], "missing in new": [], "different": ["CN-1"]})

    def test_s15_a_deploy_without_the_role_is_refused(self) -> None:
        r = fifth_run()
        self.assertEqual(r["steps"][-1]["evidence"], "refused: Lamia does not hold the deploy role")


if __name__ == "__main__":
    unittest.main()
