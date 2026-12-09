"""Four runs of T-320 through the pipeline, as they happened."""

from ch15.change import CODE, CODE_FIRST, REQUIREMENTS, SPEC, SPEC_DRAFT, TICKET, contract

HUMANS = [{"gate": "spec", "by": "Kolin", "note": "AC4 added for 4xx; Mehreen confirmed the hold report on the issue log"},
          {"gate": "merge", "by": "Lamia", "note": "read the diff, the review, and the mutation survivors"},
          {"gate": "deploy", "by": "Jasim", "note": "canary on two stores first; rollback is the previous image"}]


def _change(spec, code, approvals):
    return {"ticket": TICKET, "spec": spec, "contract": contract(), "code": code, "requirements": REQUIREMENTS,
            "approvals": approvals}


RUNS = {
    "run 1": _change(SPEC_DRAFT, CODE_FIRST, [{"gate": g, "by": "assistant", "note": "looks good"} for g in ("spec", "merge", "deploy")]),
    "run 2": _change(SPEC, CODE_FIRST, HUMANS),
    "run 3": _change(SPEC, CODE, [HUMANS[0], {"gate": "merge", "by": "assistant", "note": "all checks pass"}, HUMANS[2]]),
    "run 4": _change(SPEC, CODE, HUMANS),
}
