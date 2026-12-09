"""Ch. 10, Exercise 1: policy exceptions with an expiry date, reported separately and failing when expired."""
from datetime import date

from ch10.policy import check


def check_with_exceptions(plan: list[dict], exceptions: list[dict], today: date) -> dict:
    failing, excepted, expired = {}, [], []
    for policy, violations in check(plan).items():
        for v in violations:
            match = next((e for e in exceptions if e["policy"] == policy and v.startswith(e["address"])), None)
            if match is None:
                failing.setdefault(policy, []).append(v)
            elif date.fromisoformat(match["expires"]) < today:
                expired.append(f"{policy}: {v} (expired {match['expires']}, approved by {match['approver']})")
            else:
                excepted.append(f"{policy}: {v} ({match['reason']}; {match['approver']}; until {match['expires']})")
    return {"failing": failing, "excepted": excepted, "expired": expired,
            "passes": not failing and not expired}
