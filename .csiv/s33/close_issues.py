#!/usr/bin/env python3
import subprocess
from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')
CLOSE = ROOT / '.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/关闭问题.py'
items = [
    ('run_doc_audit 工具描述仍写 S31',
     '已修：run_doc_audit 描述与处理器统一指 .csiv/s33/doc_audit.py，回归用例为 test_mcp_schema_combinator_validation 断言描述含 s33 且不含 s31；规则为 tools/list 描述与真实脚本路径必须单一事实源；门禁为 S33 doc_audit 断言旧 S31 描述已移除；阈值 0 error 且 S33 DOC AUDIT OK checks=297。'),
    ('Windows 全量测试先于 RAG 索引重建',
     '已修：文档改动后先执行 rag.py build 再跑交付测试，回归用例为 test_rag_index_is_current/test_mcp_agent_rag_resources_and_rag_check/test_mcp_extended_tools_and_resources；规则为被索引文档变更后必须 build→check→tests；门禁为 rag.py check 与交付 19 项；阈值 RAG INDEX CHECK OK 且 19/19 OK。'),
    ('verify.sh 生成时使用 CRLF',
     '已修：.csiv/s33/verify.sh 与 retro-metrics.sh 以 newline="\\n" 重写为 LF；回归用例为 WSL bash 执行 verify.sh；规则为 WSL shell 脚本必须 LF 换行；门禁为 verify.sh 全链与 VERIFY_S33_OVERALL=0；阈值 rc=0 且 C++ 159 test(s) 0 failure(s)。'),
]
for keyword, resolution in items:
    proc = subprocess.run(
        ['python3', str(CLOSE), str(ROOT), '--match', keyword, '--resolution', resolution, '--strict'],
        cwd=str(ROOT), text=True, capture_output=True,
    )
    print(proc.stdout.strip())
    if proc.stderr.strip():
        print(proc.stderr.strip())
    if proc.returncode != 0:
        raise SystemExit(proc.returncode)
print('closed S33 issues')