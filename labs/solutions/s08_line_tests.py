"""Ch. 8, Exercise 1: for each surviving mutant, which tests executed its line."""
import sys

from ch08.mutate import load, parse, run


def tests_on_line(suite: list, line: int) -> list[str]:
    module, hit = load(parse(), "covered"), []
    for test in suite:
        seen = set()

        def tracer(frame, event, arg):
            if frame.f_code.co_filename == "covered" and event == "line":
                seen.add(frame.f_lineno)
            return tracer

        sys.settrace(tracer)
        try:
            test(module)
        except Exception:
            pass
        finally:
            sys.settrace(None)
        if line in seen:
            hit.append(test.__name__)
    return hit


def survivors_with_tests(suite: list) -> list[tuple[int, str, int]]:
    """(line, mutation, how many tests ran that line)."""
    return [(line, what, len(tests_on_line(suite, line))) for line, what in run(suite)["survivors"]]
