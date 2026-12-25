# -*- coding: utf-8 -*-
"""S8 documentation patches, part 2: sprints / CHANGELOG / README."""
import pathlib

ROOT = pathlib.Path(r"D:\forWorkbuddy\spatial-ai")


def patch(rel, pairs):
    p = ROOT / rel
    text = p.read_text(encoding="utf-8")
    for old, new in pairs:
        if old not in text:
            raise SystemExit(f"PATCH MISS in {rel}: {old[:70]!r}")
        text = text.replace(old, new, 1)
    p.write_text(text, encoding="utf-8", newline="\n")
    print("patched", rel, len(pairs))


patch("docs/sprints.md", [
    (
        "### S8 — 双环闭环审计与 L3 达标（2 周，Phase 3 收尾）\n"
        "- **目标**：五接缝 ≥L1、≥2 个达 L2；成熟度三问可答；慢环回流机制可运行。\n"
        "- **DoR**：S1–S7 完成。\n"
        "- **任务**：成熟度三问自评文档；价值兑现率看板；门禁豁免台账；threshold 整定\n"
        "  （把稳定的 warn 门槛切到 enforce）；roadmap 淘汰/归档评审。\n"
        "- **DoD**：三问有具体答案；≥1 个 Θ 因复盘被真实修改并验证生效；L3 达标。\n"
        "- **Θ 修订**：quality_gates.json 的 enforce 由 false→true（若连续两周稳定达标）。",
        "### S8 — 双环闭环审计与 L3 达标（2 周，Phase 3 收尾）✅ 退出（审计）\n"
        "- **目标**：五接缝 ≥L1、≥2 个达 L2；成熟度三问可答；慢环回流机制可运行。\n"
        "- **DoR**：S1–S7 完成 ✅；基线 `54c5ebb`（96/96，CI 11/11 连续三绿）。\n"
        "- **任务**：成熟度三问自评文档 ✅（[s8-dual-loop-audit.md](s8-dual-loop-audit.md)）；\n"
        "  价值兑现率看板 ✅（`docs/value-ledger.json` + `scripts/value_dashboard.py` → [value-dashboard.md](value-dashboard.md)）；\n"
        "  门禁豁免台账 ✅（`scripts/gate_exemptions.json`，`owner/expires/reason`，到期 2027-03-31）；\n"
        "  threshold 整定 ✅（`quality_gates.json` `enforce: false→true`，新增 `enforce_gates` 仅 p/H 两门阻断，\n"
        "  `quality_metrics.py` 支持分级阻断 + 豁免解析 + `--exemptions/--today`，`--self-test` 增 5 组断言）；\n"
        "  roadmap 淘汰/归档评审 ✅（[roadmap.md](roadmap.md) §10，归档 4 项 / 推迟 2 项 / 保留 backlog 1 组）。\n"
        "- **DoD**：三问有具体答案 ✅（Q1 门禁分级 Θ；Q2 `gate_exemptions.json`；Q3 快环 P50 75 s/P85 89 s/P95 93 s\n"
        "  vs 慢环 2 周，滞后 ≥2 个数量级）；≥1 个 Θ 因复盘被真实修改并验证生效 ✅（D10，RED `TypeError` →\n"
        "  自检 rc=0 + 5 条 CLI 正负/豁免/过期/兼容场景退出码符合预期）；双环成熟度 **L3 达标** ✅。\n"
        "  **同时从严核对 Phase 3 退出条件**：接缝能力 2/5 ≥L1、0/5 达 L2，价值兑现率 40% → 未满足，\n"
        "  **Phase 3 不退出**；缺口 G1–G5 转 Phase 4 backlog（审计 §4/§6）。C++ 代码与 96 项测试零改动。\n"
        "- **Θ 修订**：`quality_gates.json` 的 `enforce` 由 `false→true` 并新增分级 `enforce_gates` 白名单\n"
        "  与豁免台账（[decisions.md](decisions.md) D10）；确立「门禁按可测性分档阻断，不可测门必须带负责人与\n"
        "  到期日进入豁免台账，过期不保护」；确立「接缝等级按 roadmap §3 完成定义从严判定，快环 H=1.0 不能\n"
        "  替代慢环价值兑现，Phase 退出条件未满足即不退出」。",
    ),
])

patch("CHANGELOG.md", [
    (
        "### Fixed\n- `tests/test_embodied.cpp`: added `using NavigationPolicy::next_waypoint;` so the",
        "- S8: dual-loop close-out audit — `quality_metrics.py` gains per-gate enforcement\n"
        "  (`enforce_gates` whitelist), a dated exemption ledger (`gate_exemptions.json`:\n"
        "  `gate/owner/expires/reason`; expired or malformed exemptions never protect and are\n"
        "  reported under `expired_exemptions`) plus `--exemptions` / `--today`; `quality_gates.json`\n"
        "  flips `enforce` to true for `min_pass_rate` and `min_health` only (legacy all-gates\n"
        "  semantics kept when `enforce_gates` is absent); five new self-test groups pin the policy.\n"
        "  New value-realisation dashboard: `docs/value-ledger.json` + `scripts/value_dashboard.py`\n"
        "  (validates evidence paths, computes seam coverage 40%, value realisation rate 40%,\n"
        "  criterion registration 100%) generating `docs/value-dashboard.md`. Audit record\n"
        "  `docs/s8-dual-loop-audit.md` answers the maturity three questions (CI feedback P50 75 s /\n"
        "  P85 89 s / P95 93 s vs 2-week slow loop), grades the five seams strictly (2/5 at L1,\n"
        "  0/5 at L2), keeps Phase 3 open with gaps G1-G5 in the Phase 4 backlog, and prunes the\n"
        "  roadmap (section 10 archive log). ADR D10; `docs/testing-system.md` corrected\n"
        "  (gate schema, test counts, maturity row, `--gcov-dir` usage). C++ code and 96 tests\n"
        "  unchanged; evidence in `.csiv/s8/`.\n\n"
        "### Fixed\n- `tests/test_embodied.cpp`: added `using NavigationPolicy::next_waypoint;` so the",
    ),
])

patch("README.md", [
    (
        "- [Roadmap](docs/roadmap.md) — dual-loop capability map, phases, value gates, risk ledger",
        "- [Roadmap](docs/roadmap.md) — dual-loop capability map, phases, value gates, risk ledger\n"
        "- [Value dashboard](docs/value-dashboard.md) — seam levels, value realisation rate (generated from `docs/value-ledger.json`)\n"
        "- [S8 dual-loop audit](docs/s8-dual-loop-audit.md) — maturity three questions, Phase 3 exit check, gate exemptions",
    ),
])