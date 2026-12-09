"""Ch. 1, Exercise 2: a requirement that restricts names to ASCII or Latin contradicts section 2.3."""
import re

from ch01.specs import Finding, check_spec

ASCII_ONLY = re.compile(r"\b(ascii|latin)[- ]only\b|\btransliterat", re.I)


def check_with_text_rule(spec: dict, ticket: dict, known: set[str]) -> list[Finding]:
    found = check_spec(spec, ticket, known)
    for r in spec["requirements"]:
        if ASCII_ONLY.search(r["text"]):
            found.append(Finding(f"{spec['ticket']} {r['id']}", "conflict",
                                 "contradicts section 2.3: names are sent exactly as written"))
    return found
