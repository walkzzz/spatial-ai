import json
import sys
from pathlib import Path

ROOT = Path('/mnt/d/forworkbuddy/spatial-ai')
EV = ROOT / '.csiv/s34/evidence'
rid = sys.argv[1]
p = EV / f'ci-run-{rid}.json'
d = json.loads(p.read_text(encoding='utf-8-sig'))
jobs = d.get('jobs', [])
ok = sum(1 for j in jobs if j.get('conclusion') == 'success')
lines = [
    f"run {rid} head={d.get('headSha')} status={d.get('status')} conclusion={d.get('conclusion')} attempt={d.get('attempt')}",
]
for j in jobs:
    lines.append(f"{j.get('name')}: {j.get('status')} {j.get('conclusion')}")
(EV / f'ci-jobs-summary-run{rid}.txt').write_text('\n'.join(lines) + '\n', encoding='utf-8')
print(f"run={rid} jobs={len(jobs)} success={ok} conclusion={d.get('conclusion')} attempt={d.get('attempt')}")
for suffix in ['agent-delivery', 'format']:
    logp = EV / f'ci-run-{rid}-{suffix}.log'
    if logp.exists():
        text = logp.read_text(encoding='utf-8', errors='replace')
        for token in ['S34 DOC AUDIT OK', 'Ran 19 tests', 'Ran 5 tests', 'Ran 23 tests',
                      'RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6208 ndcg_at_k=0.7143',
                      'embedding-info', 'RAG INDEX CHECK OK',
                      'BENCHMARK SUMMARY CHECK OK suites=4 sources=4', 'clang-format']:
            if token in text:
                print(f'  {suffix}: contains {token!r}')