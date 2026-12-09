from datetime import datetime, timedelta, timezone

DHAKA = timezone(timedelta(hours=6), "Asia/Dhaka")  # UTC+6 all year; no IANA database needed on Windows


def invoice_date(now: datetime) -> str:
    """MDX-1 section 3.2: the invoice date is the calendar date in Asia/Dhaka."""
    return now.astimezone(DHAKA).date().isoformat()
