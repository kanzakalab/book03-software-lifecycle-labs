"""Contract-first: validate examples and the provider against the contract, check consumers' expectations,
detect breaking changes between versions, and generate a client from the contract.

    python3 labs/ch03/contract.py
"""

from __future__ import annotations

import json
import re
from pathlib import Path

HERE = Path(__file__).parent
TYPES = {"string": str, "integer": int, "number": (int, float), "object": dict, "array": list, "boolean": bool}


def load(name: str) -> dict:
    return json.loads((HERE / name).read_text(encoding="utf-8"))


# ---- validation ---------------------------------------------------------------------------
def validate(value, schema: dict, schemas: dict, path: str = "$") -> list[str]:
    if "$ref" in schema:
        return validate(value, schemas[schema["$ref"]], schemas, path)
    t = schema.get("type")
    if t and (not isinstance(value, TYPES[t]) or (t in ("integer", "number") and isinstance(value, bool))):
        return [f"{path}: expected {t}, got {type(value).__name__}"]
    errors = []
    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{path}: {value!r} not in {schema['enum']}")
    if t == "object":
        errors += [f"{path}: missing {k}" for k in schema.get("required", []) if k not in value]
        for k, sub in schema.get("properties", {}).items():
            if k in value:
                errors += validate(value[k], sub, schemas, f"{path}.{k}")
    if t == "array":
        for i, item in enumerate(value):
            errors += validate(item, schema["items"], schemas, f"{path}[{i}]")
    return errors


def operations(contract: dict):
    for path, ops in contract["paths"].items():
        for method, op in ops.items():
            yield path, method, op


def examples_valid(contract: dict) -> list[str]:
    schemas = contract["components"]["schemas"]
    return [f"{m.upper()} {p} {code}: {e}" for p, m, op in operations(contract)
            for code, r in op["responses"].items()
            for e in validate(r["example"], {"$ref": r["schema"]}, schemas)]


# ---- the provider: Ledgerline's implementation of the status API --------------------------
DOCS = {"INV-00102": {"supplier_invoice_no": "INV-00102", "store_code": "MG-042", "status": "accepted",
                           "total": "17250.00", "attempts": 1},
        "INV-00103": {"supplier_invoice_no": "INV-00103", "store_code": "MG-007", "status": "held",
                           "total": "1725.00", "attempts": 4}}


def provider(method: str, path: str, query: dict | None = None) -> tuple[int, dict]:
    m = re.fullmatch(r"/v1/documents/([\w-]+)", path)
    if method == "get" and m:
        doc = DOCS.get(m.group(1))
        return (200, doc) if doc else (404, {"error": "not found"})
    if method == "get" and path == "/v1/documents":
        q = query or {}
        items = [d for d in DOCS.values() if all(d.get(k) == v for k, v in q.items())]
        return 200, {"items": items}
    return 404, {"error": "not found"}


def provider_conforms(contract: dict) -> list[str]:
    """Call the provider for each operation and validate every response against the contract."""
    schemas = contract["components"]["schemas"]
    calls = [("get", "/v1/documents/INV-00102", None), ("get", "/v1/documents/INV-0000-00000", None),
             ("get", "/v1/documents", {"store_code": "MG-042"}), ("get", "/v1/documents", None)]
    problems = []
    for method, path, query in calls:
        code, body = provider(method, path, query)
        op = next(op for p, m, op in operations(contract)
                  if m == method and re.fullmatch(re.sub(r"\{\w+\}", r"[\\w-]+", p), path))
        spec = op["responses"].get(str(code))
        if spec is None:
            problems.append(f"{path}: status {code} is not in the contract")
            continue
        problems += [f"{path}: {e}" for e in validate(body, {"$ref": spec["schema"]}, schemas)]
    return problems


# ---- the consumer: what Meghdut's reconciliation job reads ---------------------------------
MEGHDUT_READS = {"supplier_invoice_no": "string", "status": "string", "total": "string"}


def consumer_breaks(contract: dict) -> list[str]:
    props = contract["components"]["schemas"]["Document"]["properties"]
    return [f"Meghdut reads '{f}' as {t}: " + ("missing" if f not in props else f"now {props[f]['type']}")
            for f, t in MEGHDUT_READS.items() if f not in props or props[f]["type"] != t]


# ---- breaking-change detection -----------------------------------------------------------
def breaking_changes(old: dict, new: dict) -> list[tuple[str, str]]:
    """(severity, change): 'breaking' fails the build unless the major version rises; 'risky' needs a reviewer."""
    out = []
    old_ops = {(p, m): op for p, m, op in operations(old)}
    new_ops = {(p, m): op for p, m, op in operations(new)}
    for key in old_ops.keys() - new_ops.keys():
        out.append(("breaking", f"operation removed: {key[1].upper()} {key[0]}"))
    for key in old_ops.keys() & new_ops.keys():
        old_params = {p["name"]: p for p in old_ops[key].get("parameters", [])}
        for p in new_ops[key].get("parameters", []):
            was = old_params.get(p["name"])
            if p.get("required") and (was is None or not was.get("required")):
                out.append(("breaking", f"{key[1].upper()} {key[0]}: parameter '{p['name']}' is now required"))
        for p in new_ops[key].get("parameters", []):
            if p["name"] not in old_params and not p.get("required"):
                out.append(("safe", f"{key[1].upper()} {key[0]}: optional parameter '{p['name']}' added"))
        for code in old_ops[key]["responses"].keys() - new_ops[key]["responses"].keys():
            out.append(("breaking", f"{key[1].upper()} {key[0]}: response {code} removed"))
    o, n = old["components"]["schemas"], new["components"]["schemas"]
    for name in o.keys() & n.keys():
        op_, np_ = o[name].get("properties", {}), n[name].get("properties", {})
        for f in op_.keys() - np_.keys():
            out.append(("breaking", f"{name}.{f} removed (or renamed)"))
        for f in op_.keys() & np_.keys():
            if op_[f].get("type") != np_[f].get("type"):
                out.append(("breaking", f"{name}.{f} type {op_[f].get('type')} -> {np_[f].get('type')}"))
            added = set(np_[f].get("enum", [])) - set(op_[f].get("enum", []))
            if op_[f].get("enum") and added:
                out.append(("risky", f"{name}.{f} gains values {sorted(added)}: strict consumers may reject them"))
        for f in np_.keys() - op_.keys():
            out.append(("safe", f"{name}.{f} added"))
    return sorted(out)


def version_ok(old: dict, new: dict) -> bool:
    """A breaking change needs a new major version; anything else may keep it."""
    major = lambda c: int(c["info"]["version"].split(".")[0])  # noqa: E731
    breaking = any(sev == "breaking" for sev, _ in breaking_changes(old, new))
    return not breaking or major(new) > major(old)


# ---- a client generated from the contract ----------------------------------------------------
def generate_client(contract: dict) -> str:
    """One method per operation; path parameters become arguments, query parameters keyword arguments."""
    lines = ["class StatusClient:", "    def __init__(self, transport):", "        self.transport = transport", ""]
    for path, method, op in operations(contract):
        params = op.get("parameters", [])
        pos = [p["name"] for p in params if p["in"] == "path"]
        kw = [p["name"] for p in params if p["in"] == "query"]
        name = method + "_" + ("document" if pos else "documents")
        sig = ", ".join(["self", *pos, *(f"{k}=None" for k in kw)])
        lines += [f"    def {name}({sig}):",
                  f"        path = {path!r}" + "".join(f".replace('{{{p}}}', {p})" for p in pos),
                  "        query = {k: v for k, v in {" + ", ".join(f"{k!r}: {k}" for k in kw) + "}.items() if v is not None}",
                  f"        return self.transport({method!r}, path, query or None)", ""]
    return "\n".join(lines)


def gate(old_name: str, new_name: str) -> int:
    """The CI step: exit 1 when a breaking change keeps its major version, or a consumer breaks."""
    old, new = load(old_name), load(new_name)
    problems = ([] if version_ok(old, new) else ["breaking change without a new major version"]) + \
        consumer_breaks(new) + examples_valid(new)
    for p in problems:
        print("FAIL", p)
    return 1 if problems else 0


if __name__ == "__main__":
    import sys
    if len(sys.argv) == 4 and sys.argv[1] == "--gate":
        raise SystemExit(gate(sys.argv[2], sys.argv[3]))
    v1, ai, v11 = load("contract_v1.json"), load("contract_ai_change.json"), load("contract_v1_1.json")
    print("examples valid:", examples_valid(v1) or "yes", "| provider conforms:", provider_conforms(v1) or "yes")
    for name, new in (("assistant's change", ai), ("v1.1", v11)):
        print(f"\n{name}: version {new['info']['version']}, allowed: {version_ok(v1, new)}")
        for sev, change in breaking_changes(v1, new):
            print(f"  {sev:<9} {change}")
        for b in consumer_breaks(new):
            print(f"  consumer  {b}")
