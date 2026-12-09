"""Plans for the MDX-1 delivery network, in the shape of `terraform show -json` (resource_changes only, abridged).

ASSISTANT: the plan from the assistant's first Terraform. FIXED: after review. CLEANUP: a later "tidy-up" change.
"""

from __future__ import annotations

import copy

TAGS = {"owner": "billing-integrations", "cost-centre": "CC-214", "data-class": "financial"}


def change(address: str, after: dict, actions: tuple[str, ...] = ("create",)) -> dict:
    kind, name = address.split(".")
    return {"address": address, "type": kind, "name": name, "change": {"actions": list(actions), "after": after}}


def rule(port: int, cidr: str, to: int | None = None) -> dict:
    return {"from_port": port, "to_port": port if to is None else to, "protocol": "tcp", "cidr_blocks": [cidr]}


def _assistant() -> list[dict]:
    return [
        change("aws_vpc.mdx1", {"cidr_block": "10.40.0.0/16", "tags": dict(TAGS)}),
        change("aws_subnet.public_a", {"cidr_block": "10.40.1.0/24", "availability_zone": "ap-southeast-1a",
                                       "map_public_ip_on_launch": True, "tags": dict(TAGS)}),
        change("aws_subnet.private_a", {"cidr_block": "10.40.11.0/24", "availability_zone": "ap-southeast-1a",
                                        "map_public_ip_on_launch": False, "tags": dict(TAGS)}),
        change("aws_security_group.lb", {"ingress": [rule(443, "0.0.0.0/0"), rule(80, "0.0.0.0/0")],
                                         "egress": [rule(0, "0.0.0.0/0", 65535)], "tags": dict(TAGS)}),
        change("aws_security_group.worker", {"ingress": [rule(22, "0.0.0.0/0")],
                                             "egress": [rule(0, "0.0.0.0/0", 65535)], "tags": {"owner": "billing-integrations"}}),
        change("aws_security_group.db", {"ingress": [rule(5432, "10.40.0.0/16")], "egress": [], "tags": dict(TAGS)}),
        change("aws_db_instance.billing", {"identifier": "mdx1-billing", "engine": "postgres", "publicly_accessible": True,
                                           "db_subnet_group_name": "public", "storage_encrypted": False,
                                           "deletion_protection": False, "backup_retention_period": 1, "tags": dict(TAGS)}),
        change("aws_s3_bucket.exports", {"bucket": "ledgerline-mdx1-exports", "tags": dict(TAGS)}),
    ]


def _fixed() -> list[dict]:
    plan = _assistant()
    by = {c["address"]: c["change"]["after"] for c in plan}
    by["aws_security_group.lb"]["ingress"] = [rule(443, "0.0.0.0/0")]
    by["aws_security_group.lb"]["egress"] = [rule(8443, "10.40.11.0/24")]
    by["aws_security_group.worker"].update({"ingress": [rule(8443, "10.40.1.0/24")],
                                            "egress": [rule(443, "203.0.113.0/28"), rule(5432, "10.40.11.0/24")],
                                            "tags": dict(TAGS)})
    by["aws_db_instance.billing"].update({"publicly_accessible": False, "db_subnet_group_name": "private",
                                          "storage_encrypted": True, "deletion_protection": True,
                                          "backup_retention_period": 14})
    return plan + [
        change("aws_s3_bucket_public_access_block.exports", {"bucket": "ledgerline-mdx1-exports", "block_public_acls": True,
                                                             "block_public_policy": True, "ignore_public_acls": True,
                                                             "restrict_public_buckets": True}),
        change("aws_s3_bucket_versioning.exports", {"bucket": "ledgerline-mdx1-exports",
                                                    "versioning_configuration": [{"status": "Enabled"}]}),
        change("aws_s3_bucket_server_side_encryption_configuration.exports",
               {"bucket": "ledgerline-mdx1-exports",
                "rule": [{"apply_server_side_encryption_by_default": [{"sse_algorithm": "aws:kms"}]}]}),
        change("aws_flow_log.mdx1", {"vpc_id": "aws_vpc.mdx1", "traffic_type": "ALL", "tags": dict(TAGS)}),
    ]


def _cleanup() -> list[dict]:
    """The assistant was asked to 'make resource names consistent'. Renaming the database identifier replaces it."""
    plan = copy.deepcopy(_fixed())
    for c in plan:
        c["change"]["actions"] = ["no-op"]
    db = next(c for c in plan if c["address"] == "aws_db_instance.billing")
    db["change"]["actions"] = ["delete", "create"]
    db["change"]["after"]["identifier"] = "ledgerline-mdx1-billing"
    return plan


ASSISTANT, FIXED, CLEANUP = _assistant(), _fixed(), _cleanup()
