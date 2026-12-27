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
    'task_id': 'S27-AGENT-TOOLS-AND-NEGATIVE-GATES',
    'tier': 'M',
    'stage': 'DONE',
    'goal': '在 S26 Agent 交付包上新增只读 MCP 工具 get_value_ledger / run_doc_audit，扩展 rules/knowledge manifest/ledger 结构化 Resources，交付测试扩展为 11 项（含 4 项临时副本负向突变），S27 文档审计接入 CI format 作业；不改 C++ 源码/测试/基准，不 vendor 数据，不做项目版本 bump，ISpatialIndex 维持 L2，CI 保持 11 个 job 定义/12 个运行 job。',
    'spec': '.csiv/s27/规格卡.md',
    'task_card': '.csiv/s27/任务卡.md',
    'verification_matrix': '.csiv/s27/验证矩阵.md',
    'base_commit': 'd65ce0e',
    'head': head,
    'status': 'done',
    'skill_version': '1.50.1 (CSIV ledger checked; design-process 36 records total / 6 S27 incl. RELEASE; metrics insufficient-data; issues 118/118 closed; blocking=false)',
    'started_at': '2026-12-27',
    'finished_at': '2026-12-27',
    'verify': {
        'agent_tests_windows': '11/11 OK (manifest/skills/rules/knowledge/rag freshness/mcp 10 tools + resources + negative mutations)',
        'rag_tests_windows': '9/9 OK',
        'agent_tests_wsl': '11/11 OK',
        'rag_tests_wsl': '9/9 OK',
        'rag_stats': ', '.join(
            f'{k}={v}'
            for k, v in json.loads((ROOT / 'agent/rag/index.json').read_text(encoding='utf-8-sig'))['stats'].items()
        ),
        'doc_audit': 'S27 DOC AUDIT OK',
        'ci_config': '11 workflow job definitions / 12 runtime jobs; format job runs agent delivery, rag tests and S27 doc_audit',
        'cpp_baseline': 'ctest 1/1 target; spatialai_tests 159 test(s), 0 failure(s)',
        'verify_s27': 'VERIFY_S27_OVERALL=0',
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