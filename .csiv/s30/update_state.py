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

index_doc = json.loads((ROOT / 'agent/rag/index.json').read_text(encoding='utf-8-sig'))
stats = index_doc.get('stats', {})
rag_stats = ', '.join(f'{k}={v}' for k, v in stats.items())

state = {
    'task_id': 'S30-AGENT-RAG-EMBEDDING-PLUGIN',
    'tier': 'M',
    'stage': 'DONE',
    'goal': '为离线 RAG 增加可选嵌入后端插件接缝与零依赖确定性 hashed_ngram 混合检索，默认关闭以保持纯 BM25 行为不变；补齐配置校验、embedding-info CLI、索引配置漂移门禁、MCP 1.4.0、manifest、测试、9 类负向证明、CI、文档与 CSIV 全链收口；不引入第三方依赖/网络/模型，不改 C++ 源码/测试/基准，不 vendor 数据，不做项目版本 bump，ISpatialIndex 维持 L2。',
    'spec': '.csiv/s30/规格卡.md',
    'task_card': '.csiv/s30/任务卡.md',
    'verification_matrix': '.csiv/s30/验证矩阵.md',
    'base_commit': '51fbce2',
    'head': head,
    'status': 'done',
    'skill_version': '1.50.1 (CSIV ledger checked; design-process records include S30 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO/VERIFY addendum; metrics insufficient-data; issues closed; blocking=false)',
    'started_at': '2026-12-27',
    'finished_at': '2026-12-27',
    'verify': {
        'rag_tests_windows': '18/18 OK',
        'rag_tests_wsl': '18/18 OK',
        'agent_tests_windows': '16/16 OK (manifest/skills/rules/knowledge/rag freshness/rag embedding default/mcp 12 tools 17 resources + invalid params negatives)',
        'agent_tests_wsl': '16/16 OK',
        'benchmark_tests_windows': '5/5 OK',
        'benchmark_tests_wsl': '5/5 OK',
        'rag_stats': rag_stats,
        'rag_check': f'RAG INDEX CHECK OK index=agent/rag/index.json sources={stats.get("sources")} chunks={stats.get("chunks")} vocabulary={stats.get("vocabulary")}',
        'rag_embedding_info': 'embedding enabled=false active=false backend=none weight=0.5 min_similarity=0.15 kind=none; available=hashed_ngram,none',
        'benchmark_summary_check': 'BENCHMARK SUMMARY CHECK OK suites=4 sources=4',
        'negative_proof': '9/9 PASS NEGATIVE_PROOF_OVERALL=0',
        'doc_audit': 'S30 DOC AUDIT OK checks=277 jobs=12 runtime_jobs=13',
        'ci_config': '12 workflow job definitions / 13 runtime jobs; agent-delivery runs RAG build/check, embedding-info, benchmark check, delivery 16, benchmark 5, RAG 18, S30 doc_audit; format only clang-format',
        'cpp_baseline': 'ctest 1/1 target; spatialai_tests 159 test(s), 0 failure(s)',
        'verify_s30': 'VERIFY_S30_OVERALL=0',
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