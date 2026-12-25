#!/usr/bin/env bash
set -uo pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 90
EV=.csiv/s11/evidence
mkdir -p "$EV"
python3 scripts/value_dashboard.py > "$EV/value-dashboard-gen.log" 2>&1
echo "value_dashboard_gen_rc=$?"
python3 scripts/value_dashboard.py --check > "$EV/value-dashboard.log" 2>&1
echo "value_dashboard_check_rc=$?"
cat "$EV/value-dashboard.log"
grep -E '接缝覆盖率|价值兑现率|达 L2' docs/value-dashboard.md | head -5