"""A fifty-file upgrade: replace datetime.utcnow(), and prove behaviour did not change.

    python3 labs/ch13/upgrade.py
"""

from __future__ import annotations

import re
import sys
import types
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch13.legacy import files  # noqa: E402

FROZEN = datetime(2026, 4, 30, 21, 15, 0)                     # a UTC instant, naive, as utcnow() returns it
RECORDS = [{"store": "MG-042", "issued_at": "2026-03-01T10:00:00"},
           {"store": "MG-007", "issued_at": "2026-03-31T21:15:00"},
           {"store": "MG-240", "issued_at": "2026-04-30T09:00:00"}]


class Clock(datetime):
    """datetime with the clock frozen at FROZEN, for both the old and the new call."""
    @classmethod
    def utcnow(cls):
        return cls.fromisoformat(FROZEN.isoformat())

    @classmethod
    def now(cls, tz=None):
        return cls.fromisoformat(FROZEN.replace(tzinfo=timezone.utc).astimezone(tz).isoformat()) if tz else cls.utcnow()


def assistant_codemod(source: str) -> str:
    """The assistant's change: the replacement the deprecation warning suggests."""
    source = source.replace("datetime.utcnow()", "datetime.now(timezone.utc)")
    return re.sub(r"from datetime import (.+)", lambda m: f"from datetime import {m.group(1)}, timezone", source, count=1)


def exact_codemod(source: str) -> str:
    """The behaviour-preserving change: the same naive UTC value, from a call that is not deprecated."""
    source = source.replace("datetime.utcnow()", "datetime.now(timezone.utc).replace(tzinfo=None)")
    return re.sub(r"from datetime import (.+)", lambda m: f"from datetime import {m.group(1)}, timezone", source, count=1)


def load(source: str) -> types.ModuleType:
    module = types.ModuleType("report")
    exec(compile(source, "report", "exec"), module.__dict__)
    module.datetime = Clock
    return module


def outcome(source: str, record: dict):
    try:
        return load(source).run(dict(record))
    except Exception as e:  # a crash is an outcome too, and a change in it is a behaviour change
        return f"{type(e).__name__}: {e}"


def compare(codemod) -> dict[str, list[str]]:
    """Files whose output changed for any recorded input, and files whose new output is a crash."""
    changed, crashed = [], []
    for name, source in files().items():
        new = codemod(source)
        diffs = [(outcome(source, r), outcome(new, r)) for r in RECORDS]
        if any(a != b for a, b in diffs):
            changed.append(name)
        if any(isinstance(b, str) and "Error" in b for _, b in diffs):
            crashed.append(name)
    return {"changed": changed, "crashed": crashed}


if __name__ == "__main__":
    for name, codemod in (("assistant", assistant_codemod), ("exact", exact_codemod)):
        r = compare(codemod)
        print(f"{name}: {len(r['changed'])} of 50 files change behaviour, {len(r['crashed'])} of them crash")
    src = files()["report_00.py"]
    print("before:", outcome(src, RECORDS[0])["exported_at"])
    print("after: ", outcome(assistant_codemod(src), RECORDS[0])["exported_at"])
    print("crash: ", outcome(assistant_codemod(files()["report_02.py"]), RECORDS[0]))
