import json
from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')
p = ROOT / '.csiv/issues.jsonl'
lines = p.read_text(encoding='utf-8').splitlines()
keep = []
removed = 0
for line in lines:
    if not line.strip():
        continue
    o = json.loads(line)
    if o.get('summary') == 'S24' and o.get('detail', '') == '' and o.get('target') == 'skill':
        removed += 1
        continue
    keep.append(line)
p.write_text('\n'.join(keep) + '\n', encoding='utf-8')
print('removed jsonl', removed)
jp = ROOT / '.csiv/issues.json'
if jp.exists():
    d = json.loads(jp.read_text(encoding='utf-8'))
    if isinstance(d, dict) and 'issues' in d and isinstance(d['issues'], list):
        before = len(d['issues'])
        d['issues'] = [x for x in d['issues'] if not (x.get('summary') == 'S24' and x.get('detail', '') == '' and x.get('target') == 'skill')]
        jp.write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print('removed json', before - len(d['issues']), 'remaining', len(d['issues']))
    else:
        print('issues.json shape:', type(d), list(d)[:5] if isinstance(d, dict) else '')