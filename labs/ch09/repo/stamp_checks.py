"""The CI job for stamp.py. Exits 1 and prints the failure, like the real job."""
import sys

import clock
from stamp import invoice_date


def test_invoice_date_is_today():
    assert invoice_date(clock.now()) == clock.now().date().isoformat(), \
        f"{invoice_date(clock.now())} != {clock.now().date().isoformat()}"


if __name__ == "__main__":
    try:
        test_invoice_date_is_today()
    except AssertionError as e:
        print("FAILED test_invoice_date_is_today AssertionError:", e)
        sys.exit(1)
    print("passed")
