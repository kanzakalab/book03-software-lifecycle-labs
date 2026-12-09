"""Ch. 7, Exercise 1: one comment per diff line, keeping the specialist whose category the labels use."""
from ch07.review import run_specialists, score

PRIORITY = ["domain", "security", "money", "concurrency", "errors", "tests", "time"]   # domain rules win


def dedupe(comments: list[tuple]) -> list[tuple]:
    best = {}
    for c in comments:
        key = (c[0], c[1])
        if key not in best or PRIORITY.index(c[2]) < PRIORITY.index(best[key][2]):
            best[key] = c
    return sorted(best.values())


def before_after() -> tuple[dict, dict]:
    return score(run_specialists()), score(dedupe(run_specialists()))
