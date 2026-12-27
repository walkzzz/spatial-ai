#!/usr/bin/env python3
"""S29 设计过程台账追加脚本（SPECIFY/PLAN/RED/GREEN/VERIFY）。"""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / ".csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/设计过程.py"
TASK = "S29-AGENT-BENCHMARK-SUMMARY"

ENTRIES = [
    (
        "SPECIFY",
        "按 S28 收口候选启动 S29-AGENT-BENCHMARK-SUMMARY（M 档，基线 bfca4f2，2026-12-27）：将 S14/S15/S25 已提交公开基准证据日志汇总为机器可读 agent/benchmark-summary.json，登记 S29-R1..R7、T1–T7、VM-2901..2909；只读汇总，不改 C++/基准结果、不扩大能力宣称、不 bump 项目版本。",
        "A：直接手写 JSON（无法从日志重放、易漂移，弃）；B：让 MCP 运行时解析日志代替落盘汇总（每次调用慢且资源不可静态审计，弃）；C：新增第三方解析依赖或数据库（违背零依赖/离线原则，弃）；D：改写 S14/S15/S25 历史日志格式（历史证据不可改写，弃）。",
        ".csiv/s29/规格卡.md、任务卡.md、验证矩阵.md；python3 .csiv/s29/doc_audit.py -> S29 DOC AUDIT OK checks=223 jobs=12 runtime_jobs=13；.csiv/s29/evidence/doc-audit.log。",
        "若 S14/S15/S25 证据日志更新或新增公开基准来源，必须更新 SOURCES/SHA-256 并重跑 benchmark 测试与 doc_audit。",
    ),
    (
        "PLAN",
        "实现纯标准库 agent/benchmark_summary.py（复用 rag.py compare_payloads 做点路径 diff），CLI build/check 生成与核对 agent/benchmark-summary.json；MCP 1.3.0 增第 12 工具 get_benchmark_summary 与 spatialai://benchmarks/summary.json（资源条目 17）；manifest 同步 1.3.0/S29/12 tools/10 resource patterns；CI agent-delivery 增 check/5 tests/S29 audit，保持 12 定义/13 运行 job。",
        "A：在 MCP 中重复实现解析逻辑（第二份判据必漂，弃）；B：JSON 仅放 docs 不作 MCP 资源（无法结构化读取，弃）；C：新增第 13 个 CI 运行 job（成本与矩阵口径变化，弃，复用 agent-delivery）；D：引入 pytest/PyYAML 依赖（违背纯标准库与离线，弃）。",
        "python3 agent/benchmark_summary.py build -> benchmark summary written: agent/benchmark-summary.json suites=4 sources=4；python3 .csiv/s29/doc_audit.py -> S29 DOC AUDIT OK checks=223 jobs=12 runtime_jobs=13；.csiv/s29/evidence/benchmark-build.log、doc-audit.log。",
        "若统一日志解析框架、MCP 工具数或 CI 作业矩阵变化，需重评单一持有者与 12 定义/13 运行 job 口径。",
    ),
    (
        "RED",
        "先写失败测试并观察到因目标行为缺失失败：新增 agent/tests/test_benchmark_summary.py 5 项，test_agent_delivery.py 新增 test_mcp_benchmark_summary_tool_and_resource（总 15 项）；RED 时 benchmark 测试报 ModuleNotFoundError: benchmark_summary，交付测试报 11 != 12；红灯期间未修改生产代码。",
        "A：先写实现再补测试（失去 TDD 红灯证据，弃）；B：只测 CLI 端到端不测解析字段（无法钉住 4 suite 数值/criteria/来源 SHA-256，弃）；C：把旧断言跳过或放宽（改需求，弃）；D：只测 Windows 不测 WSL（路径/编码差异漏检，弃）。",
        ".csiv/s29/evidence/red-benchmark-tests.log -> ModuleNotFoundError: No module named 'benchmark_summary'；.csiv/s29/evidence/red-agent-delivery.log -> 11 != 12。",
        "若日志源路径、suite 结构或 MCP 工具数变化，先更新失败测试再改实现。",
    ),
    (
        "GREEN",
        "实现 4 个证据解析器与 build/check/CLI，生成 4 suite 汇总（GeoNames 135233、OurAirports 86611 与速度/构建/池指标、4 来源 SHA-256）；MCP 1.3.0 增 get_benchmark_summary 与 benchmarks 资源，manifest/CI/文档/KB/Skills 同步；benchmark 5/5、交付 15/15、RAG 11/11 通过；修正 rstar 解析遇 postgis_dsn= 即 break 防 criteria 串染，CLI 失败信息统一 stdout 对齐测试契约。",
        "A：允许 postgis 证据尾部 criteria 混入 rstar suite（解析污染，弃，遇 postgis_dsn= break）；B：失败信息写 stderr 与测试契约不一致（弃，统一 stdout）；C：手改 JSON 补数值（不可重放，弃）；D：只更新 README 不更新 KB/Skills/RAG（doc_audit 与新鲜度失败，弃）。",
        "python3 agent/benchmark_summary.py check -> BENCHMARK SUMMARY CHECK OK suites=4 sources=4；test_benchmark_summary.py -> Ran 5 tests OK；test_agent_delivery.py -> Ran 15 tests OK；test_rag.py -> Ran 11 tests OK；.csiv/s29/evidence/benchmark-tests-wsl.log、agent-delivery-wsl.log、rag-tests-wsl.log。",
        "若任一来源日志变化或 JSON schema 升级，重跑 build/check/测试并更新 doc_audit。",
    ),
    (
        "VERIFY",
        "独立验证 Windows/WSL 双环境：benchmark 5/5、交付 15/15、RAG 11/11；7 类负向证明均点名失败；doc_audit 223 项、CI 12 定义/13 运行 job；RAG 索引 52 sources/1071 chunks/20577 vocab；C++ 基线 159 tests/ctest 1/1；verify.sh 输出 VERIFY_S29_OVERALL=0；清理 doc_audit 死分支并修正报告 checks=223，两项 minor 问题 strict 关闭。",
        "A：只跑单元测试不跑负向证明（无法确认坏项被点名，弃）；B：只跑 Windows 不跑 WSL/CI 基线（路径/环境差异，弃）；C：不跑 C++ 基线（缺未回归证据，弃）；D：度量缺项填 0 或估计值（违背 A1，弃，保持 insufficient-data）。",
        ".csiv/s29/evidence/verify.log -> VERIFY_S29_OVERALL=0；negative-proof.log -> 7/7 PASS NEGATIVE_PROOF_OVERALL=0；doc-audit.log -> S29 DOC AUDIT OK checks=223 jobs=12 runtime_jobs=13；cpp-baseline-ctest.log -> 159 test(s), 0 failure(s)；rag-check.log -> RAG INDEX CHECK OK sources=52 chunks=1071 vocabulary=20577。",
        "若后续修改测试夹具、资源白名单、负向证明或文档审计断言，必须重跑 VM-2901..2909 并刷新 .csiv/s29/evidence/。",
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