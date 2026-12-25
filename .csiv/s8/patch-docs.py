# -*- coding: utf-8 -*-
"""S8 documentation patches (exact string replacements with assertions)."""
import pathlib

ROOT = pathlib.Path(r"D:\forWorkbuddy\spatial-ai")


def patch(rel, pairs):
    p = ROOT / rel
    text = p.read_text(encoding="utf-8")
    for old, new in pairs:
        if old not in text:
            raise SystemExit(f"PATCH MISS in {rel}: {old[:60]!r}")
        text = text.replace(old, new, 1)
    p.write_text(text, encoding="utf-8", newline="\n")
    print("patched", rel, len(pairs))


patch("docs/testing-system.md", [
    (
        "- **阻断态**：阈值连续两周稳定达标后，把 `quality_gates.json` 的 `enforce` 置为 `true`，\n"
        "  脚本对越界项返回非零退出码，`ci.yml` 随即拦截。",
        "- **阻断态（2026-12-25 起默认，D10）**：`quality_gates.json` 的 `enforce=true`，但只有 `enforce_gates`\n"
        "  列出的门阻断——当前为 `min_pass_rate` 与 `min_health`（所有构建/CI 作业恒有实测值）；\n"
        "  被强制门失败且无有效豁免 → 退出码 2 拦截；旧配置缺 `enforce_gates` 键时保持「全门阻断」语义。\n"
        "- **豁免台账**：未强制的门（`min_diff_coverage`、`max_escape_rate`、`max_feedback_minutes`、\n"
        "  `max_flaky_rate`）在 `scripts/gate_exemptions.json` 逐条登记 `gate / owner / expires / reason`；\n"
        "  有效期内只保留告警，过期后不再保护（fail-safe：日期非法按过期处理），并在报告 `expired_exemptions` 列出。",
    ),
    (
        '  "min_health": 0.18,\n  "enforce": false\n}',
        '  "min_health": 0.18,\n  "enforce": true,\n  "enforce_gates": ["min_pass_rate", "min_health"]\n}',
    ),
    (
        "豁免必须有负责人与到期日；无豁免审计的「临时放行」会让门禁在一次次破例中失效。",
        "豁免必须有负责人与到期日；无豁免审计的「临时放行」会让门禁在一次次破例中失效。\n"
        "当前豁免全表与到期复盘安排见 `docs/s8-dual-loop-audit.md` §5。",
    ),
    ("| 2 分层经济 | 51 项单测构成塔基", "| 2 分层经济 | 96 项单测构成塔基"),
    ("| 结构倒挂 | E2E 脆弱、单测稀少 | 维持 51 项单测塔基", "| 结构倒挂 | E2E 脆弱、单测稀少 | 维持 96 项单测塔基"),
    (
        "| M3 度量型 | 覆盖率/通过率可见，CI 有基础门禁 | **当前位置**：51 项测试 + 覆盖率度量 + CI + 告警态门禁 |\n"
        "| M4 闭环型 | 双环运转，逃逸率驱动改进 | 目标：打通缺陷系统数据注入，启用阻断态门禁 |",
        "| M3 度量型 | 覆盖率/通过率可见，CI 有基础门禁 | 已跨越（S1–S7 期） |\n"
        "| M3+ | 阻断态门禁启用（p/H 两门），豁免台账可审计 | **当前位置（S8，2026-12-25）**：96 项测试、`enforce=true` 分级阻断、`gate_exemptions.json` |\n"
        "| M4 闭环型 | 双环运转，逃逸率驱动改进 | 目标：把逃逸率/覆盖率等缺陷系统数据接入门禁作业，晋升剩余四门 |",
    ),
    (
        "跃迁条件：先补齐 `d/e/τ` 的自动采集与 RCA 流程，把 `e` 接入阈值动态调整，再进入 M4。",
        "跃迁条件：先补齐 `d/e/τ` 的自动采集与 RCA 流程，把 `e` 接入阈值动态调整，再进入 M4（S8 审计已把逃逸率数据源列为门禁豁免与 Phase 4 候选）。",
    ),
    (
        "  --build-dir build-cov \\\n  --output quality-report.json \\\n  --defects 3 --escaped 1 --mttr 9 --feedback-min 8 --flaky 0.012",
        "  --gcov-dir build-cov \\\n  --output quality-report.json \\\n  --defects 3 --escaped 1 --mttr 9 --feedback-min 8 --flaky 0.012\n\n"
        "# 门禁判定：默认读取 gates 同目录 gate_exemptions.json；--today 可复现到期判定\n"
        "# （仅 enforce_gates 列出的门失败时退出码 2，其余告警退出码 0）\n"
        "python3 scripts/quality_metrics.py --junit build/ctest-junit.xml \\\n"
        "  --gates scripts/quality_gates.json --today 2026-12-25\n\n"
        "# 价值兑现率看板（校验 evidence 存在性并重生成 docs/value-dashboard.md）\n"
        "python3 scripts/value_dashboard.py --check\n"
        "python3 scripts/value_dashboard.py",
    ),
])