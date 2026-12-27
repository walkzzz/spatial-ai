#!/usr/bin/env python3
"""S29 设计过程台账追加脚本（最终文档/两绿 VERIFY addendum）。"""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / ".csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/设计过程.py"
TASK = "S29-AGENT-BENCHMARK-SUMMARY"


def main() -> int:
    cmd = [
        sys.executable, str(SCRIPT), str(ROOT), "--add",
        "--task-id", TASK, "--phase", "VERIFY",
        "--decision",
        "VERIFY addendum：回填连续两绿 run 52111107129（2c8daf5）与 52111728418（40fadd5）并更新报告/过程概要/roadmap/sprints 后重跑 verify.sh，输出 VERIFY_S29_OVERALL=0；最终 RAG 索引 sources=52 chunks=1073 vocabulary=20579 avg_tokens=216.239，benchmark 5/5、交付 15/15、RAG 11/11、负向 7/7、S29 DOC AUDIT OK checks=223 保持通过。",
        "--alternatives",
        "A：不重建 RAG 索引只改文档（交付测试新鲜度与 MCP check 失败，弃）；B：保留旧的 1071/20577 统计而不重跑 verify（与最终索引/日志不一致，弃）；C：把两绿按首绿状态结束（不满足 CSIV 连续两绿门禁，弃）；D：为回填文档跳过全链验证（缺最终工作树验证证据，弃）。",
        "--evidence",
        ".csiv/s29/evidence/verify.log -> VERIFY_S29_OVERALL=0；rag-check.log -> RAG INDEX CHECK OK index=agent/rag/index.json sources=52 chunks=1073 vocabulary=20579；doc-audit.log -> S29 DOC AUDIT OK checks=223 jobs=12 runtime_jobs=13；ci-two-green.json -> runs 52111107129/52111728418 均 13/13 success。",
        "--revisit-if",
        "若后续再次更新文档/Agent 资产，必须重建 RAG 索引并重跑 verify.sh 与 doc_audit，保持报告统计与最终索引一致。",
        "--by", "agent",
    ]
    r = subprocess.run(cmd, text=True, capture_output=True)
    if r.returncode != 0:
        sys.stderr.write(r.stdout + r.stderr)
        return r.returncode
    print("VERIFY addendum: rc=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())