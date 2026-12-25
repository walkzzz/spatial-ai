#!/usr/bin/env bash
cd /mnt/d/forWorkbuddy/spatial-ai || exit 90
EV=.csiv/s10/evidence
python3 scripts/value_dashboard.py > "$EV/value-dashboard.log" 2>&1
echo "gen_rc=$?"
python3 scripts/value_dashboard.py --check >> "$EV/value-dashboard.log" 2>&1
echo "check_rc=$?"
cat "$EV/value-dashboard.log"