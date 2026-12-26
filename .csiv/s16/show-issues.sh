#!/usr/bin/env bash
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
python3 - <<'PY'
import json
d = json.load(open('.csiv/issues.json', encoding='utf-8'))
print(type(d), list(d)[:5] if isinstance(d, dict) else len(d))
items = d if isinstance(d, list) else d.get('issues', [])
print('len', len(items))
for i in items:
    if str(i.get('found_at', '')).startswith('2026-12-26'):
        print(i.get('id'), i.get('status'), i.get('severity'), i.get('summary'))
print('last:', [(i.get('id'), i.get('found_at')) for i in items[-3:]])
PY