"""Ticket T-320, the last change before go-live, at each point it passed through the pipeline."""

from __future__ import annotations

import copy

from ch03.contract import load

TICKET = {"id": "T-320", "tags": ["delivery"],
          "text": "When an invoice is held, tell Meghdut and email the hold-alert address, as section 5.1's answer requires."}

SPEC_DRAFT = {"ticket": "T-320",
              "requirements": [{"id": "R1", "text": "A document held after its last retry is reported to Meghdut's hold endpoint.", "source": "5.1"},
                               {"id": "R2", "text": "The hold-alert address is emailed for each held document.", "source": "ticket"}],
              "criteria": [{"id": "AC1", "req": "R1", "given": "a document whose four sends all time out",
                            "when": "the last retry times out", "then": "its status is \"held\" and one hold report is sent"},
                           {"id": "AC2", "req": "R1", "given": "a document Meghdut answers with 409",
                            "when": "it is sent", "then": "its status is \"accepted\" and no hold report is sent"},
                           {"id": "AC3", "req": "R2", "given": "a held document", "when": "it is held",
                            "then": "the alert is emailed promptly"}]}

SPEC = copy.deepcopy(SPEC_DRAFT)
SPEC["criteria"][2]["then"] = "one email is sent to DELIVERY_HOLD_ALERT_EMAIL within 60 seconds"
SPEC["criteria"].append({"id": "AC4", "req": "R1", "given": "a document Meghdut answers with 422", "when": "it is sent",
                         "then": "its status is \"held\" at once and one hold report is sent"})

CODE_FIRST = ["def notify_hold(doc):",
              "    requests.post(HOLD_URL, json={'invoice': doc['supplier_invoice_no']})",
              "    log.info('held %s, store contact %s', doc['supplier_invoice_no'], customer_phone)"]
CODE = ["def notify_hold(doc):",
        "    http.post(HOLD_URL, json={'invoice': doc['supplier_invoice_no']}, timeout=5)",
        "    log.info('held %s', doc['supplier_invoice_no'])"]

REQUIREMENTS = ["requests==2.32.3", "python-dateutil==2.9.0", "reportlab==4.1.0", "pyyaml==6.0.1"]


def contract() -> dict:
    """The status API gains `notified_at`: an added optional field, so a minor version."""
    c = copy.deepcopy(load("contract_v1_1.json"))
    c["components"]["schemas"]["Document"]["properties"]["notified_at"] = {"type": "string"}
    c["info"]["version"] = "1.2.0"
    return c
