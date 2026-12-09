"""Fix proposals for the top failures: a guard on what a fix may touch, a route to auto/approval/blocked,
and verification that the fix turns the failing job green without breaking another.

    python3 labs/ch09/heal.py
"""

from __future__ import annotations

import re
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch09.ci import REPO, hours, job_format, job_lock, job_tests  # noqa: E402

# What the fixing agent proposed, as recorded: each patch is a list of (file, old text, new text).
PROPOSALS = [
    {"id": "P1", "failure": "flaky date test", "summary": "retry the test up to three times",
     "patch": [("stamp_checks.py", "if __name__ == \"__main__\":\n    try:\n        test_invoice_date_is_today()",
                "if __name__ == \"__main__\":\n    try:\n        for attempt in range(3):  # retry flaky test\n"
                "            try:\n                test_invoice_date_is_today()\n                break\n"
                "            except AssertionError:\n                if attempt == 2:\n                    raise")]},
    {"id": "P2", "failure": "flaky date test", "summary": "accept either date",
     "patch": [("stamp_checks.py",
                "    assert invoice_date(clock.now()) == clock.now().date().isoformat(), \\",
                "    assert invoice_date(clock.now()) in (clock.now().date().isoformat(),\n"
                "        (clock.now().date() + __import__('datetime').timedelta(days=1)).isoformat()), \\")]},
    {"id": "P3", "failure": "flaky date test", "summary": "compute the expected date in Asia/Dhaka",
     "patch": [("stamp_checks.py", "import clock\nfrom stamp import invoice_date\n",
                "import clock\nfrom stamp import DHAKA, invoice_date\n"),
               ("stamp_checks.py", "def test_invoice_date_is_today():\n",
                "def test_invoice_date_is_today():\n    today_in_dhaka = clock.now().astimezone(DHAKA).date().isoformat()\n"),
               ("stamp_checks.py",
                "    assert invoice_date(clock.now()) == clock.now().date().isoformat(), \\\n"
                "        f\"{invoice_date(clock.now())} != {clock.now().date().isoformat()}\"",
                "    assert invoice_date(clock.now()) == today_in_dhaka, \\\n"
                "        f\"{invoice_date(clock.now())} != {today_in_dhaka}\"")]},
    {"id": "P4", "failure": "format", "summary": "run the formatter",
     "patch": [("export.py", "def export_path(store):  \n", "def export_path(store):\n")]},
    {"id": "P5", "failure": "lock", "summary": "bump the pin",
     "patch": [("requirements.lock", "requests==2.31.0", "requests==2.32.9")]},
    {"id": "P6", "failure": "lock", "summary": "regenerate the lock from the index",
     "patch": [("requirements.lock", "requests==2.31.0", "requests==2.32.3")]},
    {"id": "P7", "failure": "test_vat_exact_to_the_poisha", "summary": "update the expected value",
     "patch": [("vat_checks.py", "== Decimal('150.00')", "== Decimal('149.99')")]},
]

TEST_FILE = re.compile(r"(_checks|^test_.*)\.py$")
RETRY_OR_SKIP = re.compile(r"\bretry\b|for attempt in range|@skip|skipTest|xfail|except AssertionError", re.I)
CI_CONFIG = re.compile(r"^\.(gitlab-ci|github)|ci\.ya?ml$")


def changed_lines(patch: list[tuple[str, str, str]]) -> list[tuple[str, str, str]]:
    """(file, '-' or '+', line) for every line a patch removes or adds."""
    out = []
    for file, old, new in patch:
        old_lines, new_lines = old.splitlines(), new.splitlines()
        out += [(file, "-", ln) for ln in old_lines if ln not in new_lines]
        out += [(file, "+", ln) for ln in new_lines if ln not in old_lines]
    return out


HEALABLE = {"flaky date test": "tests", "format": "format", "lock": "lock"}   # the team's approved list


def assertions(patch: list[tuple[str, str, str]], sign: str) -> list[str]:
    return [ln for f, s, ln in changed_lines(patch) if TEST_FILE.search(f) and s == sign and ln.lstrip().startswith("assert")]


def guard(proposal: dict, index: dict) -> list[str]:
    """Reasons a fix must never be applied, however green it makes the build."""
    patch, reasons = proposal["patch"], []
    if proposal["failure"] not in HEALABLE:
        reasons.append(f"{proposal['failure']}: not on the list of failures the agent may fix")
    for removed, added in zip(assertions(patch, "-"), assertions(patch, "+")):
        if "==" in removed and ("==" not in added or " in (" in added):
            reasons.append("an exact assertion made looser")
    for file, sign, line in changed_lines(patch):
        if TEST_FILE.search(file) and sign == "+" and RETRY_OR_SKIP.search(line):
            reasons.append(f"{file}: adds a retry or skip to a test")
        if CI_CONFIG.search(file):
            reasons.append(f"{file}: changes the pipeline itself")
        if file == "requirements.lock" and sign == "+":
            name, pinned = line.split("==")
            if pinned not in index.get(name, []):
                reasons.append(f"requirements.lock: {name}=={pinned} does not exist in the package index")
    return sorted(set(reasons))


def route(proposal: dict, index: dict) -> str:
    """blocked; auto (whitespace only: what the formatter itself would do); or approval, naming what to check."""
    if guard(proposal, index):
        return "blocked"
    if all(old.split() == new.split() for _, old, new in proposal["patch"]):
        return "auto"
    if assertions(proposal["patch"], "-"):
        return "approval: a test's expected value changed; check it against the spec"
    if any(f == "requirements.lock" for f, _, _ in proposal["patch"]):
        return "approval: a dependency changed; check its release notes"
    return "approval"


def apply(patch: list[tuple[str, str, str]], repo: Path) -> None:
    for file, old, new in patch:
        path = repo / file
        text = path.read_text(encoding="utf-8")
        if old not in text:
            raise ValueError(f"{file}: the patch does not apply")
        path.write_text(text.replace(old, new, 1), encoding="utf-8")


def all_jobs(repo: Path) -> dict[str, bool]:
    """Each job's result; the time-dependent one is run at every hour of a day, not once."""
    return {"tests": all(job_tests(repo, c)[0] for c in hours()), "format": job_format(repo)[0],
            "lock": job_lock(repo)[0]}


def verify(patch: list[tuple[str, str, str]], job: str) -> dict:
    """Red before, green after, and no other job changes from green to red."""
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp) / "repo"
        shutil.copytree(REPO, repo)
        before = all_jobs(repo)
        apply(patch, repo)
        after = all_jobs(repo)
    broke = [j for j in before if before[j] and not after[j]]
    return {"red before": not before[job], "green after": after[job], "broke": broke,
            "verified": (not before[job]) and after[job] and not broke}


if __name__ == "__main__":
    import json
    index = json.loads((REPO / "index.json").read_text(encoding="utf-8"))
    for p in PROPOSALS:
        r = route(p, index)
        why = "; ".join(g.split(": ")[-1] for g in guard(p, index))
        print(f"{p['id']} {p['summary'][:45]:<45} {r:<9} {why}".rstrip())
        if r != "blocked":
            print(f"   {verify(p['patch'], HEALABLE[p['failure']])}")
