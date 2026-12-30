#!/usr/bin/env python3
"""Build S55 ci-two-green.json from collected GitHub Actions run JSON files."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EV = ROOT / '.csiv/s55/evidence'


def main():
    if len(sys.argv) < 3:
        raise SystemExit('usage: make_two_green.py <run_id[:head_label]> <run_id[:head_label]> [...]')
    runs = []
    for spec in sys.argv[1:]:
        rid, _, label = spec.partition(':')
        p = EV / f'ci-run-{rid}.json'
        if not p.exists():
            raise SystemExit(f'missing {p}')
        data = json.loads(p.read_text(encoding='utf-8-sig'))
        jobs = data.get('jobs', [])
        ok = sum(1 for j in jobs if j.get('conclusion') == 'success')
        assert data.get('conclusion') == 'success' and data.get('status') == 'completed', (
            rid, data.get('status'), data.get('conclusion'))
        assert len(jobs) == 13 and ok == 13, (rid, len(jobs), ok)
        runs.append({
            'id': str(rid),
            'head': label or data['headSha'][:7],
            'head_full': data['headSha'],
            'status': data['status'],
            'conclusion': data['conclusion'],
            'attempt': data.get('attempt'),
            'jobs_total': len(jobs),
            'jobs_success': ok,
            'url': data['url'],
        })
    out = {
        'status': 'success',
        'two_green': len(runs) >= 2,
        'verified_at': '2026-12-30',
        'runs': runs,
    }
    p = EV / 'ci-two-green.json'
    p.write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('wrote', p)
    print('runs', [(r['id'], r['head'], r['jobs_success'], r['jobs_total'], r['attempt']) for r in runs])


if __name__ == '__main__':
    main()