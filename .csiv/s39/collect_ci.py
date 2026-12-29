#!/usr/bin/env python3
"""Collect and summarize GitHub Actions evidence for an S39 CI run."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EV = ROOT / '.csiv/s39/evidence'

TOKENS = [
    'S39 DOC AUDIT OK checks=499 jobs=12 runtime_jobs=13',
    'Ran 24 tests',
    'Ran 26 tests',
    'Ran 5 tests',
    'RAG EVAL SUMMARY CHECK OK',
    'RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.6069 ndcg_at_k=0.6842',
    'RAG INDEX CHECK OK index=agent/rag/index.json sources=64 chunks=1318 vocabulary=22771',
    'embedding enabled=false active=false backend=none',
    'BENCHMARK SUMMARY CHECK OK suites=4 sources=4',
]


def main():
    if len(sys.argv) != 2:
        raise SystemExit('usage: collect_ci.py <run_id>')
    run_id = sys.argv[1]
    fields = 'databaseId,attempt,conclusion,headSha,jobs,status,url'
    raw = subprocess.check_output(
        ['gh', 'run', 'view', run_id, '--json', fields],
        cwd=str(ROOT), text=True, encoding='utf-8', errors='replace')
    data = json.loads(raw)
    (EV / f'ci-run-{run_id}.json').write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    jobs = sorted(data['jobs'], key=lambda j: j['databaseId'])
    (EV / f'ci-jobs-summary-run{run_id}.txt').write_text(
        ''.join(f"{j['databaseId']}\t{j['conclusion']}\t{j['name']}\n" for j in jobs),
        encoding='utf-8')
    by_name = {j['name']: j for j in jobs}
    for job_name, suffix in (('Agent delivery package', 'agent-delivery'),
                             ('clang-format', 'format')):
        job = by_name[job_name]
        log = subprocess.check_output(
            ['gh', 'run', 'view', run_id, '--log', f"--job={job['databaseId']}"],
            cwd=str(ROOT), text=True, encoding='utf-8', errors='replace')
        (EV / f'ci-run-{run_id}-{suffix}.log').write_text(log, encoding='utf-8')
    ok = sum(1 for j in jobs if j['conclusion'] == 'success')
    print(data['status'], data['conclusion'], 'attempt', data['attempt'],
          'jobs', len(jobs), 'ok', ok, data['headSha'], data['url'])
    log_text = (EV / f'ci-run-{run_id}-agent-delivery.log').read_text(
        encoding='utf-8', errors='replace')
    for token in TOKENS:
        print(('OK ' if token in log_text else 'MISS ') + token)
    fmt = (EV / f'ci-run-{run_id}-format.log').read_text(
        encoding='utf-8', errors='replace')
    print('FORMAT clang-format:', 'clang-format' in fmt,
          'clang-tidy:', 'clang-tidy' in fmt)


if __name__ == '__main__':
    main()