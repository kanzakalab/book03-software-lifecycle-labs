"""Sixty failed CI runs from the MDX-1 repository over six weeks, as the CI server logged them."""

from __future__ import annotations

FLAKY_DAYS = ["03-02", "03-03", "03-05", "03-06", "03-09", "03-10", "03-11", "03-12", "03-13", "03-16", "03-17",
              "03-18", "03-19", "03-20", "03-23", "03-24", "03-25", "03-26", "03-30", "04-01", "04-02"]
FORMAT_FILES = ["export.py:1", "delivery.py:41", "mdx1.py:88", "db.py:12", "export.py:7", "money.py:20",
                "delivery.py:9", "mdx1.py:130", "export.py:3", "stamp.py:5", "db.py:77", "delivery.py:58",
                "mdx1.py:14", "export.py:22", "money.py:31", "db.py:40", "mdx1.py:61"]
LOCK = [("requests", "2.31.0", "2.32"), ("urllib3", "2.0.7", "2.2"), ("requests", "2.31.0", "2.32"),
        ("certifi", "2023.7.22", "2024.2.2"), ("requests", "2.31.0", "2.32"), ("urllib3", "2.0.7", "2.2"),
        ("idna", "3.4", "3.7"), ("requests", "2.31.0", "2.32"), ("urllib3", "2.1.0", "2.2"),
        ("requests", "2.31.0", "2.32"), ("certifi", "2023.7.22", "2024.2.2")]
REAL = [
    ("tests", "FAILED test_vat_exact_to_the_poisha AssertionError: Decimal('149.99') != Decimal('150.00')"),
    ("tests", "ImportError: cannot import name 'claim' from 'delivery' (delivery.py)"),
    ("tests", "FAILED test_credit_note_total AssertionError: Decimal('115.00') != Decimal('-115.00')"),
    ("tests", "FAILED test_line_limit KeyError: 'lines'"),
    ("contract", "breaking change: response field 'status' enum value 'held' removed"),
    ("tests", "FAILED test_store_code_pattern AssertionError: True is not false : 'MG-2400'"),
    ("migration", "lock lint: ALTER TABLE lines ALTER COLUMN ... TYPE holds ACCESS EXCLUSIVE on 9000000 rows"),
    ("tests", "FAILED test_bangla_name UnicodeEncodeError: 'ascii' codec can't encode characters in position 0-5"),
    ("a11y", "contrast 2.08:1 below 4.5:1 on .status-held"),
    ("tests", "FAILED test_retry_schedule AssertionError: [0, 30, 120] != [0, 30, 120, 600]"),
    ("tests", "TimeoutError: delivery stub did not answer in 5.0 s"),
]


def runs() -> list[dict]:
    out = []
    for i, day in enumerate(FLAKY_DAYS):
        utc, dhaka = f"2026-{day}", f"2026-{day[:3]}{int(day[3:]) + 1:02d}"
        out.append({"job": "tests", "commit": f"f{i:03d}", "passed_on_rerun": i % 7 != 3,
                    "log": f"FAILED test_invoice_date_is_today AssertionError: {dhaka} != {utc}"})
    for i, where in enumerate(FORMAT_FILES):
        out.append({"job": "format", "commit": f"m{i:03d}", "passed_on_rerun": False,
                    "log": f"would reformat {where}: trailing whitespace"})
    for i, (name, pinned, minimum) in enumerate(LOCK):
        out.append({"job": "lock", "commit": f"l{i:03d}", "passed_on_rerun": False,
                    "log": f"requirements.lock out of date: {name} {pinned} does not satisfy >={minimum}"})
    for i, (job, log) in enumerate(REAL):
        out.append({"job": job, "commit": f"r{i:03d}", "passed_on_rerun": False, "log": log})
    return out
