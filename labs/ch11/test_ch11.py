from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch11.bangla import bangla_digits  # noqa: E402
from ch11.deps import ASSISTANT, gate  # noqa: E402
from ch11.sbom import APPROVED, PREVIOUS, build, changes  # noqa: E402
from ch11.secret_scan import measure  # noqa: E402


class TestDependencyGate(unittest.TestCase):
    def test_the_assistants_eight_dependencies(self) -> None:
        verdicts = {r.split("==")[0]: v for r, (v, _) in gate(ASSISTANT).items()}
        self.assertEqual(verdicts, {"requests": "block", "python-dateutil": "ok", "reportlab": "ok",
                                    "mdx1-schema": "block", "bangla-num": "review", "urlib3": "block",
                                    "pyyaml": "block", "fpdf-gpl": "block"})

    def test_the_invented_name_and_the_lookalike_are_named(self) -> None:
        reasons = {r.split("==")[0]: why for r, (_, why) in gate(ASSISTANT).items()}
        self.assertIn("does not exist", reasons["mdx1-schema"][0])
        self.assertEqual(reasons["urlib3"][0], "urlib3 looks like urllib3")

    def test_what_shipped_passes(self) -> None:
        self.assertEqual({v for v, _ in gate(APPROVED).values()}, {"ok"})


class TestSecrets(unittest.TestCase):
    def test_five_of_six_found_no_false_alarms_and_the_weak_one_missed(self) -> None:
        self.assertEqual(measure(), {"flagged": [1, 3, 5, 8, 9], "missed": [11], "false alarms": []})


class TestSbomAndBangla(unittest.TestCase):
    def test_sbom_shows_what_changed_in_the_release(self) -> None:
        bom = build(APPROVED, "1.4.0")
        self.assertEqual(bom["components"][0]["purl"], "pkg:pypi/python-dateutil@2.9.0")
        self.assertEqual(changes(build(PREVIOUS, "1.3.0"), bom),
                         {"added": ["reportlab 4.1.0"], "removed": [], "changed": ["requests 2.31.0 -> 2.32.3"]})

    def test_ten_lines_instead_of_a_dependency(self) -> None:
        self.assertEqual(bangla_digits("1,149.99"), "১,১৪৯.৯৯")


if __name__ == "__main__":
    unittest.main()
