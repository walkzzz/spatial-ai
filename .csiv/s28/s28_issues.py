import subprocess
import sys
from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')
SKILL = ROOT / '.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts'
EV = ROOT / '.csiv/s28/evidence'
issues_jsonl = ROOT / '.csiv/issues.jsonl'


def run(cmd):
    r = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)
    print(r.returncode, (r.stdout + r.stderr).strip()[:500])
    return r


records = [
    (
        'minor', 'INIT', 'S28: CSIV sync_publish 同版本内容不一致由 1.48.0 残留运行时文件导致',
        'CSIV sync_publish 同版本内容不一致',
        'csiv-sync-recovery.txt',
        'sync_publish.py --mode auto 返回 same-version-different-content：主 Skill 目录残留 1.48.0 运行时文件 '
        '（.csiv/待补字段.json、scripts/测试与证据/结果.json），本地 124 文件 vs 远端回执 122 文件。'
        '将两个旧文件移至 E:\\Temp\\System\\csiv_stale_1.48.0\\ 后，--mode check 恢复 status=up-to-date 1.50.1；'
        'WSL 项目副本 doctor.sh 输出 DOCTOR PASS。',
        '已清理/备份旧 1.48.0 残留文件并验证 --mode check=up-to-date 1.50.1 与 doctor PASS；规则 R1/R11 要求'
        '同步状态与版本事实可复核；沉淀物 .csiv/s28/evidence/csiv-sync-recovery.txt 与 doctor/log 证据；'
        '阈值=0 同步错误、0 doctor 失败。',
    ),
    (
        'minor', 'GREEN', 'S28: doc_audit 初跑 3 项 token 断言与实际实现/文档字面不一致',
        'doc_audit 初跑 3 项 token 断言',
        'doc-audit-token-mismatch.txt',
        'python .csiv/s28/doc_audit.py 首跑 rc=1：rag.py 动态生成 "[{i}]" 路径而审计断言字面 chunks[；'
        'overview §4.30 标题缺任务号 S28-AGENT-CI-AND-RAG-HARDENING；Cursor 规则缺字面 S28。'
        '将审计断言改为 "[{i}]"，标题补任务号，Cursor 句子补 (S28 freshness gate)/(S28 doc audit)。',
        '已修复 3 项断言/文档字面漂移并复跑 S28 DOC AUDIT OK checks=87 jobs=12 runtime_jobs=13；'
        '规则 R12/R14 要求判据可点名且文档与实现一致；沉淀物 .csiv/s28/doc_audit.py、'
        'test_agent_delivery.py 14 项与 .csiv/s28/negative_proof.py 6 类负向证明；阈值=doc_audit 0 失败、负向 6/6。',
    ),
]

for severity, stage, summary, match_key, detail_name, detail, resolution in records:
    existing_text = issues_jsonl.read_text(encoding='utf-8') if issues_jsonl.exists() else ''
    if summary not in existing_text:
        detail_path = EV / detail_name
        detail_path.write_text(detail + '\n', encoding='utf-8')
        r = run([sys.executable, str(SKILL / '记录问题.py'), str(ROOT), severity, stage, summary, 'project', str(detail_path)])
        if r.returncode != 0:
            raise SystemExit(r.returncode)
    r = run([sys.executable, str(SKILL / '关闭问题.py'), str(ROOT), '--match', match_key, '--resolution', resolution, '--strict'])
    if r.returncode not in (0, 3):
        raise SystemExit(r.returncode)

print('S28 issue helper done')