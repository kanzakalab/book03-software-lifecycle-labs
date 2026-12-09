"""One deliberate violation per policy, each applied to the compliant plan. A policy that does not fail on its
own violation, or that fails on another policy's (unless the overlap is listed), is a bug in the policy."""

from __future__ import annotations

import copy

from ch10.plans import FIXED, change, rule


def _after(plan: list[dict], address: str) -> dict:
    return next(c for c in plan if c["address"] == address)["change"]["after"]


def _drop(plan: list[dict], address: str) -> list[dict]:
    return [c for c in plan if c["address"] != address]


def _set(address, key, value):
    def breaker(plan):
        _after(plan, address)[key] = value
        return plan
    return breaker


BREAKERS = {
    "p01_no_public_ingress_but_https_to_lb": lambda p: (_after(p, "aws_security_group.lb")["ingress"].append(rule(80, "0.0.0.0/0")), p)[1],
    "p02_no_ssh_from_anywhere": lambda p: (_after(p, "aws_security_group.lb")["ingress"].append(rule(0, "0.0.0.0/0", 1024)), p)[1],
    "p03_db_not_public": _set("aws_db_instance.billing", "publicly_accessible", True),
    "p04_db_in_private_subnets": _set("aws_db_instance.billing", "db_subnet_group_name", "public"),
    "p05_db_encrypted": _set("aws_db_instance.billing", "storage_encrypted", False),
    "p06_db_deletion_protection": _set("aws_db_instance.billing", "deletion_protection", False),
    "p07_db_backups_7_days": _set("aws_db_instance.billing", "backup_retention_period", 6),
    "p08_bucket_blocks_public_access": _set("aws_s3_bucket_public_access_block.exports", "restrict_public_buckets", False),
    "p09_bucket_encrypted_with_kms": lambda p: _drop(p, "aws_s3_bucket_server_side_encryption_configuration.exports"),
    "p10_bucket_versioned": _set("aws_s3_bucket_versioning.exports", "versioning_configuration", [{"status": "Suspended"}]),
    "p11_worker_egress_only_to_meghdut_and_db": lambda p: (_after(p, "aws_security_group.worker")["egress"].append(rule(443, "0.0.0.0/0")), p)[1],
    "p12_required_tags": lambda p: (_after(p, "aws_s3_bucket.exports")["tags"].pop("data-class"), p)[1],
    "p13_approved_region": lambda p: p + [change("aws_subnet.private_b", {"cidr_block": "10.40.12.0/24",
                                                                         "availability_zone": "us-east-1a",
                                                                         "map_public_ip_on_launch": False,
                                                                         "tags": dict(_after(p, "aws_vpc.mdx1")["tags"])})],
    "p14_no_stateful_delete_or_replace": lambda p: [dict(c, change={**c["change"], "actions": ["delete", "create"]})
                                                    if c["address"] == "aws_s3_bucket.exports" else c for c in p],
    "p15_vpc_flow_logs": lambda p: _drop(p, "aws_flow_log.mdx1"),
}


# SSH from anywhere is also public ingress: this overlap is deliberate, and listed so that no other one is.
OVERLAPS = {"p02_no_ssh_from_anywhere": ["p01_no_public_ingress_but_https_to_lb"]}


def broken(policy: str) -> list[dict]:
    return BREAKERS[policy](copy.deepcopy(FIXED))
