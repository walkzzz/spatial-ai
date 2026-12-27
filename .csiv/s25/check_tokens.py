import argparse
import pathlib
import subprocess
import sys

POSTGIS_TOKENS = [
    'airports=86611 accepted=86611 skipped=0',
    'rstar_available=1', 'rstar_bulk_available=1', 'rstar_bulk_expected=1',
    'parity=ok', 'availability_criterion=ok', 'criterion=ok',
    'metric_parity=ok', 'metric_availability_criterion=ok', 'metric_criterion=ok',
    'postgis_dsn=configured', 'postgis_available=1', 'postgis_expected=1',
    'postgis_parity=ok', 'postgis_availability_criterion=ok', 'postgis_criterion=ok',
    'postgis_persistent_available=1', 'postgis_persistent_expected=1',
    'postgis_persistent_built_rows=86611', 'postgis_persistent_reopened_rows=86611',
    'postgis_persistent_dropped=1',
    'postgis_persistent_parity=ok', 'postgis_persistent_availability_criterion=ok',
    'postgis_persistent_reopen_count_ok=ok', 'postgis_persistent_criterion=ok',
    'reference_backend=bruteforce_spherical', 'reference_backend=bruteforce_wgs84_vincenty',
    'postgis_geography_available=1', 'postgis_geography_expected=1',
    'postgis_geography_parity=ok', 'postgis_geography_availability_criterion=ok',
    'postgis_geography_criterion=ok',
    'postgis_geography_spheroid_available=1', 'postgis_geography_spheroid_expected=1',
    'postgis_geography_spheroid_parity=ok',
    'postgis_geography_spheroid_availability_criterion=ok',
    'postgis_geography_spheroid_criterion=ok',
    'postgis_geography_persistent_available=1',
    'postgis_geography_persistent_expected=1',
    'postgis_geography_persistent_built_rows=86611',
    'postgis_geography_persistent_reopened_rows=86611',
    'postgis_geography_persistent_dropped=1',
    'postgis_geography_persistent_parity=ok',
    'postgis_geography_persistent_availability_criterion=ok',
    'postgis_geography_persistent_reopen_count_ok=ok',
    'postgis_geography_persistent_criterion=ok',
    'postgis_geography_spheroid_persistent_available=1',
    'postgis_geography_spheroid_persistent_expected=1',
    'postgis_geography_spheroid_persistent_built_rows=86611',
    'postgis_geography_spheroid_persistent_reopened_rows=86611',
    'postgis_geography_spheroid_persistent_dropped=1',
    'postgis_geography_spheroid_persistent_parity=ok',
    'postgis_geography_spheroid_persistent_availability_criterion=ok',
    'postgis_geography_spheroid_persistent_reopen_count_ok=ok',
    'postgis_geography_spheroid_persistent_criterion=ok',
    'postgis_pool_available=1', 'postgis_pool_expected=1',
    'postgis_pool_temp_isolation_ok=ok', 'postgis_pool_reuse_ok=ok',
    'postgis_pool_in_use=0', 'postgis_pool_criterion=ok',
    'overall_criterion=ok',
]
ZERO_TOKENS = [
    'airports=86611 accepted=86611 skipped=0',
    'rstar_available=0', 'rstar_bulk_available=0', 'rstar_bulk_expected=0',
    'parity=ok', 'availability_criterion=ok', 'criterion=ok',
    'metric_parity=ok', 'metric_availability_criterion=ok', 'metric_criterion=ok',
    'postgis_dsn=none', 'postgis_available=0', 'postgis_expected=0',
    'postgis_parity=ok', 'postgis_availability_criterion=ok', 'postgis_criterion=ok',
    'postgis_persistent_available=0', 'postgis_persistent_expected=0',
    'postgis_persistent_built_rows=0', 'postgis_persistent_reopened_rows=0',
    'postgis_persistent_dropped=0',
    'postgis_persistent_parity=ok', 'postgis_persistent_criterion=ok',
    'postgis_geography_available=0', 'postgis_geography_expected=0',
    'postgis_geography_parity=ok', 'postgis_geography_criterion=ok',
    'postgis_geography_spheroid_available=0', 'postgis_geography_spheroid_expected=0',
    'postgis_geography_spheroid_parity=ok', 'postgis_geography_spheroid_criterion=ok',
    'postgis_geography_persistent_available=0', 'postgis_geography_persistent_expected=0',
    'postgis_geography_persistent_built_rows=0',
    'postgis_geography_persistent_reopened_rows=0',
    'postgis_geography_persistent_dropped=0',
    'postgis_geography_persistent_parity=ok', 'postgis_geography_persistent_criterion=ok',
    'postgis_geography_spheroid_persistent_available=0',
    'postgis_geography_spheroid_persistent_expected=0',
    'postgis_geography_spheroid_persistent_built_rows=0',
    'postgis_geography_spheroid_persistent_reopened_rows=0',
    'postgis_geography_spheroid_persistent_dropped=0',
    'postgis_geography_spheroid_persistent_parity=ok',
    'postgis_geography_spheroid_persistent_criterion=ok',
    'postgis_pool_available=0', 'postgis_pool_expected=0', 'postgis_pool_in_use=0',
    'postgis_pool_criterion=ok',
    'overall_criterion=ok',
]
# Some lines carry fields after the exact token (e.g. reference_backend=... available=1)
# and the dataset line contains the airport-count token as a substring.
SUBSTRING_TOKENS = {
    'airports=86611 accepted=86611 skipped=0',
}


def check(log_text, tokens):
    lines = [line.strip() for line in log_text.splitlines()]
    missing = []
    for token in tokens:
        if token in SUBSTRING_TOKENS:
            if token not in log_text:
                missing.append(token)
        else:
            if token not in lines:
                missing.append(token)
    return missing


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--log')
    ap.add_argument('--mode', choices=['postgis', 'zero'])
    ap.add_argument('--binary')
    ap.add_argument('--data', default='benchmarks/data/airports.csv')
    ap.add_argument('--out')
    args = ap.parse_args()
    if args.log:
        text = pathlib.Path(args.log).read_text(encoding='utf-8', errors='replace')
    elif args.binary:
        cmd = [args.binary, args.data, '100']
        r = subprocess.run(cmd, text=True, capture_output=True)
        text = r.stdout + r.stderr
        if args.out:
            pathlib.Path(args.out).write_text(text, encoding='utf-8')
        if r.returncode != 0:
            print('benchmark_rc=%d' % r.returncode)
    else:
        raise SystemExit('need --log or --binary')
    tokens = POSTGIS_TOKENS if args.mode == 'postgis' else ZERO_TOKENS
    missing = check(text, tokens)
    numeric_issues = []
    if args.mode == 'postgis':
        lines = [line.strip() for line in text.splitlines()]
        for field, minimum in (('postgis_pool_created', 1), ('postgis_pool_reused', 3)):
            values = [line.split('=', 1)[1] for line in lines if line.startswith(field + '=')]
            if not values or int(values[-1]) < minimum:
                numeric_issues.append('%s<%d (values=%s)' % (field, minimum, values))
    print('mode=%s tokens=%d missing=%d numeric_issues=%d' %
          (args.mode, len(tokens), len(missing), len(numeric_issues)))
    for token in missing:
        print('MISSING ' + token)
    for issue in numeric_issues:
        print('NUMERIC ' + issue)
    return 1 if (missing or numeric_issues) else 0


if __name__ == '__main__':
    sys.exit(main())