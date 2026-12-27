import json
import sys
from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')
p = ROOT / '.csiv/state.json'
old = json.loads(p.read_text(encoding='utf-8'))
head = 'pending'
ci_file = None
args = sys.argv[1:]
i = 0
while i < len(args):
    if args[i] == '--head':
        head = args[i + 1]; i += 2
    elif args[i] == '--ci-file':
        ci_file = Path(args[i + 1]); i += 2
    else:
        raise SystemExit('unknown arg ' + args[i])

TASK = 'S25-OURAIRPORTS-POSTGIS-BACKENDS'
history = old.get('history', [])
if not any(h.get('task_id') == TASK for h in history):
    history.insert(0, {
        'task_id': TASK,
        'commit': head,
        'report': '.csiv/s25/执行报告.md',
        'counts': {'blocker': 0, 'major': 1, 'minor': 2, 'nit': 0},
    })
else:
    for h in history:
        if h.get('task_id') == TASK:
            h['commit'] = head

remote_ci = {
    'status': 'pending',
    'two_green': False,
    'runs': [],
    'note': 'S25 commit/push and CI runs pending; will be backfilled after two consecutive green runs.',
}
if ci_file:
    remote_ci = json.loads(ci_file.read_text(encoding='utf-8'))

state = {
    'task_id': TASK,
    'tier': 'M',
    'stage': 'DONE',
    'goal': ('在 S24 OurAirports 86,611 机场第二公开数据集基准上扩展 PostGIS 后端对照：平面 PostGISPersistent、'
             'PostGISGeography/PostGISGeographySpheroid 临时表、PostGISGeographyPersistent/PostGISGeographySpheroidPersistent 持久化表、'
             '独立球面 Haversine 与 WGS84 Vincenty 暴力参考、以及进程级连接池临时表隔离/复用探针；只改 benchmarks/bench_spatial_index_airports.cpp、'
             'CI 与文档/CSIV，不改库生产代码/解析器/后端实现/Auto，不 vendor 数据，不做版本 bump；测试计数维持 159/170；ISpatialIndex 维持 L2。'),
    'spec': '.csiv/s25/规格卡.md',
    'task_card': '.csiv/s25/任务卡.md',
    'verification_matrix': '.csiv/s25/验证矩阵.md',
    'base_commit': '726fac0',
    'head': head,
    'status': 'done',
    'skill_version': ('1.48.0 (canonical user skill verified up-to-date in Windows; WSL sync_publish auto verify-failed on shared path was environment/path quirk; '
                      'doctor PASS; maturity M1 gate_fit effective; metrics insufficient-data; design-process ledger 22 records total / 5 S25 + RELEASE pending)'),
    'started_at': '2026-12-27',
    'finished_at': '2026-12-27',
    'verify': {
        'tests': ('159/159 zero-dependency ci (PostGIS=OFF, SpatialIndex=OFF); 170/170 PostGIS+Ceres+GTSAM+libspatialindex /WX (DSN set); '
                  '159/159 zero-dependency+bench; 159/159 Clang 18+PostGIS (SpatialIndex=OFF); 159/159 Debug ASan/UBSan+libspatialindex'),
        'asan': '159/159 clean with ASAN_OPTIONS=detect_leaks=1 and libspatialindex enabled',
        'quality_verdict': 'pass',
        'gate_mode': 'enforce',
        'enforce_gates': ['min_health', 'min_pass_rate'],
        'health': 1.0,
        'completeness': 0.15,
        'format_violations': 0,
        'self_test': 'ok',
        'environment': {
            'os': 'Ubuntu 24.04.1 LTS (WSL)',
            'libspatialindex': '1.9.3-3build1',
            'postgresql': '16.16-0ubuntu0.24.04.1',
            'postgis': '3.4.2+dfsg-1ubuntu3.1',
            'libpq_dev': '16.16-0ubuntu0.24.04.2',
            'dsn_env': 'SPATIALAI_POSTGIS_DSN',
            'setup_script': '.csiv/s18/setup-db.sh',
            'dataset_geonames': 'benchmarks/data/cities1000.txt SHA-256 2da58594ccb70088a3ecefa18acf50ee129b5e05c3db207e668bfffb27bdf6ae cities=135233',
            'dataset_ourairports': ('benchmarks/data/airports.csv SHA-256 ee6189b7f993f706271d5b12b9b8fd867c5676bb1d9d33b992a04985a71e909a '
                                    'commit 6dfdbfb11daf271248891a6f43faa57bbe4d512d blob 91e2e52af01ed13da78b56d0bc13031e5ce194e6 '
                                    'bytes=12794777 lines=86612 airports=86611'),
        },
        'benchmark': {
            'binary': 'bench_spatial_index_airports',
            'dataset': 'benchmarks/data/airports.csv',
            'sha256': 'ee6189b7f993f706271d5b12b9b8fd867c5676bb1d9d33b992a04985a71e909a',
            'airports': 86611,
            'accepted': 86611,
            'skipped': 0,
            'queries': 100,
            'airport_queries': 80,
            'uniform_queries': 20,
            'degree': {
                'flat_build_ms': 1.018554, 'rstar_build_ms': 8.779911, 'rstar_bulk_build_ms': 3.876872,
                'build_speedup': 2.26468942, 'radius_speedup': 13.03310014, 'bbox_speedup': 19.85830922,
                'p50_ms': {'radius1deg': {'flat': 0.062409, 'rstar': 0.0047885, 'rstar_bulk': 0.007517},
                           'bbox2deg': {'flat': 0.0960745, 'rstar': 0.004838, 'rstar_bulk': 0.0072195},
                           'nearest': {'flat': 0.063717, 'rstar': 0.0070855, 'rstar_bulk': 0.009478}},
            },
            'metric': {
                'flat_build_ms': 1.027215, 'rstar_build_ms': 9.991797, 'rstar_bulk_build_ms': 3.815775,
                'build_speedup': 2.618549836, 'radius_speedup': 13.47129111, 'bbox_speedup': 21.46475545,
                'p50_ms': {'radius1deg': {'flat': 0.063699, 'rstar': 0.0047285, 'rstar_bulk': 0.0053185},
                           'bbox2deg': {'flat': 0.1044475, 'rstar': 0.004866, 'rstar_bulk': 0.006195},
                           'nearest': {'flat': 0.0662985, 'rstar': 0.007934, 'rstar_bulk': 0.0087595}},
            },
            'postgis': {
                'dsn': 'configured', 'available': 1, 'expected': 1,
                'build_ms': 650.548283, 'insert_ms': 0.530288, 'finalize_ms': 650.017995,
                'p50_ms': {'radius1deg': 0.392327, 'bbox2deg': 0.337156, 'nearest': 0.23946},
                'parity': 'ok', 'availability_criterion': 'ok', 'criterion': 'ok',
            },
            'postgis_persistent': {
                'table_pattern': 'spatialai_bench_airport_p_<ticks>',
                'available': 1, 'expected': 1, 'built_rows': 86611, 'reopened_rows': 86611,
                'dropped': 1, 'reopen_ms': 6.422217, 'build_ms': 1701.920007,
                'insert_ms': 0.499776, 'finalize_ms': 1701.420231,
                'p50_ms': {'radius1deg': 0.307949, 'bbox2deg': 0.2891295, 'nearest': 0.2348695},
                'parity': 'ok', 'reopen_count_ok': 'ok', 'availability_criterion': 'ok', 'criterion': 'ok',
            },
            'reference': {
                'spherical': {'backend': 'bruteforce_spherical', 'total_ms': 434.166473,
                              'hits_avg': {'radius100km': 120.85, 'radius500km': 1453.87, 'bbox2deg': 138.69}},
                'wgs84_vincenty': {'backend': 'bruteforce_wgs84_vincenty', 'total_ms': 2843.730786,
                                   'hits_avg': {'radius100km': 120.79, 'radius500km': 1453.08, 'bbox2deg': 138.69}},
            },
            'postgis_geography': {
                'available': 1, 'expected': 1, 'build_ms': 1145.18484, 'insert_ms': 0.642925,
                'finalize_ms': 1144.541915,
                'p50_ms': {'radius100km': 0.4646895, 'radius500km': 2.069527, 'bbox2deg': 0.332322, 'nearest': 0.329243},
                'hits_avg': {'radius100km': 120.85, 'radius500km': 1453.87, 'bbox2deg': 138.69},
                'parity': 'ok', 'availability_criterion': 'ok', 'criterion': 'ok',
            },
            'postgis_geography_spheroid': {
                'available': 1, 'expected': 1, 'build_ms': 1251.629024, 'insert_ms': 0.591373,
                'finalize_ms': 1251.037651,
                'p50_ms': {'radius100km': 0.6945485, 'radius500km': 4.743215, 'bbox2deg': 0.349743, 'nearest': 0.6559165},
                'hits_avg': {'radius100km': 120.79, 'radius500km': 1453.08, 'bbox2deg': 138.69},
                'parity': 'ok', 'availability_criterion': 'ok', 'criterion': 'ok',
            },
            'postgis_geography_persistent': {
                'table_pattern': 'spatialai_bench_airport_gp_<ticks>',
                'available': 1, 'expected': 1, 'built_rows': 86611, 'reopened_rows': 86611,
                'dropped': 1, 'reopen_ms': 6.686036, 'build_ms': 3673.333019,
                'insert_ms': 0.964786, 'finalize_ms': 3672.368233,
                'p50_ms': {'radius100km': 0.4959105, 'radius500km': 1.931087, 'bbox2deg': 0.319538, 'nearest': 0.327533},
                'hits_avg': {'radius100km': 120.85, 'radius500km': 1453.87, 'bbox2deg': 138.69},
                'parity': 'ok', 'reopen_count_ok': 'ok', 'availability_criterion': 'ok', 'criterion': 'ok',
            },
            'postgis_geography_spheroid_persistent': {
                'table_pattern': 'spatialai_bench_airport_gpe_<ticks>',
                'available': 1, 'expected': 1, 'built_rows': 86611, 'reopened_rows': 86611,
                'dropped': 1, 'reopen_ms': 6.159361, 'build_ms': 3669.87358,
                'insert_ms': 0.790457, 'finalize_ms': 3669.083123,
                'p50_ms': {'radius100km': 0.5731805, 'radius500km': 3.6421685, 'bbox2deg': 0.2573805, 'nearest': 0.576937},
                'hits_avg': {'radius100km': 120.79, 'radius500km': 1453.08, 'bbox2deg': 138.69},
                'parity': 'ok', 'reopen_count_ok': 'ok', 'availability_criterion': 'ok', 'criterion': 'ok',
            },
            'pool': {
                'config': {'max_connections': 4, 'checkout_timeout_ms': 3000, 'idle_timeout_ms': 60000, 'max_lifetime_ms': 300000},
                'created': 1, 'reused': 10, 'closed': 0, 'discarded': 0, 'timed_out': 0,
                'in_use': 0, 'idle': 1, 'available': 1, 'expected': 1,
                'temp_isolation_ok': 'ok', 'reuse_ok': 'ok', 'criterion': 'ok',
            },
            'tokens': {
                'postgis': 62, 'zero': 50,
                'note': 'check_tokens.py --mode postgis tokens=62 missing=0 numeric_issues=0; --mode zero tokens=50 missing=0 numeric_issues=0',
            },
            'log': '.csiv/s25/evidence/ourairports-public.log',
            'zero_log': '.csiv/s25/evidence/zero-ourairports-public.log',
            'honest_note': ('OurAirports 86,611 real airports: memory backends meet pre-registered parity/query/build criteria; '
                            'PostGIS planar temporary/persistent and geography temporary/persistent parity/lifecycle are verified but slower than '
                            'in-process Flat/RStarTree on local TCP (planar persistent build 1701.92 ms, geography persistent build 3673.33/3669.87 ms); '
                            'no PostGIS speed threshold is claimed.'),
            'regressions': {
                's23_rstar_bulk': {'postgis': 'parity=ok criterion=ok metric_parity=ok metric_criterion=ok',
                                   'zero_dependency': 'rstar_available=0 parity=ok criterion=ok metric_parity=ok metric_criterion=ok'},
                's16_rstar_dataset': {'postgis': 'rstar_available=1 parity=ok criterion=ok metric_parity=ok metric_criterion=ok',
                                      'zero_dependency': 'rstar_available=0 parity=ok criterion=ok metric_parity=ok metric_criterion=ok'},
                's22_geo_persist': {'sphere_parity': 'ok', 'spheroid_parity': 'ok', 'reopen_count_ok': 'ok',
                                    'parity': 'ok', 'availability_criterion': 'ok', 'criterion': 'ok'},
            },
            'logs': ['.csiv/s25/evidence/ourairports-public.log', '.csiv/s25/evidence/zero-ourairports-public.log',
                     '.csiv/s25/evidence/ourairports-tokens.log', '.csiv/s25/evidence/zero-ourairports-tokens.log',
                     '.csiv/s25/evidence/rstar-bulk-regression-postgis.log', '.csiv/s25/evidence/rstar-bulk-regression-zero.log',
                     '.csiv/s25/evidence/rstar-regression-postgis.log', '.csiv/s25/evidence/rstar-regression-zero.log',
                     '.csiv/s25/evidence/s22-geo-persist-regression.log'],
        },
        'value_dashboard': {'seams': 5, 'l1_plus': 3, 'l2_plus': 2, 'seam_coverage': 0.6,
                            'value_realization_rate': 0.6, 'criterion_registration_rate': 1.0},
        'metrics': {'status': 'insufficient-data', 'p': 1.0, 'h': None,
                    'missing': ['c', 'd', 'e', 'tau', 'tfb', 'f'],
                    'loop_value_rate': 0.5, 'loop_value_closed': 112, 'loop_value_asseted': 56,
                    'note': 'only pass rate p=1.0 collected; diff coverage / defect density / escape rate / MTTR / feedback / flaky not collected, not filled with 0'},
        'summary': '.csiv/s25/evidence/verify-summary.txt',
        'report': '.csiv/s25/执行报告.md',
        'clang': '159/159 Clang 18+PostGIS (SpatialIndex=OFF, /WX); repo-wide clang-format clean',
        'design_process': '.csiv/设计过程.jsonl (22 records total, 5 S25: SPECIFY/PLAN/GREEN/VERIFY/RETRO; RELEASE CI pending, --check rc=0, --render rc=0)',
    },
    'remote_ci': remote_ci,
    'retro': {
        'issues_total': 112,
        'issues_open': 0,
        'issues_closed': 112,
        'counts': {'blocker': 0, 'major': 28, 'minor': 63, 'nit': 21},
        'round_new': {'blocker': 0, 'major': 1, 'minor': 2, 'nit': 0},
        'blocking': False,
        'iterations_proposals': 34,
        'applied': 0,
        'reports': ['.csiv/复盘报告.md', '.csiv/复盘报告-S25-OURAIRPORTS-POSTGIS-BACKENDS-b46b12cc.md'],
    },
    'history': history,
    'retrospective': {
        'status': 'done',
        'issues_path': '.csiv/issues.json',
        'counts': {'blocker': 0, 'major': 1, 'minor': 2, 'nit': 0},
    },
}
p.write_text(json.dumps(state, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('state updated head=%s ci=%s' % (head, remote_ci.get('status')))