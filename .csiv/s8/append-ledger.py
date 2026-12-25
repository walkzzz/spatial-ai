# -*- coding: utf-8 -*-
"""Append the S8 supplement to .csiv/问题处置台账.md."""
import pathlib

p = pathlib.Path(r"D:\forWorkbuddy\spatial-ai\.csiv\问题处置台账.md")
text = p.read_text(encoding="utf-8")
marker = "## S8 增补 — `S8-DUAL-LOOP-AUDIT`（2026-12-25，CSIV 1.4.18）"
assert marker not in text
text = text.rstrip() + "\n" + """
---

## S8 增补 — `S8-DUAL-LOOP-AUDIT`（2026-12-25，CSIV 1.4.18）

- 新增过程问题 5 条（minor 3 / nit 2）；jsonl 累计 **43 条**，经 `关闭问题.py` 全部关闭（major 16 / minor 18 / nit 9），
  复跑 `事后复盘.py` 得 `issues: 0 / closed: 43 / blocking: false`（rc=0）。证据：`.csiv/s8/`（规格卡/任务卡/验证矩阵/evidence/retro/执行报告）。

| 编号 | 严重度 | 问题 | 处置 | 状态 |
|---|---|---|---|---|
| ISS-issuesjsonl-9bb8dbca | minor | `docs/testing-system.md` 三处活文档漂移：§9 `--build-dir` 为不存在参数、§1.1/§7 仍写 51 项测试、§4.1 门禁 schema 过时 | 改为 `--gcov-dir`、96 项、分级 `enforce_gates` schema、§7 M3+ 行；`verify.sh` 固化 doc-audit 三查并全命中 | **已修复并关闭** |
| ISS-issuesjsonl-2db6af08 | minor | `value-ledger.json` 证据路径写成 `examples/example_vln_sim.cpp`（实际 `examples/vln_sim.cpp`），看板校验 rc=1 | 修正路径后 `--check` rc=0（覆盖率 40%、兑现率 40%、登记率 100%），保留缺证据负例 rc=1 | **已修复并关闭** |
| ISS-issuesjsonl-7a642464 | minor | PowerShell 内联 bash：`$EV` 被展开为空、`&&` 不支持、嵌套引号截断 | 门禁/看板/verify 全部落盘 `.csiv/s8/*.sh` 经 `tr -d '\\r' \\| bash` 执行；文本替换用 `.py` 补丁脚本 | **已规避并关闭** |
| ISS-issuesjsonl-d16e0a02 | nit | Edit 工具对 `docs/testing-system.md` 多行中文替换连续报 `Native execution failed` | 改用 UTF-8 Python 补丁脚本（带命中断言），3 个补丁成功；工具侧待修 | **已规避并关闭** |
| ISS-issuesjsonl-878568a6 | nit | `verify.sh` doc-audit 块末尾 `grep -c` 零命中返回 1 污染 `doc_audit` 摘要 | 末尾补 `\\|\\| true` 与 `true`；重跑 `doc_audit=0`，其余项全 0 | **已修复并关闭** |

### 自我迭代与收敛判定

- `自我迭代.py`（不带 `--apply`）产生 **20 条**提案，仅生成未应用。
- **Θ 修订生效**：`quality_gates.json` `enforce=false→true` + `enforce_gates=["min_pass_rate","min_health"]` + `gate_exemptions.json` 豁免台账（D10）；
  `--self-test` 5 组新断言 RED（TypeError）→ GREEN rc=0；CLI 正/负/豁免/过期/兼容五例退出码 0/2/0/2/2 符合预期。
- **验证 VM-801..814 全过**：`verify-summary.txt` 全 0（含期望的 2/0/0/2/2 与负例 1）；C++ 零改动 `96 test(s), 0 failure(s)`（ci+asan）；
  `H=1.0 verdict=pass mode=enforce`、格式 0 违规、`value_gap=0.5 criterion=ok` 不回退；fix 提交 `de0d8aa`。
- **审计结论**：双环成熟度 L3；接缝能力 2/5 ≥L1、0/5 达 L2、价值兑现率 40% → Phase 3 未退出，缺口 G1–G5 转 Phase 4 backlog。
"""
p.write_text(text, encoding="utf-8", newline="\n")
print("台账 appended; lines:", len(text.splitlines()))