#!/usr/bin/env bash
# S8 value dashboard: validate ledger, render dashboard, and prove a missing-evidence negative case fails.
set -u
cd /d/forWorkbuddy/spatial-ai || exit 90
EV=.csiv/s8/evidence
mkdir -p "$EV"

python3 scripts/value_dashboard.py > "$EV/value-dashboard.log" 2>&1
echo "dashboard_rc=$?"
cat "$EV/value-dashboard.log"
python3 scripts/value_dashboard.py --check >> "$EV/value-dashboard.log" 2>&1
echo "check_rc=$?"

python3 - <<'PY'
import json, pathlib
led = json.loads(pathlib.Path('docs/value-ledger.json').read_text(encoding='utf-8'))
led['seams'][0]['evidence'].append('docs/does-not-exist-s8.md')
pathlib.Path('.csiv/s8/evidence/tmp-broken-ledger.json').write_text(json.dumps(led, ensure_ascii=False), encoding='utf-8')
PY
python3 scripts/value_dashboard.py --check --ledger "$EV/tmp-broken-ledger.json" > "$EV/value-negative.log" 2>&1
echo "negative_rc=$?"
tail -4 "$EV/value-negative.log"