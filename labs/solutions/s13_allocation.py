"""Ch. 13, Exercise 3: allocated VAT always sums to the issued VAT, and exempt lines are never adjusted."""
import random
from decimal import Decimal

from ch13.archive import allocate, issued_vat


def holds(n: int = 2000, seed: int = 13) -> bool:
    rng = random.Random(seed)
    for _ in range(n):
        sign = -1 if rng.random() < 0.3 else 1
        lines = [(i, f"{rng.randint(1, 99999) / 100:.2f}", sign * rng.randint(1, 30),
                  "VAT-0X" if rng.random() < 0.2 else "VAT-7B") for i in range(1, rng.randint(1, 8) + 1)]
        issued = issued_vat([(p, q, c) for _, p, q, c in lines])
        vats = allocate(lines, issued)
        if sum(vats) != issued or any(v != Decimal("0.00") for v, (_, _, _, c) in zip(vats, lines) if c == "VAT-0X"):
            return False
    return True
