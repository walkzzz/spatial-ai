#!/usr/bin/env bash
set -u
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p "$HOME/tmp" .csiv/s15/evidence
export TMPDIR="$HOME/tmp"
python3 .csiv/s15/update-ledger.py || exit 1
python3 scripts/value_dashboard.py > .csiv/s15/evidence/value-dashboard.log 2>&1
rc1=$?
echo "value_dashboard_write_rc=$rc1"
cat .csiv/s15/evidence/value-dashboard.log
python3 scripts/value_dashboard.py --check > .csiv/s15/evidence/value-dashboard-check.log 2>&1
rc2=$?
echo "value_dashboard_check_rc=$rc2"
cat .csiv/s15/evidence/value-dashboard-check.log
python3 - <<'PY'
import json
led = json.load(open('docs/value-ledger.json', encoding='utf-8'))
for s in led['seams']:
    print(s['seam'], s['level'], s['criterion_met'])
PY
exit $((rc1 || rc2))