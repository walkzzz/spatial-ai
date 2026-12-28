#!/usr/bin/env python3
import subprocess
from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')
SKILL = ROOT / '.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/记录问题.py'
issues = [
    ('minor', 'SPECIFY',
     'S32 遗留 run_doc_audit 工具描述仍写 S31 脚本，与处理器 S32 路径漂移',
     'project',
     'S33 启动复核发现 agent/mcp/server.py 的 run_doc_audit description 为 .csiv/s31/doc_audit.py，而处理器已指 .csiv/s32/doc_audit.py，tools/list 契约与执行不一致。修复为描述与处理器统一指 .csiv/s33/doc_audit.py，并在 test_mcp_schema_combinator_validation 断言描述含 s33 且不含 s31，doc_audit 额外断言旧 S31 描述已移除。'),
    ('minor', 'VERIFY',
     'S33 Windows 全量测试先于 RAG 索引重建运行导致 3 项索引新鲜度断言失败',
     'project',
     '修改文档与 Agent 资产后先运行 test_agent_delivery 未先执行 rag.py build，导致 test_rag_index_is_current、test_mcp_agent_rag_resources_and_rag_check、test_mcp_extended_tools_and_resources 三项因索引陈旧失败；先重建索引再复跑交付测试 19/19 通过，随后 verify.sh 按 build→check→tests 顺序全绿。'),
    ('nit', 'VERIFY',
     'S33 verify.sh 生成时使用 CRLF 导致 WSL 首轮 set -o pipefail 解析失败',
     'project',
     '用 Windows Python write_text 生成 .csiv/s33/verify.sh 时默认写出 CRLF，WSL bash 首轮报 line 2: set: pipefail: invalid option name（rc=2）；以 newline="\\n" 重写 verify.sh/retro-metrics.sh 为 LF 后 verify.sh 输出 VERIFY_S33_OVERALL=0。'),
]
for sev, stage, summary, target, detail in issues:
    detail_file = ROOT / '.csiv/s33/evidence' / f'issue-{sev}-{stage}-detail.txt'
    detail_file.write_text(detail, encoding='utf-8')
    proc = subprocess.run(
        ['python3', str(SKILL), str(ROOT), sev, stage, summary, target, str(detail_file)],
        cwd=str(ROOT), text=True, capture_output=True,
    )
    print(proc.stdout.strip())
    if proc.stderr.strip():
        print(proc.stderr.strip())
    if proc.returncode != 0:
        raise SystemExit(proc.returncode)
print('recorded 3 S33 issues')