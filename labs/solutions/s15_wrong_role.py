"""Ch. 15, Exercise 2: a deploy approved by someone without the deploy role."""
from ch15.pipeline import run
from ch15.runs import HUMANS, RUNS


def fifth_run() -> dict:
    change = dict(RUNS["run 4"], approvals=HUMANS[:2] + [{"gate": "deploy", "by": "Lamia", "note": "ship it"}])
    return run(change)
