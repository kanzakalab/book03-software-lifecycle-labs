from __future__ import annotations

import sys
import unittest
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch00.candidates import CANDIDATES, correct  # noqa: E402
from ch00.gate import caught_by, matrix  # noqa: E402
from ch00.metamorphic import table as metamorphic_table  # noqa: E402
from ch00.money_lint import DRIFT, candidate_report, lint  # noqa: E402
from ch00.oracles import EXAMPLES, disagreement_rate, first_difference  # noqa: E402


class TestReference(unittest.TestCase):
    def test_per_line_rounding_half_away_from_zero(self) -> None:
        line = [{"price": "0.10", "qty": 1, "vat_code": "VAT-7B"}]           # VAT 0.015 -> 0.02
        self.assertEqual(correct(line), Decimal("0.12"))
        credit = [{"price": "0.10", "qty": -1, "vat_code": "VAT-7B"}]
        self.assertEqual(correct(credit), Decimal("-0.12"))

    def test_exempt_lines_carry_no_vat(self) -> None:
        self.assertEqual(correct([{"price": "500.00", "qty": 2, "vat_code": "VAT-0X"}]), Decimal("1000.00"))

    def test_ticket_examples_hold(self) -> None:
        for lines, want in EXAMPLES:
            self.assertEqual(correct(lines), want)


class TestChecks(unittest.TestCase):
    M = matrix()

    def test_every_candidate_passes_the_tickets_own_examples(self) -> None:
        self.assertTrue(all(row["ticket examples"] for row in self.M.values()))

    def test_only_the_correct_candidate_passes_everything(self) -> None:
        self.assertEqual([c for c, row in self.M.items() if all(row.values())], ["correct"])

    def test_what_each_check_catches(self) -> None:
        self.assertEqual(caught_by(self.M), {
            "ticket examples": [],
            "properties": ["ignores exemption", "floors half"],
            "differential": ["rounds once", "uses float", "ignores exemption", "floors half"],
            "static rule": ["uses float"],
        })

    def test_rare_bugs_need_many_invoices(self) -> None:
        self.assertEqual(disagreement_rate(CANDIDATES["floors half"]), 0.041)
        self.assertEqual(first_difference(CANDIDATES["floors half"]), 93)
        self.assertEqual(disagreement_rate(CANDIDATES["ignores exemption"]), 0.688)



class TestMetamorphic(unittest.TestCase):
    T = metamorphic_table()

    def test_reordering_catches_nothing(self) -> None:
        self.assertTrue(all(row["reorder lines"] == 1.0 for row in self.T.values()))

    def test_an_exempt_line_adds_exactly_its_price(self) -> None:
        self.assertEqual(self.T["ignores exemption"]["add exempt line"], 0.0)
        self.assertEqual(self.T["correct"]["add exempt line"], 1.0)

    def test_splitting_lines_changes_mdx1_totals(self) -> None:
        self.assertEqual(self.T["correct"]["split into units"], 0.29)          # the spec itself is not split-invariant
        self.assertEqual(self.T["rounds once"]["split into units"], 1.0)       # only the wrong rule is


class TestMoneyLint(unittest.TestCase):
    def test_lint_flags_the_float_and_floor_candidates_only(self) -> None:
        flagged = {n for n, p in candidate_report().items() if p}
        self.assertEqual(flagged, {"uses float", "floors half"})

    def test_lint_catches_convention_drift(self) -> None:
        problems = [p for _, p in lint(DRIFT)]
        self.assertEqual(len(problems), 3)
        self.assertTrue(problems[0].startswith("import requests"))


if __name__ == "__main__":
    unittest.main()
