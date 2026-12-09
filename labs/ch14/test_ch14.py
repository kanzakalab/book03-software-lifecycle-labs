from __future__ import annotations

import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch14.characterize import compare, diff  # noqa: E402
from ch14.ports import port_v1, port_v2  # noqa: E402
from ch14.recordings import recordings  # noqa: E402
from ch14.strangler import bucket, shadow_week, split  # noqa: E402


class TestRecordings(unittest.TestCase):
    def test_a_week_of_traffic_with_every_status(self) -> None:
        self.assertEqual(Counter(r["status"] for r in recordings()), {200: 186, 404: 6, 500: 5, 422: 3})

    def test_float_noise_is_not_a_difference(self) -> None:
        self.assertEqual(diff({"total": -4435.400000000001}, {"total": -4435.4}), [])


class TestCharacterization(unittest.TestCase):
    def test_the_first_port_changes_the_contract_of_every_successful_answer(self) -> None:
        r = compare(port_v1)
        self.assertEqual(r["unexplained"], 186)
        self.assertEqual(r["categories"]["date format"], 186)
        self.assertEqual(r["categories"]["extra field currency"], 186)

    def test_the_second_port_differs_only_where_approved(self) -> None:
        self.assertEqual(compare(port_v2), {"recordings": 200, "unexplained": 0,
                                            "categories": {"rounding": 28, "status 500 -> 422": 5}})


class TestStrangler(unittest.TestCase):
    def test_shadow_answers_from_legacy_and_logs_only_approved_differences(self) -> None:
        self.assertEqual(shadow_week(), {"same": 167, "rounding": 28, "status 500 -> 422": 5})

    def test_a_store_stays_on_one_side_as_the_share_grows(self) -> None:
        self.assertEqual(bucket("MG-042"), bucket("MG-042"))
        self.assertEqual(split(10)["new"], 17)
        self.assertEqual(split(100), {"new": 200})


if __name__ == "__main__":
    unittest.main()
