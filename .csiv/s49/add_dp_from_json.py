#!/usr/bin/env python3
"""Append S48 design-process records from a JSON array file (single ledger owner)."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / ".csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/设计过程.py"
TASK = "S49-MCP-SCHEMA-DEFS-METADATA-SHAPE-VALIDATION"


def main() -> int:
    payloads = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    if isinstance(payloads, dict):
        payloads = [payloads]
    for payload in payloads:
        cmd = [
            sys.executable, str(SKILL), str(ROOT), "--add", "--task-id", TASK,
            "--phase", payload["phase"], "--decision", payload["decision"],
            "--alternatives", payload["alternatives"], "--evidence", payload["evidence"],
            "--revisit-if", payload["revisit_if"],
        ]
        proc = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True, encoding="utf-8")
        print(proc.stdout.strip())
        if proc.stderr.strip():
            print(proc.stderr.strip(), file=sys.stderr)
        if proc.returncode != 0:
            return proc.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
