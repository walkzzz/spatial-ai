#!/usr/bin/env python3
"""S29 设计过程台账追加脚本（RELEASE/RETRO）。"""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / ".csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/设计过程.py"
TASK = "S29-AGENT-BENCHMARK-SUMMARY"

ENTRIES = [
    (
        "RELEASE",
        "S29 按显式路径提交 2c8daf5 并推送 main；远程 CI run 52111107129（head 2c8daf5，attempt 1）13/13 jobs success，agent-delivery 作业独立通过（RAG 52/1071/20577、BENCHMARK SUMMARY CHECK OK、交付 15 项、benchmark 5 项、RAG 11 项、S29 DOC AUDIT OK checks=223），format 仅 clang-format；后续记录提交触发第二绿并回填 ci-two-green；不 bump 项目版本、不提升 ISpatialIndex。",
        "A：只本地验证不推送（缺真实 CI 证据，弃）；B：git add -A（仓库历史未跟踪存档多，会误提交，弃，显式路径）；C：把 benchmark 检查并入 format 作业（归因混杂，弃，保留独立 agent-delivery）；D：为缩短 CI 跳过 C++/PostGIS 矩阵（削弱验证，弃）。",
        "git rev-parse HEAD -> 2c8daf582f05425aa2aa485b09327e04c423e6bd；gh run view 52111107129 -> completed success attempt=1 jobs=13/13；.csiv/s29/evidence/ci-run-52111107129.json、ci-run-52111107129-agent-delivery.log 含 S29 DOC AUDIT OK/Ran 15 tests/Ran 5 tests/Ran 11 tests/RAG INDEX CHECK OK/BENCHMARK SUMMARY CHECK OK suites=4 sources=4；format log 仅 clang-format。",
        "若后续调整 CI matrix、作业依赖或 Agent 检查命令，重新核对 12 定义/13 运行 job 与两绿证据口径并更新 .csiv/s29/evidence/。",
    ),
    (
        "RETRO",
        "复盘 S29：交付机器可读 benchmark summary 与 MCP 1.3.0 只读工具/资源，benchmark 5 项、交付 15 项、RAG 11 项、负向证明 7 类在 Windows/WSL/CI 均通过；2 项 minor 问题（CSIV auto/check 状态差异按规则不重发同号并留证；doc_audit 死分支与报告占位清理）strict 关闭，累计 123/123 closed、blocking=false；未采集度量保持 insufficient-data，自我迭代仅提案。",
        "A：只记对话不写 issues.jsonl（无法审计，弃）；B：未采集度量填 0 或估计值（违背 A1，弃）；C：自动应用自我迭代提案（未经评估，弃，仅生成提案）；D：忽略 doc_audit 初跑问题直接改断言放行（会让判据变弱，弃，按实际实现清理并保留负向证明）。",
        "python3 scripts/设计过程.py . --check -> rc=0（50 条，S29 7 条）；事后复盘 -> issues=0 total_all=123 closed=123 blocking=false，.csiv/复盘报告-S29-AGENT-BENCHMARK-SUMMARY-75afa3ce.md；度量.py --input .csiv/s29/observation.json --write -> insufficient-data rc=3（未填 0，loopValue.rate=0.5447）；自我迭代.py -> 仅提案；issues strict 关闭。",
        "若后续采集到 MCP 工具调用量/检索命中率/diff coverage/escape rate/flaky rate 等真实度量，更新 observation.json 后重跑复盘与度量；若证据日志更新，刷新 benchmark-summary 与 SHA-256。",
    ),
]


def main() -> int:
    for phase, decision, alternatives, evidence, revisit in ENTRIES:
        cmd = [
            sys.executable, str(SCRIPT), str(ROOT), "--add",
            "--task-id", TASK, "--phase", phase, "--decision", decision,
            "--alternatives", alternatives, "--evidence", evidence,
            "--revisit-if", revisit, "--by", "agent",
        ]
        r = subprocess.run(cmd, text=True, capture_output=True)
        if r.returncode != 0:
            sys.stderr.write(r.stdout + r.stderr)
            return r.returncode
        print(f"{phase}: rc=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())