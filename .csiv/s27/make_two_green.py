import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EV = ROOT / '.csiv/s27/evidence'
runs = []
for rid, label in [(52092962400, '987990a'), (52095044198, '2a5b2bb')]:
    p = EV / f'ci-run-{rid}.json'
    data = json.loads(p.read_text(encoding='utf-8-sig'))
    jobs = data.get('jobs', [])
    ok = sum(1 for j in jobs if j.get('conclusion') == 'success')
    assert data.get('conclusion') == 'success' and data.get('status') == 'completed', (rid, data.get('status'), data.get('conclusion'))
    assert len(jobs) == 12 and ok == 12, (rid, len(jobs), ok)
    runs.append({
        'id': str(rid),
        'head': label,
        'head_full': data['headSha'],
        'status': data['status'],
        'conclusion': data['conclusion'],
        'jobs_total': len(jobs),
        'jobs_success': ok,
        'url': data['url'],
    })
out = {
    'status': 'success',
    'two_green': True,
    'verified_at': '2026-12-27',
    'runs': runs,
}
p = EV / 'ci-two-green.json'
p.write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('wrote', p)
print('runs', [(r['id'], r['head'], r['jobs_success'], r['jobs_total']) for r in runs])