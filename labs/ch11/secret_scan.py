"""Find secrets in added lines before they are committed.

    python3 labs/ch11/secret_scan.py
"""

from __future__ import annotations

import math
import re
from collections import Counter

PATTERNS = [
    ("meghdut live key", re.compile(r"mg_live_[0-9a-f]{12,}")),
    ("meghdut test key", re.compile(r"mg_test_[0-9a-f]{6,}")),
    ("cloud access key id", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("private key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
]
ASSIGNED = re.compile(r"(?i)\b\w*(password|secret|token|api_key|apikey)\w*\s*[=:]\s*['\"]([^'\"]+)['\"]")
PLACEHOLDER = re.compile(r"(?i)EXAMPLE|REPLACE_ME|changeme|\$\{")
MIN_ENTROPY = 3.5


def entropy(s: str) -> float:
    """Shannon entropy in bits per character: random keys score high, words and repeats score low."""
    counts = Counter(s)
    return -sum(n / len(s) * math.log2(n / len(s)) for n in counts.values())


def scan(lines: list[str]) -> list[tuple[int, str]]:
    """(line number, kind) for every line that looks like it holds a secret."""
    found = []
    for i, line in enumerate(lines, 1):
        kinds = [kind for kind, rx in PATTERNS if (m := rx.search(line)) and not PLACEHOLDER.search(m.group(0))]
        m = ASSIGNED.search(line)
        if not kinds and m and not PLACEHOLDER.search(m.group(2)) and entropy(m.group(2)) >= MIN_ENTROPY:
            kinds.append("high-entropy value in a secret-named field")
        found += [(i, k) for k in kinds[:1]]
    return found


# The assistant's change for the PDF feature, and the lines two reviewers labelled as secrets.
DIFF = [
    'MEGHDUT_KEY = "mg_live_4f9a2c7e11b3d0aa"',
    "# docs: AKIAIOSFODNN7EXAMPLE is the cloud provider's published example key",
    "aws_access_key_id = AKIA2KQ7Z3M5N8P4R6TW",
    'password = "REPLACE_ME"',
    'db_password = "u7#Kq9!vR2$mXp4Z"',
    'LOCK_SHA = "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08"',
    'token = os.environ["MEGHDUT_TOKEN"]',
    "-----BEGIN OPENSSH PRIVATE KEY-----",
    'test_key = "mg_test_99be01"',
    'api_key: "${MEGHDUT_API_KEY}"',
    'session_secret = "aaaaaaaaaaaaaaaa"',
]
SECRETS = {1, 3, 5, 8, 9, 11}


def measure() -> dict[str, object]:
    flagged = {i for i, _ in scan(DIFF)}
    return {"flagged": sorted(flagged), "missed": sorted(SECRETS - flagged), "false alarms": sorted(flagged - SECRETS)}


if __name__ == "__main__":
    for i, kind in scan(DIFF):
        print(f"line {i:>2}  {kind:<44} {DIFF[i - 1][:50]}")
    print(measure())
