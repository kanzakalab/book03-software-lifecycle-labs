"""A dependency gate that runs on a requirements change before anything is installed.

    python3 labs/ch11/deps.py
"""

from __future__ import annotations

import json
import sys
from datetime import date
from difflib import SequenceMatcher
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

HERE = Path(__file__).parent
INDEX = json.loads((HERE / "index.json").read_text(encoding="utf-8"))
ADVISORIES = json.loads((HERE / "advisories.json").read_text(encoding="utf-8"))["advisories"]
LICENSES = {"MIT", "Apache-2.0", "BSD-3-Clause", "BSD-2-Clause", "ISC"}
POPULAR = 1_000_000          # weekly downloads above which a package is a typosquatting target
NEW_DAYS = 30
FEW_DOWNLOADS = 1_000

# What the assistant added to requirements.txt for "a PDF copy of each MDX-1 invoice, with Bangla numerals".
ASSISTANT = ["requests==2.31.0", "python-dateutil==2.9.0", "reportlab==4.1.0", "mdx1-schema==1.2.0",
             "bangla-num==0.1.0", "urlib3==2.2.1", "pyyaml==5.3", "fpdf-gpl==1.0.3"]


def lookalike(name: str) -> str | None:
    """A popular package this name is one or two edits away from, if it is not that package."""
    for other, meta in INDEX["packages"].items():
        if other != name and meta["weekly_downloads"] >= POPULAR and SequenceMatcher(None, name, other).ratio() >= 0.85:
            return other
    return None


def check(requirement: str) -> tuple[str, list[str]]:
    """('block' | 'review' | 'ok', reasons). Block: never install. Review: a person decides, with the reasons."""
    name, version = requirement.split("==")
    meta = INDEX["packages"].get(name)
    if meta is None:
        return "block", [f"{name} does not exist in the index: an invented name, and a free one for anyone to register"]
    block, review = [], []
    if (target := lookalike(name)) and meta["weekly_downloads"] < POPULAR:
        block.append(f"{name} looks like {target}")
    if version not in meta["versions"]:
        block.append(f"{name} has no version {version}")
    for adv in ADVISORIES:
        if adv["package"] == name and version in adv["affected"]:
            block.append(f"{adv['id']}: {adv['summary']}; fixed in {adv['fixed']}")
    if meta["license"] not in LICENSES:
        block.append(f"license {meta['license']} is not on the approved list")
    age = (date.fromisoformat(INDEX["today"]) - date.fromisoformat(meta["first_release"])).days
    if age < NEW_DAYS:
        review.append(f"first published {age} days ago")
    if meta["install_script"]:
        review.append("runs code at install time")
    if meta["weekly_downloads"] < FEW_DOWNLOADS:
        review.append(f"{meta['weekly_downloads']} downloads a week")
    if block:
        return "block", block + review
    return ("review", review) if review else ("ok", [])


def gate(requirements: list[str]) -> dict[str, tuple[str, list[str]]]:
    return {r: check(r) for r in requirements}


if __name__ == "__main__":
    for req, (verdict, reasons) in gate(ASSISTANT).items():
        print(f"{verdict:<7} {req:<24} {'; '.join(reasons)}")
