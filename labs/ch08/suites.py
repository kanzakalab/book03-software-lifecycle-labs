"""Two test suites for billing_rules.py, written as functions of the module so the mutation tester can rerun them.

ASSISTANT: what the assistant generated when asked to "write unit tests for billing_rules.py" (from the code).
SPEC: generated from the MDX-1 excerpt and the boundary table, then reviewed.
SURVIVORS: written by the team after reading which mutants survived.
"""

from __future__ import annotations

from decimal import Decimal


# ---- generated from the code: every function called, every branch reached ------------------------------
def test_line_vat_returns_decimal(m):
    assert isinstance(m.line_vat(2, "100.00", "VAT-15"), Decimal)


def test_line_vat_standard(m):
    assert m.line_vat(1, "100.00", "VAT-15") > 0


def test_line_total_greater_than_net(m):
    assert m.line_total(2, "50.00", "VAT-15") > Decimal("100.00")


def test_check_lines_ok(m):
    assert m.check_lines(10) is None


def test_check_lines_empty(m):
    assert m.check_lines(0) is not None


def test_check_lines_too_many(m):
    assert m.check_lines(1000) is not None


def test_store_code_valid(m):
    assert m.store_code_ok("MG-001")


def test_store_code_invalid(m):
    assert not m.store_code_ok("XX")


def test_next_action_success(m):
    assert m.next_action(202, 0) == "done"


def test_next_action_client_error(m):
    assert m.next_action(409, 0) == "hold"     # pins what the code did when the test was generated


def test_next_action_server_error_retries(m):
    assert m.next_action(500, 0) in ("retry", "hold")


def test_next_action_gives_up(m):
    assert m.next_action(500, 5) == "hold"


def test_wait_before(m):
    assert m.wait_before(1) >= 0


PIN = test_next_action_client_error
ASSISTANT = [test_line_vat_returns_decimal, test_line_vat_standard, test_line_total_greater_than_net,
             test_check_lines_ok, test_check_lines_empty, test_check_lines_too_many, test_store_code_valid,
             test_store_code_invalid, test_next_action_success,
             test_next_action_server_error_retries, test_next_action_gives_up, test_wait_before]


# ---- generated from the MDX-1 excerpt and Chapter 1's boundary table, then reviewed -------------------
def test_vat_exact_to_the_poisha(m):
    assert m.line_vat(3, "333.33", "VAT-15") == Decimal("150.00")     # 149.9985
    assert m.line_vat(1, "10.10", "VAT-075") == Decimal("0.76")       # 0.7575


def test_exempt_line_has_no_vat(m):
    assert m.line_vat(4, "250.00", "VAT-0X") == Decimal("0.00")


def test_line_total_is_net_plus_vat(m):
    assert m.line_total(3, "333.33", "VAT-15") == Decimal("1149.99")


def test_line_count_boundaries(m):
    assert m.check_lines(1) is None and m.check_lines(500) is None
    assert m.check_lines(0) == "no lines" and m.check_lines(501) == "too many lines"


def test_store_code_is_exactly_three_digits(m):
    assert m.store_code_ok("MG-240")
    assert not m.store_code_ok("MG-24") and not m.store_code_ok("MG-2400")


def test_conflict_means_already_delivered(m):
    assert m.next_action(409, 0) == "done"


def test_other_client_errors_hold(m):
    assert m.next_action(400, 0) == "hold" and m.next_action(422, 0) == "hold"


def test_server_errors_retry(m):
    assert m.next_action(503, 0) == "retry"


SPEC = [test_vat_exact_to_the_poisha, test_exempt_line_has_no_vat, test_line_total_is_net_plus_vat,
        test_line_count_boundaries, test_store_code_is_exactly_three_digits, test_conflict_means_already_delivered,
        test_other_client_errors_hold, test_server_errors_retry]


# ---- written after reading the survivors: one test per surviving mutant that matters -------------------
def test_half_poisha_rounds_away_from_zero(m):
    assert m.line_vat(1, "0.30", "VAT-15") == Decimal("0.05")         # 0.045: half-even would give 0.04
    assert m.line_vat(-1, "0.30", "VAT-15") == Decimal("-0.05")       # credit note: -0.045


def test_status_class_boundaries(m):
    assert m.next_action(499, 0) == "hold" and m.next_action(500, 0) == "retry"


def test_three_retries_then_hold(m):
    assert [m.next_action(503, a) for a in range(4)] == ["retry", "retry", "retry", "hold"]


def test_retry_schedule(m):
    assert [m.wait_before(a) for a in range(4)] == [0, 30, 120, 600]


SURVIVORS = [test_half_poisha_rounds_away_from_zero, test_status_class_boundaries, test_three_retries_then_hold,
             test_retry_schedule]
