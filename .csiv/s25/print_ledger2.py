import json
from pathlib import Path

d = json.loads(Path('/mnt/d/forWorkbuddy/spatial-ai/docs/value-ledger.json').read_text(encoding='utf-8'))
for i, seam in enumerate(d['seams']):
    if seam['seam'] == 'ISpatialIndex':
        for k in ['target', 'level_rationale', 'criterion', 'measured', 'gap', 'next_action', 'evidence']:
            v = seam[k]
            print('===', k, '===')
            print(v if isinstance(v, str) else json.dumps(v, ensure_ascii=False, indent=2))