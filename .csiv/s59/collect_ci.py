#!/usr/bin/env python3
"""Collect and summarize GitHub Actions evidence for an S59 CI run."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EV = ROOT / '.csiv/s59/evidence'

TOKENS = [
    'S59 DOC AUDIT OK checks=1312 jobs=12 runtime_jobs=13',
    'Ran 44 tests',
    'Ran 26 tests',
    'Ran 5 tests',
    'RAG EVAL SUMMARY CHECK OK',
    'RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5903 ndcg_at_k=0.6712',
    'RAG INDEX CHECK OK index=agent/rag/index.json sources=84 chunks=1748 vocabulary=24259',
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

    build_summary_lines = []
    for job_name, suffix in (('ubuntu-latest / clang++', 'build-clangpp'),
                             ('ubuntu-latest / g++', 'build-gpp')):
        if job_name not in by_name:
            print('BUILD', suffix, 'job missing')
            continue
        job = by_name[job_name]
        blog = subprocess.check_output(
            ['gh', 'run', 'view', run_id, '--log', f"--job={job['databaseId']}"],
            cwd=str(ROOT), text=True, encoding='utf-8', errors='replace')
        interesting = [ln for ln in blog.splitlines()
                       if 'test(s)' in ln or 'tests passed' in ln
                       or 'spatialai_unit_tests' in ln or '100% tests passed' in ln]
        (EV / f'ci-run-{run_id}-{suffix}.txt').write_text(
            '\n'.join(interesting[-20:]) + '\n', encoding='utf-8')
        print('BUILD', suffix, 'test-count:', '159 test(s), 0 failure(s)' in blog,
              'ctest-passed:', ('100% tests passed' in blog) or ('1/1 Test #1' in blog and 'Passed' in blog) or ('tests passed, 0 tests failed' in blog))


if __name__ == '__main__':
    main()

