#!/usr/bin/env bash
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
EV=.csiv/s9/evidence
mkdir -p "$EV"
{
  echo "=== value_dashboard generate ==="
  python3 scripts/value_dashboard.py
  RC1=$?
  echo "gen_rc=$RC1"
  echo "=== value_dashboard check ==="
  python3 scripts/value_dashboard.py --check
  RC2=$?
  echo "check_rc=$RC2"
} > "$EV/value-dashboard.log" 2>&1
cat "$EV/value-dashboard.log"
exit $(( RC1 != 0 || RC2 != 0 ))