"""A strangler-fig router for one endpoint: shadow first, then a share of stores, then all of them.

    python3 labs/ch14/strangler.py
"""

from __future__ import annotations

import sys
import zlib
from collections import Counter
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch14.characterize import APPROVED, diff  # noqa: E402
from ch14.ports import port_v2  # noqa: E402
from ch14.recordings import INVOICES, legacy, recordings  # noqa: E402


def bucket(store_code: str) -> int:
    """A stable number from 0 to 99 per store, so a store stays on one side as the share grows."""
    return zlib.crc32(store_code.encode()) % 100


def store_of(request: dict) -> str:
    return INVOICES.get(request["invoice_no"], {}).get("store_code", "unknown")


def handle(request: dict, today: str, mode: str, share: int = 0, log: Counter | None = None) -> tuple[str, int, dict]:
    """mode 'legacy' | 'shadow' | 'split'. Returns (who answered, status, body). Shadow answers from legacy, always."""
    day = datetime.strptime(today, "%d/%m/%Y").date()
    if mode == "split" and bucket(store_of(request)) < share:
        return ("new", *port_v2(request, day))
    status, body = legacy(request, today)
    if mode == "shadow":
        new_status, new_body = port_v2(request, day)
        cats = set(diff(body, new_body)) if new_status == status else {f"status {status} -> {new_status}"}
        if log is not None:
            log.update(cats or {"same"})
    return "legacy", status, body


def shadow_week() -> Counter:
    log: Counter = Counter()
    for rec in recordings():
        handle(rec["request"], rec["recorded_on"], "shadow", log=log)
    return log


def split(share: int) -> Counter:
    return Counter(handle(rec["request"], rec["recorded_on"], "split", share)[0] for rec in recordings())


if __name__ == "__main__":
    log = shadow_week()
    print("shadow:", dict(sorted(log.items())), "unexplained:", sum(n for c, n in log.items() if c not in APPROVED and c != "same"))
    for share in (10, 50, 100):
        print(f"split {share:>3}% of stores:", dict(split(share)))
