import json
from pathlib import Path

p = Path('/mnt/d/forWorkbuddy/spatial-ai/.csiv/设计过程.jsonl')
rows = [json.loads(l) for l in p.read_text(encoding='utf-8').splitlines() if l.strip()]
print('total', len(rows))
for r in rows[-12:]:
    print(r.get('task_id'), r.get('phase'), r.get('decision', '')[:90])