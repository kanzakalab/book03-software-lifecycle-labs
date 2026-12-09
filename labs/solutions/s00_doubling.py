"""Ch. 0, Exercise 2: doubling every quantity doubles the total exactly."""
import random

from ch00.candidates import CANDIDATES
from ch00.oracles import random_invoice


def doubles(impl, n: int = 500, seed: int = 5) -> bool:
    rng = random.Random(seed)
    for _ in range(n):
        lines = random_invoice(rng, credit=rng.random() < 0.3)
        twice = [dict(ln, qty=ln["qty"] * 2) for ln in lines]
        if impl(twice) != 2 * impl(lines):
            return False
    return True


def rejected() -> list[str]:
    return [name for name, impl in CANDIDATES.items() if not doubles(impl)]
