#!/usr/bin/env bash
set -u
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p "$HOME/tmp" .csiv/s18/evidence
export TMPDIR="$HOME/tmp"
SKV=".csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering"
EV=.csiv/s18/evidence
{
  echo "=== sync_publish --mode auto ==="
  (cd "$SKV" && python3 scripts/sync_publish.py --mode auto --project-root /mnt/d/forWorkbuddy/spatial-ai)
  echo "sync_rc=$?"
  echo "=== doctor ==="
  (cd "$SKV" && bash scripts/doctor.sh /mnt/d/forWorkbuddy/spatial-ai)
  echo "doctor_rc=$?"
  echo "=== maturity ==="
  python3 "$SKV/scripts/成熟度.py" . | tee "$EV/maturity.txt"
  echo "maturity_rc=$?"
  echo "=== skill version ==="
  grep -m1 '^version:' "$SKV/SKILL.md" 2>/dev/null || true
  echo "=== git base ==="
  git -C /mnt/d/forWorkbuddy/spatial-ai status --short
  git -C /mnt/d/forWorkbuddy/spatial-ai log --oneline -3
  echo "=== postgres status ==="
  pg_isready -h 127.0.0.1 -p 5432 || true
} > "$EV/preflight.log" 2>&1
cat "$EV/preflight.log"