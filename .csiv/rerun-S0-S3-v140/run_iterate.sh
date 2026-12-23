#!/usr/bin/env bash
set -euo pipefail
SK=/mnt/c/Users/Administrator/.workbuddy/skills/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering
cd /mnt/d/forWorkbuddy/spatial-ai
python3 "$SK/scripts/自我迭代.py" /mnt/d/forWorkbuddy/spatial-ai --skill "$SK" --apply
echo "iter_rc=$?"
