#!/usr/bin/env bash
set -u
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
SKILL=.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering
EV=.csiv/s23/evidence
python3 "$SKILL/scripts/设计过程.py" . --check > "$EV/design-process-check.log" 2>&1
echo "dp=$?"
python3 "$SKILL/scripts/设计过程.py" . --render --out .csiv/设计过程.md > "$EV/design-process-render.log" 2>&1
echo "dpr=$?"
python3 "$SKILL/scripts/成熟度.py" . > "$EV/maturity.txt" 2>&1
echo "mat=$?"
cat "$EV/maturity.txt"
(cd "$SKILL" && bash scripts/doctor.sh /mnt/d/forWorkbuddy/spatial-ai > "/mnt/d/forWorkbuddy/spatial-ai/$EV/doctor.log" 2>&1)
echo "doctor=$?"
tail -3 "$EV/doctor.log"
echo "===sync"
cat "$EV/sync.log"