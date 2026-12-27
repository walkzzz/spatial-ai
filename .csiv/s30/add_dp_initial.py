#!/usr/bin/env python3
"""Append S30 SPECIFY/PLAN design-process records via the single ledger owner."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / ".csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/设计过程.py"
TASK = "S30-AGENT-RAG-EMBEDDING-PLUGIN"

RECORDS = [
    {
        "phase": "SPECIFY",
        "decision": (
            "S30 选择 S29 后续候选首项：为离线 RAG 增加可配置嵌入后端插件接缝，"
            "内置零依赖确定性 hashed_ngram 特征哈希后端，默认 disabled/none 保持纯 BM25 行为不变。"
        ),
        "alternatives": (
            "A：直接改默认检索为混合向量并内置学习型 embedding；弃因：需第三方模型/网络，违反离线零依赖且无法在本仓库可复现验证。"
            "B：只补负向测试不新增检索能力；弃因：不能兑现「RAG 可选 embedding 后端插件」候选且能力增量不足。"
            "C：转做 S25 完整 geography 函数面；弃因：范围大且与当前 Agent 交付主线及 S29 候选首项不一致。"
        ),
        "evidence": (
            "git ls-remote origin refs/heads/main -> 51fbce2adc7e406c6e62fc953fe3cd8500b780d5；"
            "CSIV sync_publish --mode check -> status=up-to-date；doctor.sh -> DOCTOR PASS；"
            "成熟度.py -> M1 gate_fit=有效；S29 报告 §4 后续候选首项为 RAG 可选 embedding 后端插件（默认仍离线零依赖）。"
        ),
        "revisit_if": (
            "若引入真实可离线运行的神经/向量模型或需要改变默认 BM25 排序语义，应新建 ADR 重新评估依赖、索引格式与基准判据。"
        ),
    },
    {
        "phase": "PLAN",
        "decision": (
            "采用「核心 KnowledgeIndex 持有可选后端 + agent/rag/embeddings/ 内置插件模块 + config.json embedding 块」方案："
            "默认 enabled=false/backend=none；启用时 score=bm25 + weight*cosine*10*chunk.weight，纯嵌入候选需 >= min_similarity；"
            "INDEX_VERSION=2 以把 embedding 配置纳入索引新鲜度比较。"
        ),
        "alternatives": (
            "A：在索引 JSON 中预存每个 chunk 向量；弃因：显著膨胀 index.json 且增加漂移面，1073 chunks 规模下实时稀疏向量计算足够。"
            "B：仅增加 MCP 层可选参数而不改 config/index；弃因：MCP 与 CLI/离线索引行为会分叉，且无法被 rag.py check 发现配置漂移。"
            "C：默认开启 hashed_ngram 混合打分；弃因：会改变 S29 已锁定默认排序/分数，违背默认零回归约束。"
        ),
        "evidence": (
            "agent/rag/rag.py KnowledgeIndex.__init__/search；agent/rag/config.json 当前无 embedding 块；agent/rag/index.json 当前 version=1/stats sources=52 chunks=1073；"
            "S29 RAG 测试 11/11 与交付测试 15/15 基线。"
        ),
        "revisit_if": (
            "若开启 embedding 后查询延迟不可接受、索引配置漂移频繁，或需要跨语种语义召回，应评估预计算向量、索引版本 3 与真实嵌入后端。"
        ),
    },
]


def main() -> int:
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