#!/usr/bin/env bash
# S8 gate policy checks: self-test + positive/negative/exemption/expired/legacy cases.
set -u
cd /d/forWorkbuddy/spatial-ai || exit 90
EV=.csiv/s8/evidence
mkdir -p "$EV"

python3 scripts/quality_metrics.py --self-test > "$EV/self-test.log" 2>&1
echo "self_test_rc=$?"
tail -3 "$EV/self-test.log"

echo "--- negative: enforced gate fails (pass-rate 0.9) ---"
python3 scripts/quality_metrics.py --pass-rate 0.9 --gates scripts/quality_gates.json \
  --output "$EV/gate-negative-report.json" > "$EV/gate-negative.log" 2>&1
echo "neg_rc=$?"

echo "--- warn: non-enforced gate fails (diff-coverage 0.5) ---"
python3 scripts/quality_metrics.py --pass-rate 1.0 --diff-coverage 0.5 \
  --gates scripts/quality_gates.json --output "$EV/gate-warn-report.json" > "$EV/gate-warn.log" 2>&1
echo "warn_rc=$?"

echo "--- exempted / expired: health gate fails, exemption active vs expired ---"
python3 - <<'PY'
import json, pathlib
ev = pathlib.Path('.csiv/s8/evidence')
g = json.loads(pathlib.Path('scripts/quality_gates.json').read_text(encoding='utf-8'))
g['min_health'] = 0.99
(ev / 'tmp-expired-gates.json').write_text(json.dumps(g), encoding='utf-8')
ex = json.loads(pathlib.Path('scripts/gate_exemptions.json').read_text(encoding='utf-8'))
ex['exemptions'].append({'gate': 'min_health', 'owner': 'repo-maintainer',
                         'expires': '2026-12-31', 'reason': 'tmp negative test'})
(ev / 'tmp-expired-exemptions.json').write_text(json.dumps(ex), encoding='utf-8')
PY
python3 scripts/quality_metrics.py --pass-rate 1.0 --diff-coverage 0.5 \
  --gates "$EV/tmp-expired-gates.json" --exemptions "$EV/tmp-expired-exemptions.json" \
  --today 2026-12-25 --output "$EV/gate-exempted-report.json" > "$EV/gate-exempted.log" 2>&1
echo "active_exemption_rc=$?"
python3 scripts/quality_metrics.py --pass-rate 1.0 --diff-coverage 0.5 \
  --gates "$EV/tmp-expired-gates.json" --exemptions "$EV/tmp-expired-exemptions.json" \
  --today 2027-02-01 --output "$EV/gate-expired-report.json" > "$EV/gate-expired.log" 2>&1
echo "expired_rc=$?"

echo "--- legacy: enforce=true without enforce_gates ---"
python3 - <<'PY'
import json, pathlib
g = json.loads(pathlib.Path('scripts/quality_gates.json').read_text(encoding='utf-8'))
g.pop('enforce_gates', None)
pathlib.Path('.csiv/s8/evidence/tmp-legacy-gates.json').write_text(json.dumps(g), encoding='utf-8')
PY
python3 scripts/quality_metrics.py --pass-rate 1.0 --diff-coverage 0.5 \
  --gates "$EV/tmp-legacy-gates.json" --output "$EV/gate-legacy-report.json" > "$EV/gate-legacy.log" 2>&1
echo "legacy_rc=$?"

python3 - <<'PY'
import json, pathlib
ev = pathlib.Path('.csiv/s8/evidence')
for n in ['gate-negative', 'gate-warn', 'gate-exempted', 'gate-expired', 'gate-legacy']:
    r = json.loads((ev / f'{n}-report.json').read_text(encoding='utf-8'))['gates']
    print(n, r['mode'], r['policy'], r['verdict'],
          'blocking=', r['blocking'], 'failed=', r['failed'],
          'exempted=', r['exempted'], 'expired=', r['expired_exemptions'])
PY