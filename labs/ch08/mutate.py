"""A small mutation tester: change one operator or constant at a time, run the tests, count survivors.

    python3 labs/ch08/mutate.py
"""

from __future__ import annotations

import ast
import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import decimal  # noqa: E402

HERE = Path(__file__).parent
BUGGY, FIXED = HERE / "billing_rules.py", HERE / "billing_rules_fixed.py"

SWAPS = {ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Eq: ast.NotEq,
         ast.NotEq: ast.Eq, ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Div, ast.Div: ast.Mult,
         ast.And: ast.Or, ast.Or: ast.And, ast.Is: ast.IsNot, ast.IsNot: ast.Is}
NAMES = {"ROUND_HALF_UP": "ROUND_HALF_EVEN"}


def points(tree: ast.AST) -> list[tuple[ast.AST, str]]:
    """Every place a mutant can be made, in source order: (node, description)."""
    out = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.BinOp, ast.BoolOp)) and type(node.op) in SWAPS:
            out.append((node, f"{type(node.op).__name__} -> {SWAPS[type(node.op)].__name__}"))
        elif isinstance(node, ast.Compare) and type(node.ops[0]) in SWAPS:
            out.append((node, f"{type(node.ops[0]).__name__} -> {SWAPS[type(node.ops[0])].__name__}"))
        elif isinstance(node, ast.Constant) and type(node.value) is int:
            out.append((node, f"{node.value} -> {node.value + 1}"))
        elif isinstance(node, ast.Constant) and type(node.value) is str and getattr(node, "_in_return", False):
            out.append((node, f"'{node.value}' -> 'MUTANT'"))
        elif isinstance(node, ast.Name) and node.id in NAMES and isinstance(node.ctx, ast.Load):
            out.append((node, f"{node.id} -> {NAMES[node.id]}"))
    return sorted(out, key=lambda p: (p[0].lineno, p[0].col_offset, p[1]))


def parse(source: Path = FIXED) -> ast.Module:
    tree = ast.parse(source.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Return) and isinstance(node.value, ast.Constant):
            node.value._in_return = True
    tree.body = [n for n in tree.body if not (isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant))]
    return tree


def apply(node: ast.AST) -> None:
    if isinstance(node, (ast.BinOp, ast.BoolOp)):
        node.op = SWAPS[type(node.op)]()
    elif isinstance(node, ast.Compare):
        node.ops[0] = SWAPS[type(node.ops[0])]()
    elif isinstance(node, ast.Constant) and type(node.value) is int:
        node.value += 1
    elif isinstance(node, ast.Constant):
        node.value = "MUTANT"
    elif isinstance(node, ast.Name):
        node.id = NAMES[node.id]


def load(tree: ast.Module, name: str = "mutant") -> types.ModuleType:
    module = types.ModuleType(name)
    module.ROUND_HALF_EVEN = decimal.ROUND_HALF_EVEN  # what the rounding mutant swaps in
    exec(compile(ast.fix_missing_locations(tree), name, "exec"), module.__dict__)
    return module


def mutants(source: Path = FIXED) -> list[tuple[int, str, types.ModuleType]]:
    count = len(points(parse(source)))
    out = []
    for i in range(count):
        tree = parse(source)
        node, what = points(tree)[i]
        line = node.lineno
        apply(node)
        out.append((line, what, load(tree)))
    return out


def passes(suite: list, module: types.ModuleType) -> bool:
    for test in suite:
        try:
            test(module)
        except Exception:  # an assertion or a crash: either way the test noticed
            return False
    return True


def failing(suite: list, source: Path = FIXED) -> list[str]:
    """Tests that fail on the unmutated code. Mutation scores mean nothing until this is empty."""
    original = load(parse(source), "original")
    return [t.__name__ for t in suite if not passes([t], original)]


def run(suite: list, source: Path = FIXED) -> dict:
    if failing(suite, source):
        raise ValueError(f"fix the code or the tests first: {failing(suite, source)}")
    survivors = [(line, what) for line, what, m in mutants(source) if passes(suite, m)]
    total = len(points(parse(source)))
    return {"tests": len(suite), "mutants": total,
            "killed": total - len(survivors), "score": round((total - len(survivors)) / total, 2),
            "survivors": survivors}


def coverage(suite: list, source: Path = FIXED) -> float:
    """Fraction of the statement lines inside functions that the suite executes."""
    tree = parse(source)
    wanted = {s.lineno for f in tree.body if isinstance(f, ast.FunctionDef) for s in ast.walk(f)
              if isinstance(s, ast.stmt) and s is not f
              and not (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant))}
    module, seen = load(tree, "covered"), set()

    def tracer(frame, event, arg):
        if frame.f_code.co_filename == "covered" and event == "line":
            seen.add(frame.f_lineno)
        return tracer

    sys.settrace(tracer)
    try:
        passes(suite, module)
    finally:
        sys.settrace(None)
    return round(len(seen & wanted) / len(wanted), 2)


if __name__ == "__main__":
    from ch08.suites import ASSISTANT, PIN, SPEC, SURVIVORS
    print("assistant tests on the code as written:", run(ASSISTANT + [PIN], BUGGY) | {"survivors": "..."},
          "coverage", coverage(ASSISTANT + [PIN], BUGGY))
    print("spec tests failing on the code as written:", failing(SPEC, BUGGY))
    print("assistant tests failing on the fixed code:", failing(ASSISTANT + [PIN]))
    for name, suite in (("assistant", ASSISTANT), ("assistant + spec", ASSISTANT + SPEC),
                        ("assistant + spec + survivors", ASSISTANT + SPEC + SURVIVORS)):
        r = run(suite)
        print(name, {k: v for k, v in r.items() if k != "survivors"}, "coverage", coverage(suite))
        for s in r["survivors"]:
            print("   survives: line", *s)
