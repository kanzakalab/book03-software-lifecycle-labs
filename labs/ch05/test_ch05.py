from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch05.audit import NODE_BUDGET, audit, contrast, node_count, regressions, sample, snapshot_diff  # noqa: E402
from ch05.components import VERSIONS  # noqa: E402

DOC, BIG = sample(), sample(500)
BASE = VERSIONS["baseline"](DOC)


class TestAudit(unittest.TestCase):
    def test_contrast_formula(self) -> None:
        self.assertEqual(contrast("#000000", "#ffffff"), 21.0)
        self.assertGreater(contrast("#5f6368", "#ffffff"), 4.5)
        self.assertEqual(contrast("#b0b4ba", "#ffffff"), 2.08)

    def test_the_baseline_is_clean(self) -> None:
        self.assertEqual(audit(BASE), [])

    def test_the_assistants_version_has_five_regressions(self) -> None:
        found = regressions(BASE, VERSIONS["assistant"](DOC))
        self.assertEqual(len(found), 5)
        self.assertTrue(any("lang=\"bn\"" in f for f in found))

    def test_the_fix_has_zero_regressions_and_no_structural_change(self) -> None:
        html = VERSIONS["fixed"](DOC)
        self.assertEqual(regressions(BASE, html), [])
        self.assertEqual(snapshot_diff(BASE, html), {"removed": 0, "added": 0})


class TestStructureAndSize(unittest.TestCase):
    def test_the_assistants_version_changes_the_structure(self) -> None:
        self.assertEqual(snapshot_diff(BASE, VERSIONS["assistant"](DOC)), {"removed": 25, "added": 9})

    def test_size_budget_at_500_lines(self) -> None:
        self.assertLessEqual(node_count(VERSIONS["fixed"](BIG)), NODE_BUDGET)
        self.assertGreater(node_count(VERSIONS["assistant"](BIG)), NODE_BUDGET)


if __name__ == "__main__":
    unittest.main()
