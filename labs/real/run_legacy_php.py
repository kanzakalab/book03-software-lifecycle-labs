"""Chapter 14 on real tools: real PHP against the lab's Python transcription of the legacy endpoint.

The lab produces its 200 recordings with `legacy()`, a Python transcription that claims to reproduce PHP's
double arithmetic exactly. Here PHP itself runs the controller's arithmetic on the same requests, and the
two answers are compared value by value and as JSON text.

    python3 labs/real/run_legacy_php.py        # needs php on PATH; writes measured_legacy_php.json
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

LABS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LABS))

from ch14.recordings import INVOICES, recordings  # noqa: E402

OUT = Path(__file__).with_name("measured_legacy_php.json")
PHP = shutil.which("php")


def php_answers(recs: list[dict], laravel: bool = True) -> list:
    invoices = {no: {"store_code": inv["store_code"],
                     "lines": [{"line_no": n, **line} for n, line in inv["lines"].items()]} for no, inv in INVOICES.items()}
    payload = {"invoices": invoices, "requests": [{**r["request"], "today": r["recorded_on"]} for r in recs]}
    proc = subprocess.run([PHP, "-d", "display_errors=stderr", str(Path(__file__).with_name("legacy_preview.php"))], input=json.dumps(payload),
                          capture_output=True, text=True, timeout=60,
                          env={**os.environ, "LARAVEL": "1" if laravel else "0"})
    return json.loads(proc.stdout)


def main() -> dict:
    recs = recordings()
    php = php_answers(recs)
    plain = php_answers(recs, laravel=False)
    value_diffs, text_diffs = [], []
    for r, (status, body) in zip(recs, php):
        if status != r["status"] or body != r["response"]:
            value_diffs.append(r["id"])
        if json.dumps(body) != json.dumps(r["response"]):
            text_diffs.append(r["id"])
    by_status = {}
    for r in recs:
        by_status[r["status"]] = by_status.get(r["status"], 0) + 1
    plain_500 = [r["id"] for r, (s, _) in zip(recs, plain) if r["status"] == 500]
    result = {"php": subprocess.run([PHP, "-r", "echo PHP_VERSION;"], capture_output=True, text=True).stdout,
              "recordings": len(recs), "by_status": by_status, "value_differences": value_diffs,
              "json_text_differences": text_diffs,
              "unknown_line_without_laravel": sorted({plain[i][0] for i, r in enumerate(recs) if r["status"] == 500}),
              "unknown_line_cases": len(plain_500),
              "float_noise_examples": sorted({str(l["net"]) for _, b in php if isinstance(b, dict)
                                              for l in b.get("lines", []) if len(str(l["net"])) > 12})[:3]}
    OUT.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=1))
    return result


if __name__ == "__main__":
    main()
