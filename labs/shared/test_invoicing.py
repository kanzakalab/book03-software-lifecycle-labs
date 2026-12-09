from __future__ import annotations

import sys
import unittest
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from shared.invoicing.db import connect, seed  # noqa: E402
from shared.invoicing.delivery import deliver  # noqa: E402
from shared.invoicing.mdx1 import build, validate  # noqa: E402
from shared.invoicing.money import line_vat  # noqa: E402


class TestInvoicing(unittest.TestCase):
    def setUp(self) -> None:
        self.db = connect()
        seed(self.db)

    def test_money_rule(self) -> None:
        self.assertEqual(line_vat("0.10", 1, "VAT-7B"), Decimal("0.02"))
        self.assertEqual(line_vat("0.10", -1, "VAT-7B"), Decimal("-0.02"))
        self.assertEqual(line_vat("500.00", 2, "VAT-0X"), Decimal("0.00"))

    def test_every_seeded_document_is_valid_mdx1(self) -> None:
        nos = [r[0] for r in self.db.execute("SELECT invoice_no FROM invoices")]
        self.assertEqual(len(nos), 63)
        self.assertEqual([n for n in nos if validate(build(self.db, n))], [])

    def test_credit_notes_are_negative_and_reference_their_invoice(self) -> None:
        doc = build(self.db, "CN-00001")
        self.assertEqual(doc["original_invoice_no"], "INV-00003")
        self.assertTrue(doc["total"].startswith("-"))

    def test_reference_delivery(self) -> None:
        calls = []
        self.assertEqual(deliver(self.db, "INV-00010", lambda d: calls.append(d) or 409, lambda s: None), "delivered")
        self.assertEqual(deliver(self.db, "INV-00010", lambda d: calls.append(d) or 202, lambda s: None), "delivered")
        self.assertEqual(len(calls), 1)


if __name__ == "__main__":
    unittest.main()
