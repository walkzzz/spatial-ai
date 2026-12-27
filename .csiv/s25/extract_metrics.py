import json
import pathlib
import re
import sys

ROOT = pathlib.Path('/mnt/d/forWorkbuddy/spatial-ai')
EV = ROOT / '.csiv/s25/evidence'


def parse_line(line):
    out = {}
    for part in line.strip().split():
        if '=' in part:
            k, v = part.split('=', 1)
            out[k] = v
    return out


def parse_log(path):
    text = path.read_text(encoding='utf-8', errors='replace')
    lines = text.splitlines()
    data = {'tokens': [l.strip() for l in lines if '=' not in l or ' ' not in l],
            'raw_lines': len(lines), 'backends': {}, 'refs': {}, 'pool': {}, 'criteria': {}}
    for line in lines:
        s = line.strip()
        if not s or s.startswith('NOTICE:'):
            continue
        for prefix, keys in (
                ('backend=', ('flat', 'rstar', 'rstar_bulk')),
                ('metric_backend=', ('flat', 'rstar', 'rstar_bulk')),
                ('postgis_backend=', ('postgis',)),
                ('postgis_persistent_backend=', ('postgis_persistent',)),
                ('postgis_geography_backend=', ('postgis_geography',)),
                ('postgis_geography_spheroid_backend=', ('postgis_geography_spheroid',)),
                ('postgis_geography_persistent_backend=', ('postgis_geography_persistent',)),
                ('postgis_geography_spheroid_persistent_backend=', ('postgis_geography_spheroid_persistent',)),
        ):
            if s.startswith(prefix):
                parts = parse_line(s)
                key = prefix[:-1]
                data['backends'][parts.get(key, '?')] = parts
                break
        if s.startswith('reference_') and '_backend=' not in s:
            parts = parse_line(s)
            m = re.match(r'reference_(spherical|wgs84)_ms', s)
            if m:
                data['refs'][m.group(1)] = parts
        if s.startswith('postgis_pool_'):
            parts = parse_line(s)
            data['pool'].update(parts)
        if s.startswith('dataset=') or s.startswith('metric_scale='):
            data.update(parse_line(s))
        if s.startswith(('postgis_persistent_', 'postgis_geography', 'postgis_pool_',
                         'overall_criterion=', 'criterion=', 'metric_criterion=', 'parity=',
                         'metric_parity=', 'postgis_', 'rstar_', 'metric_rstar_',
                         'reference_backend=')):
            parts = parse_line(s)
            data['criteria'].update(parts)
    return data


def main():
    post = parse_log(EV / 'ourairports-public.log')
    zero = parse_log(EV / 'zero-ourairports-public.log')
    out = {'postgis': post, 'zero': zero}
    (EV / 'ourairports-metrics.json').write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('metrics written; postgis_line_count=%d zero_line_count=%d' % (
        len((EV / 'ourairports-public.log').read_text(encoding='utf-8').splitlines()),
        len((EV / 'zero-ourairports-public.log').read_text(encoding='utf-8').splitlines())))
    for key in ('flat', 'rstar', 'rstar_bulk', 'postgis', 'postgis_persistent',
                'postgis_geography', 'postgis_geography_spheroid',
                'postgis_geography_persistent', 'postgis_geography_spheroid_persistent'):
        if key in post['backends']:
            b = post['backends'][key]
            print(key, 'available=', b.get('available'), 'build_ms=', b.get('build_ms'),
                  'reopen_ms=', b.get('reopen_ms'), 'p50=', b.get('radius1deg_ms_p50') or b.get('radius100km_ms_p50'),
                  b.get('bbox2deg_ms_p50'), b.get('nearest_ms_p50'))
    print('postgis criteria subset:', {k: post['criteria'].get(k) for k in (
        'postgis_persistent_available', 'postgis_persistent_parity', 'postgis_persistent_criterion',
        'postgis_geography_parity', 'postgis_geography_spheroid_parity',
        'postgis_geography_persistent_parity', 'postgis_geography_spheroid_persistent_parity',
        'postgis_pool_created', 'postgis_pool_reused', 'postgis_pool_criterion', 'overall_criterion')})
    print('zero criteria subset:', {k: zero['criteria'].get(k) for k in (
        'postgis_persistent_available', 'postgis_persistent_expected', 'postgis_persistent_criterion',
        'postgis_geography_available', 'postgis_geography_criterion',
        'postgis_geography_spheroid_available', 'postgis_geography_spheroid_criterion',
        'postgis_geography_persistent_available', 'postgis_geography_persistent_criterion',
        'postgis_geography_spheroid_persistent_available',
        'postgis_geography_spheroid_persistent_criterion',
        'postgis_pool_available', 'postgis_pool_criterion', 'overall_criterion')})


if __name__ == '__main__':
    sys.exit(main())