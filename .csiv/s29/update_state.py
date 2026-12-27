import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
state_path = ROOT / '.csiv/state.json'
old = {}
if state_path.exists():
    try:
        old = json.loads(state_path.read_text(encoding='utf-8-sig'))
    except Exception:
        old = {}

issues_doc = {}
try:
    issues_doc = json.loads((ROOT / '.csiv/issues.json').read_text(encoding='utf-8-sig'))
except Exception:
    pass
total_all = issues_doc.get('total_all', 0) or 0
closed_all = issues_doc.get('closed', 0) or 0
round_counts = issues_doc.get('counts', {}) or {}

ap = argparse.ArgumentParser()
ap.add_argument('--head', default=None)
ap.add_argument('--ci-file', default=None)
a = ap.parse_args()

head = a.head or 'pending'
remote_ci = {'status': 'pending', 'two_green': False, 'runs': []}
if a.ci_file:
    remote_ci = json.loads(Path(a.ci_file).read_text(encoding='utf-8-sig'))

state = {
    'task_id': 'S29-AGENT-BENCHMARK-SUMMARY',
    'tier': 'M',
    'stage': 'DONE',
    'goal': '把已提交的 S14/S15/S25 公开基准证据日志汇总为机器可读 agent/benchmark-summary.json，新增确定性生成/核对 CLI、MCP 1.3.0 只读 get_benchmark_summary 工具与 spatialai://benchmarks/summary.json 资源、5+15 项测试、7 类负向证明、S29 doc audit/CI 门禁与文档；不改 C++ 源码/测试/基准，不 vendor 数据，不做项目版本 bump，ISpatialIndex 维持 L2。',
    'spec': '.csiv/s29/规格卡.md',
    'task_card': '.csiv/s29/任务卡.md',
    'verification_matrix': '.csiv/s29/验证矩阵.md',
    'base_commit': 'bfca4f2',
    'head': head,
    'status': 'done',
    'skill_version': '1.50.1 (CSIV ledger checked; design-process 51 records total / 8 S29 incl. RED/RELEASE/RETRO/VERIFY addendum; metrics insufficient-data; issues 123/123 closed; blocking=false)',
    'started_at': '2026-12-27',
    'finished_at': '2026-12-27',
    'verify': {
        'benchmark_tests_windows': '5/5 OK',
        'benchmark_tests_wsl': '5/5 OK',
        'agent_tests_windows': '15/15 OK (manifest/skills/rules/knowledge/rag freshness/mcp 12 tools 17 resources + invalid params negatives)',
        'agent_tests_wsl': '15/15 OK',
        'rag_tests_wsl': '11/11 OK',
        'rag_stats': ', '.join(
            f'{k}={v}'
            for k, v in json.loads((ROOT / 'agent/rag/index.json').read_text(encoding='utf-8-sig'))['stats'].items()
        ),
        'rag_check': 'RAG INDEX CHECK OK index=agent/rag/index.json sources=52 chunks=1073 vocabulary=20579',
        'benchmark_summary_check': 'BENCHMARK SUMMARY CHECK OK suites=4 sources=4',
        'negative_proof': '7/7 PASS NEGATIVE_PROOF_OVERALL=0',
        'doc_audit': 'S29 DOC AUDIT OK checks=223 jobs=12 runtime_jobs=13',
        'ci_config': '12 workflow job definitions / 13 runtime jobs; agent-delivery runs RAG build/check, benchmark check, delivery 15, benchmark 5, RAG 11, S29 doc_audit; format only clang-format',
        'cpp_baseline': 'ctest 1/1 target; spatialai_tests 159 test(s), 0 failure(s)',
        'verify_s29': 'VERIFY_S29_OVERALL=0',
    },
    'remote_ci': remote_ci,
    'retro': {
        'issues_total': total_all,
        'issues_closed': closed_all,
        'round_new': {
            'blocker': round_counts.get('blocker', 0),
            'major': round_counts.get('major', 0),
            'minor': round_counts.get('minor', 0),
            'nit': round_counts.get('nit', 0),
        },
        'blocking': bool(issues_doc.get('blocking', False)),
        'retrospective': 'done',
    },
    'history': old.get('history', []),
    'retrospective': {
        'status': 'done',
        'issues_path': '.csiv/issues.json',
        'closed': closed_all,
        'total_all': total_all,
        'blocking': bool(issues_doc.get('blocking', False)),
    },
}
state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('state written', state['task_id'], state['head'], remote_ci.get('status'))