#!/usr/bin/env bash
set -u
ROOT=/mnt/d/forWorkbuddy/spatial-ai
SKILL_REL=.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering
EV="$ROOT/.csiv/s19/evidence"
mkdir -p "$EV"
cd "$ROOT/$SKILL_REL" || exit 1
python3 scripts/sync_publish.py --mode auto --project-root "$ROOT" > "$EV/sync.log" 2>&1
SYNC=$?
echo "sync_rc=$SYNC"
cat "$EV/sync.log"
cd "$ROOT" || exit 1
bash "$ROOT/$SKILL_REL/scripts/doctor.sh" "$ROOT" > "$EV/doctor.log" 2>&1
DOC=$?
echo "doctor_rc=$DOC"
tail -20 "$EV/doctor.log"
python3 "$ROOT/$SKILL_REL/scripts/成熟度.py" "$ROOT" > "$EV/maturity.txt" 2>&1
MAT=$?
echo "maturity_rc=$MAT"
cat "$EV/maturity.txt"
{
  echo "=== preflight $(date -u +%Y-%m-%dT%H:%M:%SZ) ==="
  echo "sync_rc=$SYNC"
  cat "$EV/sync.log"
  echo "doctor_rc=$DOC"
  cat "$EV/doctor.log"
  echo "maturity_rc=$MAT"
  cat "$EV/maturity.txt"
} > "$EV/preflight.log"
exit 0