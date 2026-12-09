"""Delivery settings. SCHEDULE gained a fourth retry after the first pilot week (ticket MDX-212)."""

SCHEDULE = [0, 30, 120, 600, 1800]   # seconds after the first try
MAX_LINES = 500


def retry_waits() -> list[int]:
    """The waits before each retry, in seconds."""
    return SCHEDULE[1:]
