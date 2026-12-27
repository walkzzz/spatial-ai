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

history = old.get('history', [])
if not any(h.get('task_id') == 'S24-OURAIRPORTS-SECOND-DATASET' for h in history):
    history.insert(0, {
        'task_id': 'S24-OURAIRPORTS-SECOND-DATASET',
        'commit': head,
        'report': '.csiv/s24/执行报告.md',
        'counts': {'blocker': 0, 'major': 2, 'minor': 1, 'nit': 1},
    })
else:
    for h in history:
        if h.get('task_id') == 'S24-OURAIRPORTS-SECOND-DATASET':
            h['commit'] = head

remote_ci = {
    'status': 'pending',
    'two_green': False,
    'runs': [],
    'note': 'S24 commit/push and CI runs pending; will be backfilled after two consecutive green runs.',
}
if ci_file:
    remote_ci = json.loads(ci_file.read_text(encoding='utf-8'))

state = {
    'task_id': 'S24-OURAIRPORTS-SECOND-DATASET',
    'tier': 'M',
    'stage': 'DONE',
    'goal': ('为 ISpatialIndex 补齐第二公开真实数据集 OurAirports airports.csv：新增零依赖 RFC4180 CSV 解析器 '
             '（AirportPoint/OurairportsLoadStats/parse_ourairports_airports/load_ourairports_airports）、固定 commit/blob/SHA-256/bytes/lines '
             '拉取脚本（固定 commit，raw 直链 -> codeload tarball -> GitHub API blob 多端点回退，每步 SHA-256 校验）与 86,611 机场公开基准（Flat/RStarTree/RStarTreeBulkLoad，可选平面 PostGIS parity）；新增 3 项测试使零依赖/Clang/ASan 159、'
             '全后端 /WX 170；CI 两个后端作业接入拉取/基准/artifact；不改任何后端实现与 Auto、不 vendor 数据、不做版本 bump；ISpatialIndex 维持 L2。'),
    'spec': '.csiv/s24/规格卡.md',
    'task_card': '.csiv/s24/任务卡.md',
    'verification_matrix': '.csiv/s24/验证矩阵.md',
    'base_commit': '0b2438e',
    'head': head,
    'status': 'done',
    'skill_version': ('1.48.0 (canonical user skill verified up-to-date in Windows; WSL sync_publish auto verify-failed on shared path was environment/path quirk; '
                      'doctor PASS; maturity M1 gate_fit effective; metrics insufficient-data; design-process ledger 18 records total / 7 S24)'),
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
                'flat_build_ms': 0.929264,
                'rstar_build_ms': 9.622770,
                'rstar_bulk_build_ms': 4.001182,
                'build_speedup': 2.404981828,
                'radius_speedup': 24.49877412,
                'bbox_speedup': 14.46715777,
                'p50_ms': {'radius1deg': {'flat': 0.1149115, 'rstar': 0.0046905, 'rstar_bulk': 0.005031},
                           'bbox2deg': {'flat': 0.0824845, 'rstar': 0.0057015, 'rstar_bulk': 0.0065705},
                           'nearest': {'flat': 0.065445, 'rstar': 0.0071795, 'rstar_bulk': 0.0162445}},
            },
            'metric': {
                'flat_build_ms': 0.922676,
                'rstar_build_ms': 8.643916,
                'rstar_bulk_build_ms': 3.222127,
                'build_speedup': 2.682673898,
                'radius_speedup': 15.02262757,
                'bbox_speedup': 15.67381664,
                'p50_ms': {'radius1deg': {'flat': 0.065063, 'rstar': 0.004331, 'rstar_bulk': 0.00511},
                           'bbox2deg': {'flat': 0.0759945, 'rstar': 0.0048485, 'rstar_bulk': 0.0052015},
                           'nearest': {'flat': 0.065343, 'rstar': 0.0072935, 'rstar_bulk': 0.0084775}},
            },
            'postgis': {
                'dsn': 'configured', 'available': 1, 'expected': 1,
                'build_ms': 894.584122, 'insert_ms': 0.478314, 'finalize_ms': 894.105808,
                'p50_ms': {'radius1deg': 0.3062595, 'bbox2deg': 0.2799145, 'nearest': 0.241286},
                'parity': 'ok', 'availability_criterion': 'ok', 'criterion': 'ok',
            },
            'tokens': ['airports=86611 accepted=86611 skipped=0', 'rstar_available=1',
                       'rstar_bulk_available=1', 'rstar_bulk_expected=1', 'parity=ok',
                       'availability_criterion=ok', 'criterion=ok', 'metric_parity=ok',
                       'metric_criterion=ok', 'postgis_dsn=configured', 'postgis_available=1',
                       'postgis_expected=1', 'postgis_parity=ok', 'postgis_availability_criterion=ok',
                       'postgis_criterion=ok', 'overall_criterion=ok'],
            'log': '.csiv/s24/evidence/ourairports-public.log',
            'zero_log': '.csiv/s24/evidence/zero-ourairports-public.log',
            'honest_note': ('OurAirports 86,611 real airports: memory backends meet pre-registered parity/query/build criteria; '
                            'PostGIS planar parity/availability is verified but slower than in-process Flat/RStarTree on local TCP; no PostGIS speed threshold is claimed.'),
            'regressions': {
                's23_rstar_bulk': {'postgis': 'parity=ok criterion=ok metric_parity=ok metric_criterion=ok',
                                   'zero_dependency': 'rstar_available=0 parity=ok criterion=ok metric_parity=ok metric_criterion=ok'},
                's16_rstar_dataset': {'postgis': 'rstar_available=1 parity=ok criterion=ok metric_parity=ok metric_criterion=ok',
                                      'zero_dependency': 'rstar_available=0 parity=ok criterion=ok metric_parity=ok metric_criterion=ok'},
                's22_geo_persist': {'sphere_parity': 'ok', 'spheroid_parity': 'ok', 'reopen_count_ok': 'ok',
                                    'parity': 'ok', 'availability_criterion': 'ok', 'criterion': 'ok'},
            },
            'logs': ['.csiv/s24/evidence/ourairports-public.log', '.csiv/s24/evidence/zero-ourairports-public.log',
                     '.csiv/s24/evidence/rstar-bulk-regression-postgis.log', '.csiv/s24/evidence/rstar-bulk-regression-zero.log',
                     '.csiv/s24/evidence/rstar-regression-postgis.log', '.csiv/s24/evidence/s22-geo-persist-regression.log'],
        },
        'value_dashboard': {'seams': 5, 'l1_plus': 3, 'l2_plus': 2, 'seam_coverage': 0.6,
                            'value_realization_rate': 0.6, 'criterion_registration_rate': 1.0},
        'metrics': {'status': 'insufficient-data', 'p': 1.0, 'h': None,
                    'missing': ['c', 'd', 'e', 'tau', 'tfb', 'f'],
                    'loop_value_rate': 0.4862, 'loop_value_closed': 109, 'loop_value_asseted': 53,
                    'note': 'only pass rate p=1.0 collected; diff coverage / defect density / escape rate / MTTR / feedback / flaky not collected, not filled with 0'},
        'summary': '.csiv/s24/evidence/verify-summary.txt',
        'report': '.csiv/s24/执行报告.md',
        'clang': '159/159 Clang 18+PostGIS (SpatialIndex=OFF, /WX); repo-wide clang-format clean',
        'design_process': '.csiv/设计过程.jsonl (18 records total, 7 S24: SPECIFY/PLAN/GREEN/VERIFY/VERIFY addendum/RETRO/RELEASE CI 403 fix, --check rc=0, --render rc=0)',
    },
    'remote_ci': remote_ci,
    'retro': {
        'issues_total': 109,
        'issues_open': 0,
        'issues_closed': 109,
        'counts': {'blocker': 0, 'major': 27, 'minor': 61, 'nit': 21},
        'round_new': {'blocker': 0, 'major': 2, 'minor': 1, 'nit': 1},
        'blocking': False,
        'iterations_proposals': 33,
        'applied': 0,
        'reports': ['.csiv/复盘报告.md', '.csiv/复盘报告-S24-OURAIRPORTS-SECOND-DATASET-598988aa.md'],
    },
    'history': history,
    'retrospective': {
        'status': 'done',
        'issues_path': '.csiv/issues.json',
        'counts': {'blocker': 0, 'major': 2, 'minor': 1, 'nit': 1},
    },
}
p.write_text(json.dumps(state, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('state updated head=%s ci=%s' % (head, remote_ci.get('status')))