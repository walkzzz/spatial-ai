# -*- coding: utf-8 -*-
"""Append S8 process issues to .csiv/issues.jsonl."""
import json
import pathlib

path = pathlib.Path(r"D:\forWorkbuddy\spatial-ai\.csiv\issues.jsonl")
entries = [
    {
        "severity": "minor",
        "stage": "DISCOVER",
        "summary": "docs/testing-system.md 存在三处活文档漂移：§9 示例 --build-dir 为不存在参数、§1.1/§7 仍写 51 项测试、§4.1 门禁 schema 过时",
        "detail": "audit grep：--build-dir 在 quality_metrics.py argparse 中不存在（实际为 --gcov-dir）；51 项测试早于 S7（96 项）；§4.1 仍写 enforce=false 与单级门禁。S8 已修正为 --gcov-dir、96 项、分级 enforce_gates schema，并同步 §7 成熟度行（M3→M3+）。",
        "target": "project",
        "fix_hint": "审计类冲刺必须对活文档做参数/计数/配置 schema 三查；把 doc-audit grep 固化进 verify 脚本。",
        "at": "2026-12-25T02:40:00Z",
    },
    {
        "severity": "minor",
        "stage": "VERIFY",
        "summary": "value-ledger.json 初版证据路径写成 examples/example_vln_sim.cpp（实际为 examples/vln_sim.cpp），被 value_dashboard --check 判失败",
        "detail": "python3 scripts/value_dashboard.py 退出 1：ERROR seams[4] (NavigationPolicy): evidence missing on disk: examples/example_vln_sim.cpp。改为 examples/vln_sim.cpp 后 rc=0，seams=5 l1_plus=2 l2_plus=0 seam_coverage=0.40 value_realization_rate=0.40 criterion_registration_rate=1.00。",
        "target": "project",
        "fix_hint": "证据路径必须由存在性校验脚本检查（已实现并保留负例：缺文件 rc=1）。",
        "at": "2026-12-25T02:45:00Z",
    },
    {
        "severity": "minor",
        "stage": "VERIFY",
        "summary": "PowerShell 宿主内联 bash 命令被破坏：`&&` 不支持、`$EV` 被 PowerShell 展开为空、嵌套引号被截断，导致首次门禁场景脚本写到 /self-test.log",
        "detail": "内联 `-lc \"... EV=.csiv/s8/evidence ... $EV/self-test.log\"` 中 $EV 在 PowerShell 层被展开为空，bash 报 /self-test.log: Permission denied；且 PowerShell 5.1 不接受 &&。处置：门禁/看板/verify 全部改写为仓库内 .sh 落盘脚本，用 `tr -d '\\r' < script | bash` 执行；复杂文本替换改为 .py 补丁脚本。",
        "target": "project",
        "fix_hint": "沿用既有纪律：不在 PowerShell 里内联多行 bash；脚本一律落盘再经 tr -d '\\r' | bash。",
        "at": "2026-12-25T02:50:00Z",
    },
    {
        "severity": "nit",
        "stage": "TASK",
        "summary": "Edit 工具对 docs/testing-system.md 的多行中文替换连续报 Native execution failed，单行替换正常",
        "detail": "同一文件单行 Edit 成功（51→96、告警态行），随后 3 次多行 old_string 替换返回 Native execution failed（非匹配失败提示）；改用 Write 写 UTF-8 补丁脚本 .csiv/s8/patch-docs.py 做精确替换并断言命中，3 个补丁脚本全部成功。",
        "target": "skill",
        "fix_hint": "多行中文文档改动优先用落盘 Python 补丁脚本（带命中断言），避免工具层不稳定。",
        "at": "2026-12-25T02:55:00Z",
    },
    {
        "severity": "nit",
        "stage": "VERIFY",
        "summary": "verify.sh doc-audit 块末尾 grep -c 零命中返回 1 并把 doc_audit 摘要写成 1（内容实际全部符合）",
        "detail": "grep -c '51 项' docs/testing-system.md 输出 0 但退出码 1，作为块最后一条命令决定 RC_DOC=1。修复：该行加 `|| true` 并在块尾加 `true`；重跑 verify.sh 后 doc_audit=0，其余项仍全 0。",
        "target": "project",
        "fix_hint": "审计类 grep 检查用 `|| true` 或 `grep ... ; rc=$?` 显式记录期望命中数而非把 grep 退出码当块退出码。",
        "at": "2026-12-25T03:00:00Z",
    },
]
with path.open("a", encoding="utf-8", newline="\n") as f:
    for e in entries:
        f.write(json.dumps(e, ensure_ascii=False) + "\n")
print("appended", len(entries), "lines; total =", len(path.read_text(encoding="utf-8").splitlines()))