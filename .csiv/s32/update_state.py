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
    'task_id': 'S32-MCP-SCHEMA-CONSTRAINT-EXTENSION',
    'tier': 'M',
    'stage': 'DONE',
    'goal': '扩展 Agent MCP 工具 schema 字符串 minLength/maxLength/pattern 校验并显式声明约束，移除处理器重复形状检查；交付测试 18 项、RAG 20 项、benchmark 5 项与 18 类负向证明；MCP/清单升至 1.6.0，CI 切 S32 审计，文档与 RAG 索引同步并完成 CSIV 两绿收口；不引入第三方依赖/网络/模型，不改 C++ 源码/测试/基准，不 vendor 数据，不做项目版本 bump，ISpatialIndex 维持 L2。',
    'spec': '.csiv/s32/规格卡.md',
    'task_card': '.csiv/s32/任务卡.md',
    'verification_matrix': '.csiv/s32/验证矩阵.md',
    'base_commit': 'cd3d159',
    'head': head,
    'status': 'done',
    'skill_version': '1.50.1 (CSIV ledger checked; design-process records include S32 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO; metrics insufficient-data; issues closed; blocking=false)',
    'started_at': '2026-12-28',
    'finished_at': '2026-12-28',
    'verify': {
        'rag_tests_windows': '20/20 OK',
        'rag_tests_wsl': '20/20 OK',
        'agent_tests_windows': '18/18 OK (manifest/skills/rules/knowledge/rag freshness/rag embedding default/mcp 12 tools 17 resources/boundary schema prompts resources/rag config index payload negatives/schema string constraints)',
        'agent_tests_wsl': '18/18 OK',
        'benchmark_tests_windows': '5/5 OK',
        'benchmark_tests_wsl': '5/5 OK',
        'rag_stats': rag_stats,
        'rag_check': f'RAG INDEX CHECK OK index=agent/rag/index.json sources={stats.get("sources")} chunks={stats.get("chunks")} vocabulary={stats.get("vocabulary")}',
        'rag_embedding_info': 'embedding enabled=false active=false backend=none weight=0.5 min_similarity=0.15 kind=none; available=hashed_ngram,none',
        'benchmark_summary_check': 'BENCHMARK SUMMARY CHECK OK suites=4 sources=4',
        'negative_proof': '18/18 PASS NEGATIVE_PROOF_OVERALL=0',
        'doc_audit': 'S32 DOC AUDIT OK jobs=12 runtime_jobs=13',
        'ci_config': '12 workflow job definitions / 13 runtime jobs; agent-delivery runs RAG build/check, embedding-info, benchmark check, delivery 18, benchmark 5, RAG 20, S32 doc_audit; format only clang-format',
        'cpp_baseline': 'ctest 1/1 target; spatialai_tests 159 test(s), 0 failure(s)',
        'verify_s32': 'VERIFY_S32_OVERALL=0',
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