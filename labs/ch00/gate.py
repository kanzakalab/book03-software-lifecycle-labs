"""Run every candidate through every check, and show which check catches which mistake.

    python3 labs/ch00/gate.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch00.candidates import CANDIDATES  # noqa: E402
from ch00.oracles import ORACLES, disagreement_rate, first_difference  # noqa: E402


def matrix() -> dict[str, dict[str, bool]]:
    """candidate -> check -> passed."""
    return {name: {check: fn(impl) for check, fn in ORACLES.items()} for name, impl in CANDIDATES.items()}


def caught_by(results: dict[str, dict[str, bool]]) -> dict[str, list[str]]:
    """For each check, the wrong candidates it rejects."""
    wrong = [c for c in results if c != "correct"]
    return {check: [c for c in wrong if not results[c][check]] for check in ORACLES}


if __name__ == "__main__":
    m = matrix()
    print(f"{'candidate':<19}" + "".join(f"{c:>17}" for c in ORACLES))
    for name, row in m.items():
        print(f"{name:<19}" + "".join(f"{'pass' if ok else 'FAIL':>17}" for ok in row.values()))
    print()
    print(f"{'candidate':<19}{'wrong on':>10}{'first seen at':>15}")
    for name, impl in CANDIDATES.items():
        if name != "correct":
            print(f"{name:<19}{disagreement_rate(impl):>10.1%}{first_difference(impl):>15}")
