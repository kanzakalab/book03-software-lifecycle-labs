"""The service's only clock. CI can pin it with CI_CLOCK to reproduce a time-dependent failure."""
import os
from datetime import datetime, timezone


def now() -> datetime:
    pinned = os.environ.get("CI_CLOCK")
    return datetime.fromisoformat(pinned) if pinned else datetime.now(timezone.utc)
