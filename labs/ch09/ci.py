"""The three CI jobs the failures come from, run against a copy of the repository."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).parent / "repo"


def job_tests(repo: Path, clock: str | None = None) -> tuple[bool, str]:
    env = dict(os.environ)
    env.pop("CI_CLOCK", None)
    if clock:
        env["CI_CLOCK"] = clock
    r = subprocess.run([sys.executable, "stamp_checks.py"], cwd=repo, env=env, capture_output=True, text=True)
    return r.returncode == 0, (r.stdout + r.stderr).strip()


def job_format(repo: Path) -> tuple[bool, str]:
    bad = [f"{p.name}:{i}: trailing whitespace" for p in sorted(repo.glob("*.py"))
           for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1) if line != line.rstrip()]
    return not bad, "\n".join(f"would reformat {b}" for b in bad) or "formatted"


def version(v: str) -> tuple[int, ...]:
    return tuple(int(x) for x in v.split("."))


def job_lock(repo: Path) -> tuple[bool, str]:
    index = json.loads((repo / "index.json").read_text(encoding="utf-8"))
    pins = dict(line.split("==") for line in (repo / "requirements.lock").read_text(encoding="utf-8").split())
    problems = []
    for req in (repo / "requirements.txt").read_text(encoding="utf-8").split():
        name, minimum = re.match(r"([\w-]+)>=([\d.]+)", req).groups()
        pinned = pins.get(name)
        if pinned is None or version(pinned) < version(minimum):
            problems.append(f"requirements.lock out of date: {name} {pinned} does not satisfy >={minimum}")
    for name, pinned in pins.items():
        if pinned not in index.get(name, []):
            problems.append(f"requirements.lock pins {name}=={pinned}, which the package index does not have")
    return not problems, "\n".join(problems) or "lock ok"


def hours(day: str = "2026-03-14") -> list[str]:
    """Twenty-four UTC clock readings, one per hour, to run a time-dependent check across a whole day."""
    return [f"{day}T{h:02d}:30:00+00:00" for h in range(24)]
