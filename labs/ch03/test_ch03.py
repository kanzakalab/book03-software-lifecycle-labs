from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch03 import contract as c  # noqa: E402


class TestContract(unittest.TestCase):
    V1 = c.load("contract_v1.json")

    def test_examples_and_provider_conform(self) -> None:
        self.assertEqual(c.examples_valid(self.V1), [])
        self.assertEqual(c.provider_conforms(self.V1), [])

    def test_provider_drift_is_caught(self) -> None:
        drifted = dict(c.DOCS, **{"INV-00102": dict(c.DOCS["INV-00102"], status="rejected")})
        with mock.patch.object(c, "DOCS", drifted):
            self.assertTrue(any("not in" in p for p in c.provider_conforms(self.V1)))


class TestBreakingChanges(unittest.TestCase):
    V1 = c.load("contract_v1.json")

    def test_the_assistants_cleanup_breaks_three_things(self) -> None:
        changes = c.breaking_changes(self.V1, c.load("contract_ai_change.json"))
        self.assertEqual([x for s, x in changes if s == "breaking"], [
            "Document.status removed (or renamed)", "Document.total type string -> number",
            "GET /v1/documents: parameter 'store_code' is now required"])
        self.assertEqual(len(c.consumer_breaks(c.load("contract_ai_change.json"))), 2)

    def test_v1_1_is_additive_with_one_risk(self) -> None:
        changes = c.breaking_changes(self.V1, c.load("contract_v1_1.json"))
        self.assertEqual([s for s, _ in changes], ["risky", "safe", "safe"])

    def test_the_gate(self) -> None:
        with mock.patch("builtins.print"):
            self.assertEqual(c.gate("contract_v1.json", "contract_ai_change.json"), 1)
            self.assertEqual(c.gate("contract_v1.json", "contract_v1_1.json"), 0)


class TestGeneratedClient(unittest.TestCase):
    def test_client_calls_the_provider(self) -> None:
        ns: dict = {}
        exec(c.generate_client(c.load("contract_v1.json")), ns)
        client = ns["StatusClient"](c.provider)
        self.assertEqual(client.get_document("INV-00102")[0], 200)
        self.assertEqual(len(client.get_documents(store_code="MG-007")[1]["items"]), 1)


if __name__ == "__main__":
    unittest.main()
