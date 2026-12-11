#!/usr/bin/env python3
"""
Bridges Keto's real audit log to the CSV format detector.py's
parse_keto_log_line() expects ("timestamp,subject,object,relation,result").

detector.py's own comment calls that CSV format a guess ("Expected format
(JSON-ish)") — it was never checked against Keto v0.11.1's actual audit-log
schema, because no Keto instance has been deployed yet to check it against.
This shim assumes Keto emits structlog-style JSON lines with
`subject`/`object`/`relation`/`allowed` keys — the common default for a Go
service using structured logging — but **verify this against the real
output** once Keto is actually running (`kubectl logs deploy/keto | head`)
and fix FIELD_MAP below if the real keys differ, before trusting any SAAD
result that depends on it.
"""

import argparse
import json
import sys
import time
from pathlib import Path

FIELD_MAP = {"subject": "subject", "object": "object", "relation": "relation", "result": "allowed"}
OUT_PATH = Path("/var/log/keto/access.log")  # detector.py's LOG_PATH


def convert_line(raw: str) -> str | None:
    try:
        rec = json.loads(raw)
        subject = rec[FIELD_MAP["subject"]]
        obj = rec[FIELD_MAP["object"]]
        relation = rec[FIELD_MAP["relation"]]
        result = rec.get(FIELD_MAP["result"], "")
        ts = rec.get("time", time.time())
        return f"{ts},{subject},{obj},{relation},{result}\n"
    except (json.JSONDecodeError, KeyError):
        return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("keto_log_source", help="e.g. a FIFO fed by `kubectl logs -f deploy/keto`, or a mounted log file")
    parser.add_argument("--out", type=Path, default=OUT_PATH)
    args = parser.parse_args()

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with open(args.keto_log_source) as src, open(args.out, "a") as dst:
        for line in src:
            converted = convert_line(line)
            if converted:
                dst.write(converted)
                dst.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
