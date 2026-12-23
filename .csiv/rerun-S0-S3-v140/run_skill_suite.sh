#!/usr/bin/env bash
set -euo pipefail
SK=/mnt/c/Users/Administrator/.workbuddy/skills/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering
EV=/mnt/d/forWorkbuddy/spatial-ai/.csiv/rerun-S0-S3-v140/evidence
cd "$SK"

bash scripts/heal.sh verify > "$EV/skill-heal-verify.log" 2>&1
echo "heal_verify_rc=$?"
bash scripts/heal.sh integrity > "$EV/skill-heal-integrity.log" 2>&1
echo "heal_integrity_rc=$?"
bash scripts/doctor.sh /home/dev/spatial-ai > "$EV/skill-doctor.log" 2>&1
echo "doctor_rc=$?"
tail -2 "$EV/skill-doctor.log"

CSIV_SKILL="$SK" python3 scripts/运行全套测试.py > "$EV/skill-suite.log" 2>&1
echo "suite_rc=$?"
tail -3 "$EV/skill-suite.log"
echo "PASS=$(grep -c '^PASS ' "$EV/skill-suite.log") FAIL=$(grep -c '^FAIL ' "$EV/skill-suite.log")"
