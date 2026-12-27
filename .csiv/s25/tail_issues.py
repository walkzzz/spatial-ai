import json
from pathlib import Path

p = Path('/mnt/d/forWorkbuddy/spatial-ai/.csiv/issues.jsonl')
for line in p.read_text(encoding='utf-8').splitlines()[-3:]:
    o = json.loads(line)
    print(o.get('id'), o.get('severity'), o.get('stage'), o.get('status'), o.get('summary'))
    print('  detail:', (o.get('detail') or '')[:240].replace('\n', ' | '))