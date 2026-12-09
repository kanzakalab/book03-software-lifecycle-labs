"""Four designs for looking up Meghdut store details, run against the same traffic and constraints.

    python3 labs/ch02/options.py

The directory is Meghdut's store API: about 300 ms a call, at most 100 calls a minute per supplier.
Each MDX-1 document needs its store's name and code. There are 240 stores.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

STORES = 240
INSTANCES = 2                    # Ledgerline runs two copies of the delivery service
DIRECTORY_MS, DIRECTORY_LIMIT = 300.0, 100
LOCAL_MS = {"in-process": 0.05, "redis": 2.0, "table": 0.5}

CONSTRAINTS = {   # from the spec, Jasim, and Arif; every one a number
    "added p95 latency (ms)": 50,
    "directory calls in the busiest minute": DIRECTORY_LIMIT,
    "worst staleness (hours)": 24,
    "new infrastructure to run": 0,
}


@dataclass
class Scenario:
    name: str
    docs_per_minute: list[int]
    cold_start: bool = True      # in-process caches begin empty (after a deploy or a restart)


SCENARIOS = [
    Scenario("busiest hour, caches warm", [50] * 60, cold_start=False),
    Scenario("deploy in the busiest hour", [50] * 60),
    Scenario("re-send after an outage", [334] * 60),
]


@dataclass
class Option:
    name: str
    shared: bool                 # one cache for all instances?
    ttl_hours: float | None      # None: no cache
    store: str | None            # where cached data lives
    prefilled: bool = False      # loaded before traffic (a nightly sync)
    new_infrastructure: int = 0
    calls: list[int] = field(default_factory=list)


OPTIONS = [
    Option("A. call the directory per document", shared=False, ttl_hours=None, store=None),
    Option("B. in-process cache, 24 h", shared=False, ttl_hours=24, store="in-process"),
    Option("C. shared Redis cache, 24 h", shared=True, ttl_hours=24, store="redis", new_infrastructure=1),
    Option("D. nightly sync to a table", shared=True, ttl_hours=24, store="table", prefilled=True),
]


WEIGHTS = [1 / (rank + 1) ** 0.6 for rank in range(STORES)]   # busy stores invoice more, every store invoices


def store_for(rng: random.Random) -> int:
    return rng.choices(range(STORES), weights=WEIGHTS)[0]


def run(option: Option, scenario: Scenario, seed: int = 7) -> dict[str, float]:
    rng = random.Random(seed)
    warm = option.prefilled or option.shared or not scenario.cold_start   # a shared cache outlives a deploy
    caches = [set(range(STORES)) if warm else set() for _ in range(1 if option.shared else INSTANCES)]
    latencies, per_minute = [], []
    for docs in scenario.docs_per_minute:
        calls = 0
        for i in range(docs):
            cache = caches[0 if option.shared else i % INSTANCES]
            store = store_for(rng)
            if option.ttl_hours is None:
                calls += 1
                latencies.append(DIRECTORY_MS)
            elif store in cache:
                latencies.append(LOCAL_MS[option.store])
            else:
                calls += 1
                cache.add(store)
                latencies.append(DIRECTORY_MS + LOCAL_MS[option.store])
        per_minute.append(calls)
    latencies.sort()
    return {
        "added p95 latency (ms)": round(latencies[int(0.95 * len(latencies)) - 1], 2),
        "directory calls in the busiest minute": max(per_minute),
        "worst staleness (hours)": option.ttl_hours or 0,
        "new infrastructure to run": option.new_infrastructure,
    }


def evaluate() -> dict[str, dict[str, dict[str, float]]]:
    """option -> scenario -> metric -> value."""
    return {o.name: {s.name: run(o, s) for s in SCENARIOS} for o in OPTIONS}


def violations(results: dict) -> dict[str, list[str]]:
    out = {}
    for option, by_scenario in results.items():
        broken = []
        for scenario, metrics in by_scenario.items():
            for metric, limit in CONSTRAINTS.items():
                if metrics[metric] > limit:
                    where = "always" if metric == "new infrastructure to run" else scenario
                    broken.append(f"{metric} = {metrics[metric]} > {limit} ({where})")
        out[option] = list(dict.fromkeys(broken))
    return out


if __name__ == "__main__":
    results = evaluate()
    for option, by_scenario in results.items():
        print(option)
        for scenario, m in by_scenario.items():
            print(f"  {scenario:<30} p95 {m['added p95 latency (ms)']:>7} ms   "
                  f"busiest minute {m['directory calls in the busiest minute']:>5} calls")
    print()
    for option, broken in violations(results).items():
        print(f"{option:<38} {'meets every constraint' if not broken else broken[0]}")
        for b in broken[1:]:
            print(f"{'':<38} {b}")
