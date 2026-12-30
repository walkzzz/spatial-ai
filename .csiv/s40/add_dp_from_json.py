#!/usr/bin/env python3
"""Append one S40 design-process record from a JSON file (single ledger owner)."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / ".csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/设计过程.py"
TASK = "S40-MCP-SCHEMA-DEPENDENT-REQUIRED-PROPERTY-NAMES-CONTAINS-VALIDATION"


def main() -> int:
    payload = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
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
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())