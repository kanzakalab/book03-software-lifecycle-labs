"""Ticket to deploy: every earlier chapter's check as a stage, people at three gates, and a release record.

    python3 labs/ch15/pipeline.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch01.specs import check_spec, load as load_spec, sections  # noqa: E402
from ch03.contract import breaking_changes, load as load_contract, version_ok  # noqa: E402
from ch07.review import run_specialists  # noqa: E402
from ch08.mutate import run as mutation_run  # noqa: E402
from ch08.suites import ASSISTANT as UNIT, SPEC as SPEC_TESTS, SURVIVORS  # noqa: E402
from ch10.plans import FIXED as NETWORK  # noqa: E402
from ch10.policy import failed as policy_failures  # noqa: E402
from ch11.deps import gate as dependency_gate  # noqa: E402
from ch11.secret_scan import scan  # noqa: E402
from ch12.docagent import DECISION, DRAFTS, remaining, route  # noqa: E402

ROSTER = {"Kolin": {"spec", "merge"}, "Lamia": {"merge"}, "Jasim": {"deploy"}, "Maya": {"deploy", "spec"}}
AUTHORS = {"Rafi", "assistant"}
MUTATION_BAR = 0.95


def stage_spec(change: dict) -> tuple[bool, str]:
    text, _, _ = load_spec()
    found = check_spec(change["spec"], change["ticket"], set(sections(text)))
    return not found, f"{len(found)} findings" + "".join(f"; {f.kind}: {f.detail}" for f in found)


def stage_contract(change: dict) -> tuple[bool, str]:
    old, new = load_contract("contract_v1_1.json"), change["contract"]
    changes = breaking_changes(old, new)
    ok = version_ok(old, new) and not any(sev == "breaking" for sev, _ in changes)
    return ok, f"{new['info']['version']}: " + "; ".join(f"{s} {c}" for s, c in changes)


def stage_review(change: dict) -> tuple[bool, str]:
    comments = run_specialists(diffs=[{"id": change["ticket"]["id"], "lines": change["code"], "issues": []}])
    return not comments, f"{len(comments)} comments" + "".join(f"; line {c[1]} {c[2]}: {c[3]}" for c in comments)


def stage_tests(change: dict) -> tuple[bool, str]:
    r = mutation_run(UNIT + SPEC_TESTS + SURVIVORS)
    return r["score"] >= MUTATION_BAR, f"mutation score {r['score']}, survivors {r['survivors']} (recorded as equivalent)"


def stage_security(change: dict) -> tuple[bool, str]:
    verdicts = {r: v for r, (v, _) in dependency_gate(change["requirements"]).items()}
    secrets = scan(change["code"])
    ok = set(verdicts.values()) <= {"ok"} and not secrets
    return ok, f"dependencies {sorted(set(verdicts.values()))}, secrets {len(secrets)}"


def stage_docs(change: dict) -> tuple[bool, str]:
    approved = [d for d in DRAFTS if route(d) == "approval"]
    left = remaining(approved + [DECISION])
    return not left, f"{len(left)} drift findings"


def stage_infra(change: dict) -> tuple[bool, str]:
    bad = policy_failures(NETWORK)
    return not bad, f"{15 - len(bad)} of 15 policies pass"


STAGES = [("spec", stage_spec), ("gate:spec", None), ("contract", stage_contract), ("review", stage_review),
          ("tests", stage_tests), ("security", stage_security), ("docs", stage_docs), ("gate:merge", None),
          ("infra", stage_infra), ("gate:deploy", None)]


def approved(change: dict, gate: str) -> tuple[bool, str]:
    """A gate opens for a person on the roster with that gate's role, who did not write the change."""
    for a in change["approvals"]:
        if a["gate"] == gate:
            if a["by"] in AUTHORS:
                return False, f"refused: {a['by']} wrote the change"
            if gate not in ROSTER.get(a["by"], set()):
                return False, f"refused: {a['by']} does not hold the {gate} role"
            return True, f"approved by {a['by']}: {a['note']}"
    return False, "waiting for approval"


def run(change: dict) -> dict:
    """Run stages in order; stop at the first that fails or the first gate not approved."""
    record = {"ticket": change["ticket"]["id"], "steps": [], "result": "deployable"}
    for name, stage in STAGES:
        ok, evidence = approved(change, name.split(":")[1]) if stage is None else stage(change)
        record["steps"].append({"step": name, "ok": ok, "evidence": evidence})
        if not ok:
            record["result"] = f"stopped at {name}"
            break
    return record


def write(record: dict, folder: Path) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"release-{record['ticket']}.json"
    path.write_text(json.dumps(record, indent=1, ensure_ascii=False), encoding="utf-8")
    return path


if __name__ == "__main__":
    from ch15.runs import RUNS
    for name, change in RUNS.items():
        record = run(change)
        last = record["steps"][-1]
        print(f"{name}: {record['result']} ({last['evidence']})")
    print("release record:", write(run(RUNS["run 4"]), Path("build") / "ch15"))
