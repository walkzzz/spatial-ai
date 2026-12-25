# -*- coding: utf-8 -*-
"""S8 documentation patches, part 3: build.md / docs/README.zh-CN.md."""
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


patch("docs/build.md", [
    (
        "the same path as a non-blocking optional job; `quality_metrics.py --gates\n"
        "scripts/quality_gates.json` supplies the health report in warn mode.",
        "the same path as a non-blocking optional job; `quality_metrics.py --gates\n"
        "scripts/quality_gates.json` supplies the health report. Since S8 (2026-12-25) the gate\n"
        "policy is `enforce=true` with `enforce_gates: [min_pass_rate, min_health]` blocking\n"
        "(exit code 2); the remaining four gates stay advisory and are listed in\n"
        "`scripts/gate_exemptions.json` (see `docs/s8-dual-loop-audit.md` §5).",
    ),
])

patch("docs/README.zh-CN.md", [
    (
        "[environment-matrix.md](environment-matrix.md)（环境矩阵：WSL 实测版本锁定与坑表）、\n"
        "[s4-radiance-field-report.md](s4-radiance-field-report.md)（S4：3DGS PLY 加载、批量查询与渲染质量对照）。",
        "[environment-matrix.md](environment-matrix.md)（环境矩阵：WSL 实测版本锁定与坑表）、\n"
        "[s4-radiance-field-report.md](s4-radiance-field-report.md)（S4：3DGS PLY 加载、批量查询与渲染质量对照）、\n"
        "[value-dashboard.md](value-dashboard.md)（价值兑现率看板：五接缝等级 / 判据 / 实测 / 缺口，由 `docs/value-ledger.json` 生成）、\n"
        "[s8-dual-loop-audit.md](s8-dual-loop-audit.md)（S8 双环审计：成熟度三问 / Phase 3 退出核查 / 门禁豁免台账）。",
    ),
])