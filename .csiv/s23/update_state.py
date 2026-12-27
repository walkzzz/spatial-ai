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
if not any(h.get('task_id') == 'S23-RSTAR-BULK-LOAD' for h in history):
    history.insert(0, {
        'task_id': 'S23-RSTAR-BULK-LOAD',
        'commit': head,
        'report': '.csiv/s23/执行报告.md',
        'counts': {'blocker': 0, 'major': 1, 'minor': 1, 'nit': 1},
    })
else:
    for h in history:
        if h.get('task_id') == 'S23-RSTAR-BULK-LOAD':
            h['commit'] = head

remote_ci = {
    'status': 'pending',
    'two_green': False,
    'runs': [],
    'note': 'S23 commit/push and CI runs pending; will be backfilled after two consecutive green runs.',
}
if ci_file:
    remote_ci = json.loads(ci_file.read_text(encoding='utf-8'))

state = {
    'task_id': 'S23-RSTAR-BULK-LOAD',
    'tier': 'M',
    'stage': 'DONE',
    'goal': ('为 ISpatialIndex 新增显式 SpatialIndexBackend::RStarTreeBulkLoad（name rstar_bulk）外部 STR 批量装载后端：'
             '复用 S16 自适应分桶，build() 通过 BucketBulkStream : sidx::IDataStream 调用 libspatialindex '
             'RTree::createAndBulkLoadNewRTree(BLM_STR, stream, storage, 0.7, 16, 16, 2, RV_RSTAR, root_id)；'
             '零依赖/无库工厂返回 nullptr；Auto 仍 rtree/flat 不选新后端；既有 RStarTree 逐桶路径与所有查询/生命周期语义不变；'
             '修复 IData::getData 调用方拥有载荷与 bulk 流载荷所有权泄漏（ASan/UBSan+libspatialindex 156/156 无泄漏）；'
             '新增 2 项测试（零依赖 156 / 全后端 167）、公开 GeoNames cities1000 bulk-load 基准与 CI 步骤；'
             'ISpatialIndex 维持 L2；不做版本 bump'),
    'spec': '.csiv/s23/规格卡.md',
    'task_card': '.csiv/s23/任务卡.md',
    'verification_matrix': '.csiv/s23/验证矩阵.md',
    'base_commit': 'a23a212',
    'head': head,
    'status': 'done',
    'skill_version': ('1.48.0 (canonical user skill verified up-to-date in Windows; WSL sync_publish auto verify-failed on shared path was environment/path quirk; '
                      'doctor PASS; maturity M1 gate_fit effective; metrics insufficient-data; design-process ledger 11 records total / 6 S23)'),
    'started_at': '2026-12-27',
    'finished_at': '2026-12-27',
    'verify': {
        'tests': ('156/156 zero-dependency ci (PostGIS=OFF, SpatialIndex=OFF); 167/167 PostGIS+Ceres+GTSAM+libspatialindex /WX (DSN set); '
                  '156/156 zero-dependency+bench; 156/156 Clang 18+PostGIS (SpatialIndex=OFF); 156/156 Debug ASan/UBSan+libspatialindex'),
        'asan': '156/156 clean with ASAN_OPTIONS=detect_leaks=1 and libspatialindex enabled (bulk path covered)',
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
            'libpq_dev': '16.16-0ubuntu0.24.04.1',
            'dsn_env': 'SPATIALAI_POSTGIS_DSN',
            'setup_script': '.csiv/s18/setup-db.sh',
            'dataset': 'benchmarks/data/cities1000.txt (GeoNames cities1000)',
            'sha256': '2da58594ccb70088a3ecefa18acf50ee129b5e05c3db207e668bfffb27bdf6ae',
            'cities': 135233,
        },
        'benchmark': {
            'binary': 'bench_spatial_index_rstar_bulk',
            'dataset': 'benchmarks/data/cities1000.txt',
            'sha256': '2da58594ccb70088a3ecefa18acf50ee129b5e05c3db207e668bfffb27bdf6ae',
            'cities': 135233,
            'accepted': 135233,
            'skipped': 0,
            'queries': 100,
            'city_queries': 80,
            'uniform_queries': 20,
            'matrix': {
                'degree': {
                    'flat_build_ms': 1.945446,
                    'rstar_build_ms': 12.878882,
                    'rstar_bulk_build_ms': 4.320424,
                    'build_speedup': 2.980930112,
                    'p50_ms': {'radius1deg': {'rstar': 0.0069405, 'rstar_bulk': 0.0097375},
                               'bbox2deg': {'rstar': 0.007085, 'rstar_bulk': 0.012367},
                               'nearest': {'rstar': 0.0078555, 'rstar_bulk': 0.018577}},
                    'hits_avg': {'radius1deg': 308.87, 'bbox2deg': 378.85},
                },
                'metric': {
                    'flat_build_ms': 2.000156,
                    'rstar_build_ms': 12.599262,
                    'rstar_bulk_build_ms': 4.490270,
                    'build_speedup': 2.805902986,
                    'p50_ms': {'radius1deg': {'rstar': 0.007138, 'rstar_bulk': 0.0136405},
                               'bbox2deg': {'rstar': 0.007615, 'rstar_bulk': 0.012438},
                               'nearest': {'rstar': 0.0080645, 'rstar_bulk': 0.011361}},
                },
                'tokens': [
                    'rstar_available=1', 'rstar_bulk_available=1', 'rstar_bulk_expected=1',
                    'parity=ok', 'availability_criterion=ok', 'criterion=ok',
                    'metric_rstar_available=1', 'metric_rstar_bulk_available=1', 'metric_rstar_bulk_expected=1',
                    'metric_parity=ok', 'metric_availability_criterion=ok', 'metric_criterion=ok',
                    'overall_criterion=ok',
                ],
                'zero_dependency_tokens': [
                    'rstar_available=0', 'rstar_bulk_available=0', 'rstar_bulk_expected=0',
                    'parity=ok', 'availability_criterion=ok', 'criterion=ok',
                    'metric_parity=ok', 'metric_criterion=ok', 'overall_criterion=ok',
                ],
                'log': '.csiv/s23/evidence/rstar-bulk-public.log',
                'zero_log': '.csiv/s23/evidence/zero-rstar-bulk-public.log',
                'verify_rerun_log': '.csiv/s23/evidence/verify-rstar-bulk-public.log',
                'verify_rerun': {
                    'degree': {'rstar_build_ms': 15.502763, 'rstar_bulk_build_ms': 5.277262,
                               'build_speedup': 2.937652707,
                               'p50_ms': {'radius1deg': {'rstar': 0.0085045, 'rstar_bulk': 0.0103975},
                                          'bbox2deg': {'rstar': 0.0100575, 'rstar_bulk': 0.0136615},
                                          'nearest': {'rstar': 0.009128, 'rstar_bulk': 0.0136335}}},
                    'metric': {'rstar_build_ms': 14.431857, 'rstar_bulk_build_ms': 5.518023,
                               'build_speedup': 2.615403560,
                               'p50_ms': {'radius1deg': {'rstar': 0.009237, 'rstar_bulk': 0.009558},
                                          'bbox2deg': {'rstar': 0.0088035, 'rstar_bulk': 0.0109695},
                                          'nearest': {'rstar': 0.0103035, 'rstar_bulk': 0.011819}}},
                    'overall_criterion': 'ok',
                },
            },
            'honest_note': ('Matrix bulk build is ~2.8-3.0x faster than per-bucket RStarTree, but query P50 is slower than RStarTree in this run '
                            '(matrix ~1.4-2.4x; verify rerun also slightly slower). No query speed advantage is claimed; no tight speed threshold was pre-registered.'),
            'regressions': {
                's16_rstar': {'postgis': 'parity=ok criterion=ok metric_parity=ok metric_criterion=ok',
                              'zero_dependency': 'rstar_available=0 parity=ok criterion=ok metric_parity=ok metric_criterion=ok',
                              'verify_rerun_rc': 0},
                's22_geo_persist': {'sphere_parity': 'ok', 'spheroid_parity': 'ok', 'reopen_count_ok': 'ok',
                                    'parity': 'ok', 'availability_criterion': 'ok', 'criterion': 'ok',
                                    'verify_rerun_rc': 0},
            },
            'logs': ['.csiv/s23/evidence/rstar-bulk-public.log', '.csiv/s23/evidence/zero-rstar-bulk-public.log',
                     '.csiv/s23/evidence/rstar-regression-zero.log', '.csiv/s23/evidence/rstar-regression-postgis.log',
                     '.csiv/s23/evidence/s22-geo-persist-regression.log'],
        },
        'value_dashboard': {'seams': 5, 'l1_plus': 3, 'l2_plus': 2, 'seam_coverage': 0.6,
                            'value_realization_rate': 0.6, 'criterion_registration_rate': 1.0},
        'metrics': {'status': 'insufficient-data', 'p': 1.0, 'h': None,
                    'missing': ['c', 'd', 'e', 'tau', 'tfb', 'f'],
                    'loop_value_rate': 0.4667, 'loop_value_closed': 105, 'loop_value_asseted': 49,
                    'note': 'only pass rate p=1.0 collected; diff coverage / defect density / escape rate / MTTR / feedback / flaky not collected, not filled with 0'},
        'summary': '.csiv/s23/evidence/verify-summary.txt',
        'report': '.csiv/s23/执行报告.md',
        'clang': '156/156 Clang 18+PostGIS (SpatialIndex=OFF, /WX); repo-wide clang-format clean',
        'design_process': '.csiv/设计过程.jsonl (11 records total, 6 S23: SPECIFY/PLAN/GREEN/VERIFY/RETROx2, --check rc=0, --render rc=0)',
    },
    'remote_ci': remote_ci,
    'retro': {
        'issues_total': 105,
        'issues_open': 0,
        'issues_closed': 105,
        'counts': {'blocker': 0, 'major': 25, 'minor': 60, 'nit': 20},
        'round_new': {'blocker': 0, 'major': 1, 'minor': 1, 'nit': 1},
        'blocking': False,
        'iterations_proposals': 31,
        'applied': 0,
        'reports': ['.csiv/复盘报告.md', '.csiv/复盘报告-S23-RSTAR-BULK-LOAD-a7fe3185.md'],
    },
    'history': history,
    'retrospective': {
        'status': 'done',
        'issues_path': '.csiv/issues.json',
        'counts': {'blocker': 0, 'major': 1, 'minor': 1, 'nit': 1},
    },
}
p.write_text(json.dumps(state, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('state updated head=%s ci=%s' % (head, remote_ci.get('status')))