"""Accessibility audit, structural snapshot, and a size budget for rendered HTML, with the standard library.

    python3 labs/ch05/audit.py
"""

from __future__ import annotations

import re
import sys
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch05.components import VERSIONS, has_bangla  # noqa: E402
from shared.invoicing.db import connect, seed  # noqa: E402
from shared.invoicing.mdx1 import build  # noqa: E402

TEXT_ON = "#ffffff"
MIN_CONTRAST = 4.5        # WCAG 2.x level AA for normal text
NODE_BUDGET = 4000        # elements for a 500-line document, the largest MDX-1 allows


class Tree(HTMLParser):
    """A flat record of elements and text, enough for the checks below."""

    def __init__(self) -> None:
        super().__init__()
        self.stack, self.elements, self.texts, self.css = [], [], [], ""

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        el = {"tag": tag, "attrs": a, "text": "", "parents": [e["tag"] for e in self.stack],
              "lang": next((e["attrs"].get("lang") for e in reversed(self.stack) if e["attrs"].get("lang")), None)
              if not a.get("lang") else a["lang"]}
        self.elements.append(el)
        if tag not in ("svg", "path", "br", "img", "input"):
            self.stack.append(el)

    def handle_endtag(self, tag):
        while self.stack and self.stack[-1]["tag"] != tag:
            self.stack.pop()
        if self.stack:
            self.stack.pop()

    def handle_data(self, data):
        if self.stack and self.stack[-1]["tag"] == "style":
            self.css += data
            return
        if data.strip():
            owner = self.stack[-1] if self.stack else None
            self.texts.append((data, owner["lang"] if owner else None, owner))
            for e in self.stack:
                e["text"] += data


def parse(html: str) -> Tree:
    t = Tree()
    t.feed(html)
    return t


def luminance(hex_color: str) -> float:
    rgb = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(fg: str, bg: str) -> float:
    a, b = sorted((luminance(fg), luminance(bg)), reverse=True)
    return round((a + 0.05) / (b + 0.05), 2)


def audit(html: str) -> list[str]:
    t, issues = parse(html), []
    levels = [int(e["tag"][1]) for e in t.elements if re.fullmatch(r"h[1-6]", e["tag"])]
    if levels and levels[0] > 2:
        issues.append(f"heading starts at h{levels[0]}: the page's h1 is followed by h2")
    for e in t.elements:
        if e["tag"] == "button" and not e["attrs"].get("aria-label") and not e["text"].strip():
            issues.append("button has no accessible name")
        if e["tag"] == "img" and "alt" not in e["attrs"]:
            issues.append("image without alt text")
    if any(e["attrs"].get("class") == "grid" for e in t.elements) and not any(e["tag"] == "table" for e in t.elements):
        issues.append("tabular data without a table: screen readers cannot read it by row and column")
    if any(e["tag"] == "table" for e in t.elements) and not any(e["tag"] == "th" for e in t.elements):
        issues.append("table without header cells")
    for text, lang, _ in t.texts:
        if has_bangla(text) and lang != "bn":
            issues.append(f"Bangla text without lang=\"bn\": {text.strip()[:20]}")
            break
    for cls, color in re.findall(r"\.([\w-]+) \{ color: (#[0-9a-f]{6}); \}", t.css):
        ratio = contrast(color, TEXT_ON)
        if ratio < MIN_CONTRAST:
            issues.append(f".{cls} text contrast {ratio}:1 is below {MIN_CONTRAST}:1")
    return issues


def snapshot(html: str) -> list[str]:
    """A structural snapshot: element paths and visible text, without styling. Diff two to spot changes."""
    t = parse(html)
    out = []
    for e in t.elements:
        if e["tag"] in ("style", "svg"):
            continue
        out.append("/".join(e["parents"][-2:] + [e["tag"]]))
    out += [f"text:{x.strip()}" for x, _, _ in t.texts]
    return out


def snapshot_diff(old: str, new: str) -> dict[str, int]:
    a, b = snapshot(old), snapshot(new)
    return {"removed": len(set(a) - set(b)), "added": len(set(b) - set(a))}


def node_count(html: str) -> int:
    return len(parse(html).elements)


def sample(lines: int = 0) -> dict:
    """A seeded document, optionally padded to a given number of lines, with a Bangla store name."""
    db = connect()
    seed(db)
    db.execute("UPDATE stores SET store_name = ? WHERE store_code = (SELECT store_code FROM invoices "
               "WHERE invoice_no = 'INV-00010')", ("মেঘদূত মিরপুর",))
    doc = build(db, "INV-00010")
    if lines:
        doc["lines"] = (doc["lines"] * (lines // len(doc["lines"]) + 1))[:lines]
    return doc


def regressions(old: str, new: str) -> list[str]:
    """Accessibility issues the new version has and the old one did not."""
    before = set(audit(old))
    return [i for i in audit(new) if i not in before]


if __name__ == "__main__":
    doc, big = sample(), sample(500)
    base = VERSIONS["baseline"](doc)
    for name, render in VERSIONS.items():
        html = render(doc)
        print(f"{name:<10} issues {len(audit(html))}, new vs baseline {len(regressions(base, html))}, "
              f"snapshot {snapshot_diff(base, html)}, nodes at 500 lines {node_count(render(big))}")
        for i in audit(html):
            print(f"    {i}")
