"""A minimal CycloneDX-style software bill of materials from pinned requirements, and the difference between two.

    python3 labs/ch11/sbom.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch11.deps import INDEX  # noqa: E402

# What shipped with the PDF feature after review, and what the release before it shipped.
APPROVED = ["requests==2.32.3", "python-dateutil==2.9.0", "reportlab==4.1.0", "pyyaml==6.0.1"]
PREVIOUS = ["requests==2.31.0", "python-dateutil==2.9.0", "pyyaml==6.0.1"]


def build(requirements: list[str], version: str) -> dict:
    components = []
    for req in sorted(requirements):
        name, ver = req.split("==")
        components.append({"type": "library", "name": name, "version": ver, "purl": f"pkg:pypi/{name}@{ver}",
                           "licenses": [{"license": {"id": INDEX["packages"][name]["license"]}}]})
    return {"bomFormat": "CycloneDX", "specVersion": "1.5", "version": 1,
            "metadata": {"component": {"type": "application", "name": "ledgerline-mdx1", "version": version}},
            "components": components}


def changes(old: dict, new: dict) -> dict[str, list[str]]:
    before = {c["name"]: c["version"] for c in old["components"]}
    after = {c["name"]: c["version"] for c in new["components"]}
    return {"added": [f"{n} {after[n]}" for n in sorted(after.keys() - before.keys())],
            "removed": [f"{n} {before[n]}" for n in sorted(before.keys() - after.keys())],
            "changed": [f"{n} {before[n]} -> {after[n]}" for n in sorted(before.keys() & after.keys()) if before[n] != after[n]]}


if __name__ == "__main__":
    new = build(APPROVED, "1.4.0")
    print(json.dumps(new["components"][0], indent=1))
    print(changes(build(PREVIOUS, "1.3.0"), new))
