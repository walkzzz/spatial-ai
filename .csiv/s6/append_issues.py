"""Append S6 process issues to the CSIV issue ledger."""

import datetime
import json
import pathlib

ROOT = pathlib.Path("D:/forWorkbuddy/spatial-ai")
ISSUES = [
    {
        "severity": "major",
        "stage": "VERIFY",
        "target": "project",
        "summary": "首版 BeaconVLAPolicy 仅按红色信标扇区评分，绕障失败（价值判据 2/4，未超基线）",
        "detail": (
            "现象: example_vln_sim 视觉策略 episode=1/2 collision，success_rate=0.5 与仅位置基线持平，"
            "vln_value_criterion_visual_policy_beats_position_only 失败。\n"
            "根因: 3x3 扇区评分中信标吸引压过墙体排斥，且未把像素映射为局部占用格，策略直撞墙。\n"
            "处置: analyse_image 改为 5x5 相对占用格统计，决策加不可通行门控 + 2 步前瞻 + 历史动作惩罚；"
            "复验 4/4=1.00 vs 0.50，value_gap=0.5。"
        ),
        "fix_hint": "视觉导航策略须同时消费墙体占用、目标方向与历史动作，禁止仅按目标方向贪心；价值判据测试必须覆盖绕障任务。",
    },
    {
        "severity": "minor",
        "stage": "GREEN",
        "target": "project",
        "summary": "新增双重载派生类漏写 using 导致 -Woverloaded-virtual；测试误把 Status 当 StatusOr 访问 .status()",
        "detail": (
            "现象: /WX 编译报 PositionOnlyBaseline::next_waypoint 隐藏 observation 重载；"
            "测试对 validate_navigation_observation(Status) 调用 .status().code()。\n"
            "处置: PositionOnlyBaseline 加 using NavigationPolicy::next_waypoint; 测试改为 .code()"
            "（保留 StatusOr 的 .status().code() 两处）。"
        ),
        "fix_hint": "凡覆写 NavigationPolicy 单个重载的派生类一律声明 using NavigationPolicy::next_waypoint; 区分 Status 与 StatusOr 的返回值访问。",
    },
    {
        "severity": "major",
        "stage": "VERIFY",
        "target": "project",
        "summary": "CI 复发：continue-on-error 不抑制 macOS 平台级 cancelled，run 51338338236 判 failure",
        "detail": (
            "现象: 文档提交 5994844 的 CI run 51338338236 9/10 success，"
            "macos-latest 排队 15m2s 后被平台 cancelled，整条 run failure。\n"
            "处置: 提交 8b4cc53 将 macOS 移出主 ci.yml 矩阵、新建 .github/workflows/macos.yml（手动+每周）；"
            "随后 51355532122 与 51356023862 连续两次 9/9 success。"
        ),
        "fix_hint": "外部 runner 平台级取消不受 continue-on-error 抑制；须做触发面隔离，并以连续两次真实 push 的 run 结论作为闭环证据。",
    },
]


def main() -> None:
    ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for target in [ROOT / ".csiv/issues.jsonl", ROOT / ".csiv/s6/retro/issues.jsonl"]:
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("a", encoding="utf-8", newline="\n") as f:
            for issue in ISSUES:
                row = dict(issue)
                row["at"] = ts
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        print("appended", len(ISSUES), "to", target)


if __name__ == "__main__":
    main()
