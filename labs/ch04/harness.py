"""Run an agent's attempts at T-304 (delivery) through the team's checks, and measure rework.

    python3 labs/ch04/harness.py
"""

from __future__ import annotations

import difflib
import importlib.util
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch00.money_lint import lint  # noqa: E402
from shared.invoicing.db import connect, seed  # noqa: E402

ATTEMPTS = Path(__file__).parent / "attempts"
INVOICE = "INV-00010"


def load(name: str):
    spec = importlib.util.spec_from_file_location(name, ATTEMPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Transport:
    """Meghdut's endpoint, scripted: each call returns the next code (the last one repeats) or times out."""

    def __init__(self, script: list, delay: float = 0.0) -> None:
        self.script, self.delay, self.posts = list(script), delay, 0
        self.lock = threading.Lock()

    def __call__(self, doc: dict) -> int:
        with self.lock:
            self.posts += 1
            step = self.script.pop(0) if len(self.script) > 1 else self.script[0]   # the last answer repeats
        time.sleep(self.delay)
        if step == "timeout":
            raise TimeoutError
        return step


SCENARIOS = {   # name: (script, expected status, expected POSTs, expected waits)
    "accepted first time": ([202], "delivered", 1, []),
    "two timeouts, then accepted": (["timeout", "timeout", 202], "delivered", 3, [30, 90]),
    "409 means already delivered": ([409], "delivered", 1, []),
    "422 is held, not retried": ([422], "held", 1, []),
    "5xx every time: held after four": ([503], "held", 4, [30, 90, 480]),
}


def fresh_db(path: Path | None = None):
    db = connect(path or ":memory:")
    seed(db)
    return db


def behaviour(module) -> list[str]:
    failures = []
    for name, (script, status, posts, waits) in SCENARIOS.items():
        db, t, slept = fresh_db(), Transport(script), []
        got = module.deliver(db, INVOICE, t, slept.append)
        slept = [w for w in slept if w]                     # a zero wait is no wait
        if (got, t.posts, slept) != (status, posts, waits):
            failures.append(f"{name}: got {got}, {t.posts} POSTs, waits {slept}")
    db, t = fresh_db(), Transport([202])
    module.deliver(db, INVOICE, t, lambda s: None)
    module.deliver(db, INVOICE, t, lambda s: None)
    if t.posts != 1:
        failures.append(f"second call after delivery: {t.posts} POSTs")
    return failures


def race(module) -> int:
    """Two workers deliver the same document at the same moment; returns how many POSTs Meghdut saw."""
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "inv.db"
        fresh_db(path).close()
        t, barrier = Transport([202, 202], delay=0.05), threading.Barrier(2)

        def worker() -> None:
            db = connect(path)
            barrier.wait()
            module.deliver(db, INVOICE, t, lambda s: None)
            db.close()

        threads = [threading.Thread(target=worker) for _ in range(2)]
        for th in threads:
            th.start()
        for th in threads:
            th.join()
        return t.posts


def load_reporting(name: str) -> tuple[object, list[str]]:
    """Import an attempt; a missing dependency is a finding, and a placeholder lets the other checks run."""
    import types
    try:
        return load(name), []
    except ModuleNotFoundError as exc:
        sys.modules[exc.name] = types.ModuleType(exc.name)
        try:
            return load(name), [f"cannot import: {exc}"]
        finally:
            del sys.modules[exc.name]


def check(name: str) -> dict:
    module, imports = load_reporting(name)
    source = (ATTEMPTS / f"{name}.py").read_text(encoding="utf-8")
    posts = race(module)
    return {"imports": imports, "lint": [p for _, p in lint(source)], "behaviour": behaviour(module),
            "race": [] if posts == 1 else [f"{posts} POSTs for one document under two workers"]}


def changed_lines(a: str, b: str) -> int:
    """Lines added or removed going from one attempt to the next."""
    return sum(1 for d in difflib.ndiff(a.splitlines(), b.splitlines()) if d[:1] in "+-")


def rework(path: list[str]) -> dict:
    texts = [(ATTEMPTS / f"{n}.py").read_text(encoding="utf-8") for n in path]
    churn = sum(changed_lines(a, b) for a, b in zip(texts, texts[1:]))
    final = len([ln for ln in texts[-1].splitlines() if ln.strip()])
    return {"attempts": len(path), "lines changed after the first attempt": churn,
            "final lines": final, "rework ratio": round(churn / final, 2)}


PATHS = {"ticket only": ["a1_no_conventions", "a2_after_review", "a3_final"],
         "with conventions and spec": ["b1_with_conventions", "a3_final"]}


if __name__ == "__main__":
    for name in ["a1_no_conventions", "a2_after_review", "a3_final", "b1_with_conventions"]:
        r = check(name)
        n = sum(len(v) for v in r.values())
        print(f"{name:<22} {n} finding(s)")
        for kind, items in r.items():
            for item in items:
                print(f"    {kind:<9} {item}")
    print()
    for path, steps in PATHS.items():
        print(f"{path:<27} {rework(steps)}")
