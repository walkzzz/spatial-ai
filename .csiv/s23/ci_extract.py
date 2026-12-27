import json
import sys
from pathlib import Path

ev = Path('/mnt/d/forWorkbuddy/spatial-ai/.csiv/s23/evidence')
run_id = sys.argv[1]
suffix = sys.argv[2] if len(sys.argv) > 2 else ''

run_json = ev / f'ci-run-{run_id}.json'
d = json.loads(run_json.read_text(encoding='utf-8-sig'))
jobs = d['jobs']
ok = sum(1 for j in jobs if j['conclusion'] == 'success')
lines = [
    f"run={d['databaseId']} head={d['headSha']} status={d['status']} "
    f"conclusion={d['conclusion']} jobs_total={len(jobs)} jobs_success={ok}"
]
for j in jobs:
    lines.append(f"{j['name']} | id={j['databaseId']} | status={j['status']} | conclusion={j['conclusion']}")
summary = ev / f'ci-jobs-summary{suffix}.txt'
summary.write_text('\n'.join(lines) + '\n', encoding='utf-8')
print(summary)
print('\n'.join(lines[:2]))

artifact = ev / f'ci-artifacts{suffix}' / 'spatialindex-backend' / 'rstar-bulk-benchmark.txt'
extract = ev / f'ci-rstar-bulk-benchmark-extract{suffix}.txt'
if artifact.exists():
    body = artifact.read_text(encoding='utf-8-sig', errors='replace')
    extract.write_text(body.rstrip() + '\n', encoding='utf-8')
    print(extract)
    for token in ('rstar_bulk_available=1', 'rstar_bulk_expected=1', 'parity=ok',
                  'availability_criterion=ok', 'criterion=ok', 'overall_criterion=ok'):
        if token not in body.splitlines():
            print('MISSING_ARTIFACT_TOKEN', token)
    for line in body.splitlines():
        if line.startswith(('dataset=', 'backend=', 'rstar_', 'build_speedup=', 'criterion=',
                            'metric_scale=', 'metric_backend=', 'metric_rstar_', 'metric_build_',
                            'metric_parity=', 'metric_availability_criterion=', 'metric_criterion=',
                            'overall_criterion=')):
            print(line)
else:
    print('artifact missing:', artifact)