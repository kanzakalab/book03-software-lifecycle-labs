"""Fifteen policies for the MDX-1 delivery network, checked against a Terraform plan before anything is applied.

    python3 labs/ch10/policy.py                 # the three recorded plans
    python3 labs/ch10/policy.py plan.json       # any `terraform show -json` output
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

REGIONS = ("ap-southeast-1",)                 # the ADR's approved region
MEGHDUT = "203.0.113.0/28"                    # Meghdut's delivery endpoint (documentation range)
STATEFUL = ("aws_db_instance", "aws_s3_bucket")
REQUIRED_TAGS = ("owner", "cost-centre", "data-class")
TAGGABLE = ("aws_vpc", "aws_subnet", "aws_security_group", "aws_db_instance", "aws_s3_bucket", "aws_flow_log")


def live(plan: list[dict]) -> list[dict]:
    """Resources that exist after the plan is applied."""
    return [c for c in plan if c["change"]["actions"] != ["delete"]]


def of(plan: list[dict], kind: str) -> list[dict]:
    return [c for c in live(plan) if c["type"] == kind]


def bucket_has(plan: list[dict], kind: str, ok) -> list[str]:
    """Buckets with no companion resource of `kind` that satisfies `ok`."""
    covered = {c["change"]["after"]["bucket"] for c in of(plan, kind) if ok(c["change"]["after"])}
    return [b["address"] for b in of(plan, "aws_s3_bucket") if b["change"]["after"]["bucket"] not in covered]


def p01_no_public_ingress_but_https_to_lb(plan):
    return [f"{c['address']} port {r['from_port']}" for c in of(plan, "aws_security_group")
            for r in c["change"]["after"]["ingress"] if "0.0.0.0/0" in r["cidr_blocks"]
            and not (c["name"] == "lb" and r["from_port"] == r["to_port"] == 443)]


def p02_no_ssh_from_anywhere(plan):
    return [c["address"] for c in of(plan, "aws_security_group") for r in c["change"]["after"]["ingress"]
            if r["from_port"] <= 22 <= r["to_port"] and "0.0.0.0/0" in r["cidr_blocks"]]


def p03_db_not_public(plan):
    return [c["address"] for c in of(plan, "aws_db_instance") if c["change"]["after"]["publicly_accessible"]]


def p04_db_in_private_subnets(plan):
    return [c["address"] for c in of(plan, "aws_db_instance") if c["change"]["after"]["db_subnet_group_name"] != "private"]


def p05_db_encrypted(plan):
    return [c["address"] for c in of(plan, "aws_db_instance") if not c["change"]["after"]["storage_encrypted"]]


def p06_db_deletion_protection(plan):
    return [c["address"] for c in of(plan, "aws_db_instance") if not c["change"]["after"]["deletion_protection"]]


def p07_db_backups_7_days(plan):
    return [c["address"] for c in of(plan, "aws_db_instance") if c["change"]["after"]["backup_retention_period"] < 7]


def p08_bucket_blocks_public_access(plan):
    return bucket_has(plan, "aws_s3_bucket_public_access_block",
                      lambda a: all(a[k] for k in ("block_public_acls", "block_public_policy", "ignore_public_acls",
                                                   "restrict_public_buckets")))


def p09_bucket_encrypted_with_kms(plan):
    return bucket_has(plan, "aws_s3_bucket_server_side_encryption_configuration",
                      lambda a: a["rule"][0]["apply_server_side_encryption_by_default"][0]["sse_algorithm"] == "aws:kms")


def p10_bucket_versioned(plan):
    return bucket_has(plan, "aws_s3_bucket_versioning", lambda a: a["versioning_configuration"][0]["status"] == "Enabled")


def p11_worker_egress_only_to_meghdut_and_db(plan):
    return [f"{c['address']} {r['cidr_blocks'][0]}:{r['from_port']}-{r['to_port']}"
            for c in of(plan, "aws_security_group") if c["name"] == "worker" for r in c["change"]["after"]["egress"]
            if not ((r["cidr_blocks"] == [MEGHDUT] and r["from_port"] == r["to_port"] == 443)
                    or (r["from_port"] == r["to_port"] == 5432 and not r["cidr_blocks"][0].startswith("0.")))]


def p12_required_tags(plan):
    return [c["address"] for c in live(plan) if c["type"] in TAGGABLE
            and not all(c["change"]["after"].get("tags", {}).get(t) for t in REQUIRED_TAGS)]


def p13_approved_region(plan):
    return [c["address"] for c in of(plan, "aws_subnet") if not c["change"]["after"]["availability_zone"].startswith(REGIONS)]


def p14_no_stateful_delete_or_replace(plan):
    return [f"{c['address']} {'+'.join(c['change']['actions'])}" for c in plan
            if c["type"] in STATEFUL and "delete" in c["change"]["actions"]]


def p15_vpc_flow_logs(plan):
    logged = {c["change"]["after"]["vpc_id"] for c in of(plan, "aws_flow_log")}
    return [c["address"] for c in of(plan, "aws_vpc") if c["address"] not in logged]


POLICIES = [p01_no_public_ingress_but_https_to_lb, p02_no_ssh_from_anywhere, p03_db_not_public,
            p04_db_in_private_subnets, p05_db_encrypted, p06_db_deletion_protection, p07_db_backups_7_days,
            p08_bucket_blocks_public_access, p09_bucket_encrypted_with_kms, p10_bucket_versioned,
            p11_worker_egress_only_to_meghdut_and_db, p12_required_tags, p13_approved_region,
            p14_no_stateful_delete_or_replace, p15_vpc_flow_logs]


def check(plan: list[dict]) -> dict[str, list[str]]:
    """Policy name -> violations. An empty list passes."""
    return {p.__name__: p(plan) for p in POLICIES}


def failed(plan: list[dict]) -> dict[str, list[str]]:
    return {k: v for k, v in check(plan).items() if v}


def load(path: str) -> list[dict]:
    return json.loads(Path(path).read_text(encoding="utf-8"))["resource_changes"]


if __name__ == "__main__":
    from ch10.plans import ASSISTANT, CLEANUP, FIXED
    plans = {a: load(a) for a in sys.argv[1:]} or {"assistant": ASSISTANT, "fixed": FIXED, "cleanup": CLEANUP}
    for name, plan in plans.items():
        bad = failed(plan)
        print(f"{name}: {len(POLICIES) - len(bad)} of {len(POLICIES)} policies pass")
        for policy, violations in bad.items():
            print(f"  FAIL {policy}: {', '.join(violations)}")
