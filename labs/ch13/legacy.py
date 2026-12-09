"""Fifty small report modules from the old billing code, generated from five shapes. Each calls datetime.utcnow(),
which Python 3.12 deprecates. The upgrade must change no module's behaviour."""

from __future__ import annotations

SHAPES = {
    "stamp": '''from datetime import datetime


def run(record):
    record["exported_at"] = datetime.utcnow().isoformat()
    return record
''',
    "day": '''from datetime import datetime


def run(record):
    return {"file": f"report-{datetime.utcnow().strftime('%Y%m%d')}-{record['store']}.csv"}
''',
    "age": '''from datetime import datetime


def run(record):
    issued = datetime.fromisoformat(record["issued_at"])
    return {"days": (datetime.utcnow() - issued).days}
''',
    "overdue": '''from datetime import datetime, timedelta


def run(record):
    due = datetime.fromisoformat(record["issued_at"]) + timedelta(days=30)
    return {"overdue": datetime.utcnow() > due}
''',
    "month": '''from datetime import datetime


def run(record):
    now = datetime.utcnow()
    return {"period": f"{now.year}-{now.month:02d}"}
''',
}
ORDER = ["stamp", "day", "age", "overdue", "month"]


def files() -> dict[str, str]:
    """report_00.py ... report_49.py: ten of each shape."""
    return {f"report_{i:02d}.py": SHAPES[ORDER[i % 5]] for i in range(50)}
