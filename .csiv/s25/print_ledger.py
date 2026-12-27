import json
from pathlib import Path

p = Path('/mnt/d/forWorkbuddy/spatial-ai/docs/value-ledger.json')
d = json.loads(p.read_text(encoding='utf-8'))
print(json.dumps(d, ensure_ascii=False, indent=2)[:6000])