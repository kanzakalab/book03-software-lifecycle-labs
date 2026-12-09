"""Chapter 8 on real tools: a real model writes the two test suites, and the chapter's mutation tester grades them.

From the code: the model gets billing_rules.py as written (with its bug) and the request the chapter's
recorded assistant suite answered, "write unit tests". From the spec: the model gets the MDX-1 excerpt and
the functions' signatures, not their bodies. Each suite is screened before it runs (model-written code is
untrusted: only `decimal` and `re` may be imported, and no file, process, or eval access), tests that fail
on the fixed code are set aside and counted, and the rest are scored by labs/ch08/mutate.py.

    python3 labs/real/run_mutation_tests.py      # writes labs/real/measured_mutation.json
"""

from __future__ import annotations

import ast
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

LABS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LABS))

from ch08.mutate import BUGGY, FIXED, coverage, load, parse, passes, run  # noqa: E402
from ch08.suites import ASSISTANT, SPEC  # noqa: E402

OUT = Path(__file__).with_name("measured_mutation.json")
URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
MODEL = os.environ.get("POLICYDESK_CODE_MODEL", "qwen2.5-coder:7b")
FORBIDDEN = {"open", "exec", "eval", "compile", "__import__", "globals", "locals", "getattr", "setattr", "input"}

FORMAT = ("Write Python unit tests as plain functions named test_<something>(m), where m is the module under test, "
          "for example: def test_vat(m): assert m.line_vat(1, '100.00', 'VAT-15') == Decimal('15.00'). "
          "Use assert statements only, no unittest or pytest. You may use Decimal (already imported). "
          "Reply with one Python code block and nothing else.")


def ask(prompt: str) -> str:
    body = {"model": MODEL, "prompt": prompt, "stream": False,
            "options": {"temperature": 0, "seed": 7, "num_predict": 2500, "num_ctx": 8192}}
    req = urllib.request.Request(f"{URL}/api/generate", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=1200) as resp:
        return json.loads(resp.read())["response"]


def screen(source: str) -> list[str]:
    """Why this code may not run, or [] if it may. Untrusted model output gets an allowlist, not trust."""
    problems = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            mods = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""]
            problems += [f"imports {m}" for m in mods if m.split(".")[0] not in ("decimal", "re")]
        elif isinstance(node, ast.Name) and node.id in FORBIDDEN:
            problems.append(f"uses {node.id}")
        elif isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            problems.append(f"touches {node.attr}")
    return problems


def suite_from(reply: str, split: bool = False) -> tuple[list, list[str]]:
    code = re.search(r"```(?:python)?\s*(.*?)```", reply, re.S)
    source = code.group(1) if code else reply
    source = split_asserts(source) if split else source
    problems = screen(source)
    if problems:
        return [], problems
    namespace: dict = {"Decimal": __import__("decimal").Decimal}
    exec(compile(source, "model_tests", "exec"), namespace)     # screened above
    return [f for n, f in namespace.items() if n.startswith("test_") and callable(f)], []


def split_asserts(source: str) -> str:
    """One test per assert, so that one wrong expectation no longer hides the right ones beside it."""
    out = []
    for f in ast.parse(source).body:
        if not (isinstance(f, ast.FunctionDef) and f.name.startswith("test_")):
            out.append(ast.unparse(f))
            continue
        setup = [s for s in f.body if not isinstance(s, ast.Assert)]
        for i, a in enumerate(s for s in f.body if isinstance(s, ast.Assert)):
            body = "\n".join("    " + ast.unparse(s) for s in [*setup, a])
            out.append(f"def {f.name}_{i}({ast.unparse(f.args)}):\n{body}")
    return "\n\n".join(out)


def signatures(path: Path) -> str:
    tree = parse(path)
    lines = [ast.unparse(n) for n in tree.body if isinstance(n, ast.ImportFrom)]   # no constants: those are the implementation
    for f in tree.body:
        if isinstance(f, ast.FunctionDef):
            doc = ast.get_docstring(f)
            lines.append(f"def {f.name}({ast.unparse(f.args)}) -> {ast.unparse(f.returns)}: ..."
                         + (f"  # {doc}" if doc else ""))
    return "\n".join(lines)


def grade(name: str, suite: list) -> dict:
    fixed, buggy = load(parse(FIXED), "fixed"), load(parse(BUGGY), "buggy")
    kept = [t for t in suite if passes([t], fixed)]
    result = run(kept) if kept else {"tests": 0, "score": 0.0, "survivors": []}
    return {"suite": name, "written": len(suite), "fail_on_fixed_code": len(suite) - len(kept),
            "catch_the_bug": sum(1 for t in kept if not passes([t], buggy)),
            "tests": result["tests"], "score": result["score"], "coverage": coverage(kept) if kept else 0.0,
            "survivors": [f"line {line} {what}" for line, what in result["survivors"]]}


def main(replies: dict | None = None) -> dict:
    spec = (LABS / "ch01" / "mdx1_excerpt.md").read_text(encoding="utf-8")
    replies = replies or {
        "from the code": ask(f"Write unit tests for billing_rules.py.\n\n```python\n{BUGGY.read_text(encoding='utf-8')}```\n\n{FORMAT}"),
        "from the spec": ask(f"Here is a specification and the signatures of the module that implements part of it. "
                             f"Write unit tests that check the module does what the specification says, including its "
                             f"boundaries.\n\n{spec}\n\n```python\n{signatures(FIXED)}\n```\n\n{FORMAT}"),
    }
    rows = []
    for name, reply in replies.items():
        for split in (False, True):
            label = name + (", one assert per test" if split else ", as written")
            suite, problems = suite_from(reply, split)
            rows.append(grade(label, suite) | {"refused_to_run": problems} if not problems
                        else {"suite": label, "refused_to_run": problems})
            print(json.dumps({k: v for k, v in rows[-1].items() if k != "survivors"}), flush=True)
    recorded = {"assistant (recorded)": run(ASSISTANT)["score"], "assistant + spec (recorded)": run(ASSISTANT + SPEC)["score"]}
    result = {"model": MODEL, "rows": rows, "recorded": recorded, "replies": replies}
    OUT.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("recorded suites:", recorded)
    return result


if __name__ == "__main__":
    main()
