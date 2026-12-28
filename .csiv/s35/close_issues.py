#!/usr/bin/env python3
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CLOSE = ROOT / '.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/关闭问题.py'
items = [
    ('摘要立项基线 0.6250/0.7180',
     '已修：全部 S35 文档入库后先重建 agent/rag/index.json（sources=60 chunks=1222 vocabulary=22218），再运行 python agent/rag/eval_summary.py build/check 获得最终语料 1.0000/0.6319/0.7237 并回写当前 S35 报告/overview/roadmap/sprints/CHANGELOG/KB；回归用例为 test_rag_eval_summary_build_and_check_match_live、test_rag_eval_summary_check_detects_stale_summary 与 eval_summary.py check；规则为 S35 文档入库后必须重建索引与摘要并按最终语料实测记录；门禁为 rag.py eval、eval_summary.py check 与 S35 doc_audit；阈值 recall_at_k=0.90、mrr_at_k=0.55、ndcg_at_k=0.65，实测 1.0000/0.6319/0.7237。'),
    ('doc_audit 首轮 3 项 token 未对齐',
     '已修：将 doc_audit 对 eval_summary.py 的断言改为实际事实源 evaluation["passed"]，在 spatial-ai SKILL.md 摘要段补 RAG 测试 26 项/交付 20 项/负向 28 类，在 ADR-0002 验证段补 28 类与 NEGATIVE_PROOF_OVERALL=0；回归用例为 python .csiv/s35/doc_audit.py、test_mcp_extended_tools_and_resources 与 test_mcp_rag_eval_summary_tool_and_resource；规则为审计 token 必须可在事实源连续匹配且同步测试计数与负向证明口径；门禁为 S35 doc_audit 与交付测试；阈值 0 error 且 S35 DOC AUDIT OK checks=477 jobs=12 runtime_jobs=13。'),
    ('文档同步脚本首轮 3 处锚点',
     '已修：按真实文件校正 overview §3 S34 表格行、agent/README.md 无 RAG 表格行（改为实际测试清单行）、spatial-ai-release SKILL.md “独立执行”措辞的锚点并保留 CRLF，脚本补幂等跳过；回归用例为 python .csiv/s35/sync_docs.py 与全部文档 token 检查；规则为同步脚本锚点必须来自真实文件现状且不覆盖历史存档；门禁为 S35 doc_audit 与 git diff 审查；阈值 0 error、checks=477。'),
]
for keyword, resolution in items:
    proc = subprocess.run(
        [sys.executable, str(CLOSE), str(ROOT), '--match', keyword, '--resolution', resolution, '--strict'],
        cwd=str(ROOT), text=True, capture_output=True, encoding='utf-8',
    )
    print(proc.stdout.strip())
    if proc.stderr.strip():
        print(proc.stderr.strip())
    if proc.returncode != 0:
        raise SystemExit(proc.returncode)
print('closed S35 issues')