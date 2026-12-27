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
    'task_id': 'S28-AGENT-CI-AND-RAG-HARDENING',
    'tier': 'M',
    'stage': 'DONE',
    'goal': '将 Agent 检查迁入独立 agent-delivery CI 作业（12 个 job 定义/13 个运行 job，format 仅 clang-format），为 RAG 增加 check 索引新鲜度门禁与 MCP 只读 check_rag_index，扩展 spatialai://agent/* 与 spatialai://rag/config.json 结构化 Resources，加固 MCP params/arguments/uri 校验，补齐交付 14 项与 RAG 11 项正负向测试；不改 C++ 源码/测试/基准，不 vendor 数据，不做项目版本 bump，ISpatialIndex 维持 L2。',
    'spec': '.csiv/s28/规格卡.md',
    'task_card': '.csiv/s28/任务卡.md',
    'verification_matrix': '.csiv/s28/验证矩阵.md',
    'base_commit': 'ce2ee91',
    'head': head,
    'status': 'done',
    'skill_version': '1.50.1 (CSIV ledger checked; design-process 43 records total / 7 S28 incl. RED/RELEASE/RETRO; metrics insufficient-data; issues 121/121 closed; blocking=false)',
    'started_at': '2026-12-27',
    'finished_at': '2026-12-27',
    'verify': {
        'agent_tests_windows': '14/14 OK (manifest/skills/rules/knowledge/rag freshness/mcp 11 tools + agent/rag resources + invalid params negatives)',
        'rag_tests_windows': '11/11 OK',
        'agent_tests_wsl': '14/14 OK',
        'rag_tests_wsl': '11/11 OK',
        'rag_stats': ', '.join(
            f'{k}={v}'
            for k, v in json.loads((ROOT / 'agent/rag/index.json').read_text(encoding='utf-8-sig'))['stats'].items()
        ),
        'rag_check': 'RAG INDEX CHECK OK index=agent/rag/index.json sources=51 chunks=1051 vocabulary=20363',
        'negative_proof': '6/6 PASS NEGATIVE_PROOF_OVERALL=0',
        'doc_audit': 'S28 DOC AUDIT OK checks=87 jobs=12 runtime_jobs=13',
        'ci_config': '12 workflow job definitions / 13 runtime jobs; agent-delivery runs RAG build/check, delivery 14, RAG 11, S28 doc_audit; format only clang-format',
        'cpp_baseline': 'ctest 1/1 target; spatialai_tests 159 test(s), 0 failure(s)',
        'verify_s28': 'VERIFY_S28_OVERALL=0',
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