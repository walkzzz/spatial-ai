#!/usr/bin/env python3
"""Append S31 SPECIFY/PLAN design-process records via the single ledger owner."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / ".csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/设计过程.py"
LEDGER = ROOT / ".csiv/设计过程.jsonl"
TASK = "S31-AGENT-BOUNDARY-HARDENING"

RECORDS = [
    {
        "phase": "SPECIFY",
        "decision": (
            "S31 选择 Agent 交付边界加固：MCP tools/call 按 inputSchema 做结构校验，prompts/get 严格校验参数，"
            "resources/read 拒绝 query/fragment/params、百分号转义与非规范路径，RAG 配置与索引载荷显式校验，"
            "并把负向证明从 9 类扩展到 15 类；不改变默认检索与合法请求行为。"
        ),
        "alternatives": (
            "A：仅扩展负向测试不改实现；弃因：只能暴露边界缺口，不能修复真实缺陷。"
            "B：引入第三方 MCP/RAG 校验依赖；弃因：违反 Agent 纯 Python 标准库与离线约束。"
            "C：转做 S25 地理函数面或 C++ 后端；弃因：S30 收口候选明确列出负向边界扩展，且 Agent 交付主线优先。"
        ),
        "evidence": (
            "git rev-parse --short HEAD -> 1f756cd；CSIV sync_publish --mode auto -> up-to-date-unverified(1.50.1)；"
            "doctor.sh -> DOCTOR PASS；成熟度.py . -> M1 gate_fit=有效；"
            "docs/s30-agent-rag-embedding-plugin-report.md §5 后续候选包含负向测试扩展。"
        ),
        "revisit_if": (
            "若后续 MCP 协议升级要求资源 URI 支持 query 参数，或 RAG 索引格式扩展字段，则重审边界规则并补充兼容用例。"
        ),
    },
    {
        "phase": "PLAN",
        "decision": (
            "采用标准库内联校验：server.py 用 _validate_tool_arguments/_validate_prompt_arguments/_strict_resource_path "
            "统一边界；rag.py 用 validate_rag_config/validate_index_payload 在 load_config、KnowledgeIndex.__init__ 与 from_payload 入口校验；"
            "MCP 版本升 1.5.0，CI 仅切 S31 审计脚本，保持 12 job 定义/13 运行 job。"
        ),
        "alternatives": (
            "A：在每个 handler 内各自补校验；弃因：重复实现且与 inputSchema 声明漂移，无法统一覆盖未知字段/类型。"
            "B：引入 jsonschema 库自动校验；弃因：新增第三方依赖，CI 与离线环境不满足零依赖约束。"
            "C：修改 RAG 索引版本或默认配置；弃因：本次只做结构与边界校验，不改变默认行为与索引版本 2。"
        ),
        "evidence": (
            "agent/mcp/server.py TOOLS[*].inputSchema 已声明 additionalProperties=false 与类型/范围，但 call_tool 未统一校验；"
            "prompts/get 仅检查 arguments 为 dict；resources/read 使用 urlparse 后忽略 query/fragment；"
            "agent/rag/rag.py load_config 未校验 chunk/bm25/sources，from_payload 直接 Chunk(**item)。"
        ),
        "revisit_if": (
            "若 schema 关键字扩展到 allOf/pattern 等需要通用校验器，或索引 chunk 字段需要兼容旧版本，则评估抽出共享校验模块并补兼容窗口。"
        ),
    },
]


def cleanup_accidental_record() -> None:
    """Remove the accidental quoting-test record created during this S31 session."""
    if not LEDGER.is_file():
        return
    kept = []
    removed = 0
    for line in LEDGER.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            kept.append(line)
            continue
        if (
            rec.get("task_id") == TASK
            and rec.get("phase") == "SPECIFY"
            and rec.get("decision") == "测试决策"
        ):
            removed += 1
            continue
        kept.append(line)
    if removed:
        tmp = LEDGER.with_suffix(".jsonl.tmp")
        tmp.write_text("\n".join(kept) + "\n", encoding="utf-8", newline="\n")
        tmp.replace(LEDGER)
        print(f"removed accidental test records: {removed}")


def main() -> int:
    cleanup_accidental_record()
    for rec in RECORDS:
        cmd = [
            "python3", str(SKILL), str(ROOT), "--add", "--task-id", TASK,
            "--phase", rec["phase"], "--decision", rec["decision"],
            "--alternatives", rec["alternatives"], "--evidence", rec["evidence"],
            "--revisit-if", rec["revisit_if"],
        ]
        proc = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)
        print(rec["phase"], "rc=", proc.returncode)
        print(proc.stdout.strip())
        if proc.stderr.strip():
            print(proc.stderr.strip(), file=sys.stderr)
        if proc.returncode != 0:
            return proc.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())