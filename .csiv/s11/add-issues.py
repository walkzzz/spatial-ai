# -*- coding: utf-8 -*-
"""S11: record process/implementation issues found during GREEN/VERIFY."""
import json
from pathlib import Path

root = Path(r"D:\forWorkbuddy\spatial-ai")
issues = root / ".csiv" / "issues.jsonl"
entries = [
    {
        "severity": "minor",
        "stage": "GREEN",
        "summary": "render_grid_observation 空花括号实参在单目标 Vec2 与多色 vector 重载间二义，测试编译失败",
        "detail": (
            "tests/test_embodied.cpp 调用 render_grid_observation(grid, agent, {}, 16, 16, 3) 时 GCC 报 "
            "call of overloaded 'render_grid_observation(..., <brace-enclosed initializer list>, ...)' is ambiguous；"
            "根因：新增 vector<VLNLandmark> 重载后，{} 同时可转换为 Vec2 与 vector。"
            "处置：用例改为显式 std::vector<VLNLandmark>{}；重载文档说明空地标列表用显式类型。"
        ),
        "target": "project",
        "fix_hint": "同时存在 Vec2 与 vector<VLNLandmark> 重载时，空列表实参必须显式写 std::vector<VLNLandmark>{}。",
        "at": "2026-12-25T11:05:00Z",
    },
    {
        "severity": "minor",
        "stage": "GREEN",
        "summary": "beacon_waypoint 定义早于 move_token_count 导致零依赖 /WX 构建报未声明与未使用函数",
        "detail": (
            "首次 GREEN 构建报 vla.cpp:145 'move_token_count' was not declared in this scope 与 "
            "defined but not used [-Werror=unused-function]。根因：把共用打分 helper 插到 move_token_count 定义之前。"
            "处置：将 move_token_count/move_token 前移到 beacon_waypoint 之前；重新构建 rc=0，118/118 全绿。"
        ),
        "target": "project",
        "fix_hint": "抽取 helper 到匿名命名空间时按调用顺序排列定义，或先声明后定义，避免 /WX unused-function 失败。",
        "at": "2026-12-25T11:10:00Z",
    },
    {
        "severity": "nit",
        "stage": "VERIFY",
        "summary": "临时脚本 value-check.sh 末尾 grep 模式未匹配生成的看板表头，导致脚本 rc=1 而 check 实为 rc=0",
        "detail": (
            "value_dashboard.py 生成成功后 value_dashboard.py --check rc=0（VALUE-DASHBOARD CHECK OK），"
            "但脚本最后 grep -E 'seams=|l1_plus|value_realization_rate' docs/value-dashboard.md 无命中返回 1。"
            "处置：verify.sh 直接采集 --check rc 与输出；value-check.sh 改为匹配看板中文指标行。"
        ),
        "target": "project",
        "fix_hint": "脚本结论以工具真实退出码为准，装饰性 grep 不应决定脚本退出码。",
        "at": "2026-12-25T11:25:00Z",
    },
]
with issues.open("a", encoding="utf-8", newline="\n") as f:
    for entry in entries:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
print("appended", len(entries), "issues, total lines:", sum(1 for _ in issues.open(encoding="utf-8")))