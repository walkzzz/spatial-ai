import json
import sys
from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')
ev = ROOT / '.csiv/s25/evidence'
run_id = sys.argv[1]
suffix = sys.argv[2] if len(sys.argv) > 2 else ''
art_dir = Path(sys.argv[3]) if len(sys.argv) > 3 else ev / 'ci-artifacts-run1'

run_json = ev / f'ci-run-{run_id}.json'
raw = run_json.read_text(encoding='utf-8-sig')
d = json.loads(raw)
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

sources = [
    ('postgis-backend', 'ci-ourairports-postgis-benchmark-extract.txt',
     ('airports=86611 accepted=86611 skipped=0', 'postgis_dsn=configured',
      'postgis_available=1', 'postgis_expected=1', 'postgis_parity=ok',
      'postgis_availability_criterion=ok', 'postgis_criterion=ok',
      'postgis_persistent_available=1', 'postgis_persistent_expected=1',
      'postgis_persistent_built_rows=86611', 'postgis_persistent_reopened_rows=86611',
      'postgis_persistent_dropped=1', 'postgis_persistent_parity=ok',
      'postgis_persistent_reopen_count_ok=ok', 'postgis_persistent_criterion=ok',
      'reference_backend=bruteforce_spherical', 'reference_backend=bruteforce_wgs84_vincenty',
      'postgis_geography_available=1', 'postgis_geography_expected=1',
      'postgis_geography_parity=ok', 'postgis_geography_criterion=ok',
      'postgis_geography_spheroid_available=1', 'postgis_geography_spheroid_expected=1',
      'postgis_geography_spheroid_parity=ok', 'postgis_geography_spheroid_criterion=ok',
      'postgis_geography_persistent_available=1', 'postgis_geography_persistent_expected=1',
      'postgis_geography_persistent_built_rows=86611', 'postgis_geography_persistent_reopened_rows=86611',
      'postgis_geography_persistent_dropped=1', 'postgis_geography_persistent_parity=ok',
      'postgis_geography_persistent_reopen_count_ok=ok', 'postgis_geography_persistent_criterion=ok',
      'postgis_geography_spheroid_persistent_available=1',
      'postgis_geography_spheroid_persistent_expected=1',
      'postgis_geography_spheroid_persistent_built_rows=86611',
      'postgis_geography_spheroid_persistent_reopened_rows=86611',
      'postgis_geography_spheroid_persistent_dropped=1',
      'postgis_geography_spheroid_persistent_parity=ok',
      'postgis_geography_spheroid_persistent_reopen_count_ok=ok',
      'postgis_geography_spheroid_persistent_criterion=ok',
      'postgis_pool_available=1', 'postgis_pool_expected=1', 'postgis_pool_created=1',
      'postgis_pool_reused=10', 'postgis_pool_in_use=0',
      'postgis_pool_temp_isolation_ok=ok', 'postgis_pool_reuse_ok=ok',
      'postgis_pool_criterion=ok', 'overall_criterion=ok')),
    ('spatialindex-backend', 'ci-ourairports-rstar-benchmark-extract.txt',
     ('airports=86611 accepted=86611 skipped=0', 'rstar_available=1',
      'rstar_bulk_available=1', 'rstar_bulk_expected=1', 'postgis_dsn=none',
      'postgis_available=0', 'postgis_expected=0', 'postgis_criterion=ok',
      'postgis_persistent_available=0', 'postgis_persistent_expected=0',
      'postgis_persistent_parity=ok', 'postgis_persistent_criterion=ok',
      'postgis_geography_available=0', 'postgis_geography_expected=0',
      'postgis_geography_parity=ok', 'postgis_geography_criterion=ok',
      'postgis_geography_spheroid_available=0', 'postgis_geography_spheroid_expected=0',
      'postgis_geography_spheroid_parity=ok', 'postgis_geography_spheroid_criterion=ok',
      'postgis_geography_persistent_available=0', 'postgis_geography_persistent_expected=0',
      'postgis_geography_persistent_parity=ok', 'postgis_geography_persistent_criterion=ok',
      'postgis_geography_spheroid_persistent_available=0',
      'postgis_geography_spheroid_persistent_expected=0',
      'postgis_geography_spheroid_persistent_parity=ok',
      'postgis_geography_spheroid_persistent_criterion=ok',
      'postgis_pool_available=0', 'postgis_pool_expected=0',
      'postgis_pool_criterion=ok', 'overall_criterion=ok')),
]
for job, extract_name, required in sources:
    artifact = art_dir / job / 'ourairports-benchmark.txt'
    extract = ev / extract_name
    if suffix:
        extract = ev / (extract_name[:-4] + suffix + '.txt')
    if not artifact.exists():
        print('artifact missing:', artifact)
        continue
    body = artifact.read_text(encoding='utf-8-sig', errors='replace')
    extract.write_text(body.rstrip() + '\n', encoding='utf-8')
    print(extract)
    for token in required:
        if token not in body:
            print('MISSING_ARTIFACT_TOKEN', job, token)
    for line in body.splitlines():
        if line.startswith(('dataset=', 'reference_backend=', 'rstar_', 'build_speedup=',
                            'criterion=', 'metric_', 'postgis_', 'overall_criterion=')):
            print(line)