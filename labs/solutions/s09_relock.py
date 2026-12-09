"""Ch. 9, Exercise 4: regenerate the lock from the index with the newest version that satisfies each requirement."""
import json
import re
from pathlib import Path

from ch09.ci import version


def relock(requirements: str, index: dict) -> str:
    pins = []
    for req in requirements.split():
        name, minimum = re.match(r"([\w-]+)>=([\d.]+)", req).groups()
        ok = [v for v in index.get(name, []) if version(v) >= version(minimum)]
        if not ok:
            raise ValueError(f"no published version of {name} satisfies >={minimum}")
        pins.append(f"{name}=={max(ok, key=version)}")
    return "\n".join(pins) + "\n"


def relock_repo(repo: Path) -> str:
    return relock((repo / "requirements.txt").read_text(encoding="utf-8"),
                  json.loads((repo / "index.json").read_text(encoding="utf-8")))
