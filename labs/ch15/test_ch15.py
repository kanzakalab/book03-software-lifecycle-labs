from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch15.pipeline import STAGES, run, write  # noqa: E402
from ch15.runs import RUNS  # noqa: E402


class TestPipeline(unittest.TestCase):
    def test_seven_checks_and_three_gates(self) -> None:
        self.assertEqual(sum(s is None for _, s in STAGES), 3)
        self.assertEqual(len(STAGES), 10)

    def test_the_drafted_spec_stops_at_the_spec_check(self) -> None:
        r = run(RUNS["run 1"])
        self.assertEqual(r["result"], "stopped at spec")
        self.assertIn("vague (promptly)", r["steps"][-1]["evidence"])

    def test_the_first_code_stops_at_review_with_two_comments(self) -> None:
        r = run(RUNS["run 2"])
        self.assertEqual(r["result"], "stopped at review")
        self.assertTrue(r["steps"][-1]["evidence"].startswith("2 comments"))

    def test_an_author_cannot_open_a_gate(self) -> None:
        r = run(RUNS["run 3"])
        self.assertEqual((r["result"], r["steps"][-1]["evidence"]), ("stopped at gate:merge", "refused: assistant wrote the change"))

    def test_the_final_run_passes_every_step_and_writes_its_record(self) -> None:
        r = run(RUNS["run 4"])
        self.assertEqual(r["result"], "deployable")
        self.assertTrue(all(s["ok"] for s in r["steps"]))
        with tempfile.TemporaryDirectory() as tmp:
            saved = json.loads(write(r, Path(tmp) / "ch15").read_text(encoding="utf-8"))
        self.assertEqual([s["step"] for s in saved["steps"]][-1], "gate:deploy")


if __name__ == "__main__":
    unittest.main()
