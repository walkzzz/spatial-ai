import json
from collections import Counter
from pathlib import Path

rows = [json.loads(l) for l in Path('/mnt/d/forWorkbuddy/spatial-ai/.csiv/设计过程.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
for tid in ['S24-OURAIRPORTS-SECOND-DATASET', 'S25-OURAIRPORTS-POSTGIS-BACKENDS']:
    print(tid, Counter(r.get('phase') for r in rows if r.get('task_id') == tid))
    for r in rows:
        if r.get('task_id') == tid:
            print(' ', r.get('phase'), r.get('decision', '')[:80])