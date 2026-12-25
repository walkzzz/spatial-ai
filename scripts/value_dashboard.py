#!/usr/bin/env python3
"""Render the dual-loop value-realisation dashboard from docs/value-ledger.json.

Pure stdlib. The ledger is the single source of truth for each seam's
capability level and value criterion; this script validates it (evidence files
must exist, levels and booleans must be well-formed) and renders a Markdown
dashboard:

  * 接缝覆盖率 = level >= L1 的接缝 ÷ 全部接缝
  * 价值兑现率 = criterion_met 为真的接缝 ÷ 全部接缝
  * 判据登记率 = 已登记 criterion_id 的接缝 ÷ 全部接缝

Usage:
  python3 scripts/value_dashboard.py                 # print summary line + write docs/value-dashboard.md
  python3 scripts/value_dashboard.py --check         # validate only, non-zero on any problem
  python3 scripts/value_dashboard.py --ledger PATH --out PATH
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

LEVELS = ("L0", "L1", "L2", "L3")
REQUIRED_SEAM_KEYS = (
    "seam", "module", "level", "target", "level_rationale", "criterion_id",
    "criterion", "criterion_met", "measured", "gap", "next_action", "evidence",
)


def validate(ledger: Dict[str, Any], root: Path) -> List[str]:
    problems: List[str] = []
    seams = ledger.get("seams")
    if not isinstance(seams, list) or not seams:
        return ["ledger has no seams list"]
    seen = set()
    for idx, seam in enumerate(seams):
        tag = f"seams[{idx}]"
        if not isinstance(seam, dict):
            problems.append(f"{tag}: not an object")
            continue
        for key in REQUIRED_SEAM_KEYS:
            if key not in seam:
                problems.append(f"{tag}: missing key '{key}'")
        name = seam.get("seam", "?")
        if name in seen:
            problems.append(f"{tag}: duplicate seam '{name}'")
        seen.add(name)
        if seam.get("level") not in LEVELS:
            problems.append(f"{tag} ({name}): invalid level {seam.get('level')!r}")
        if not isinstance(seam.get("criterion_met"), bool):
            problems.append(f"{tag} ({name}): criterion_met must be boolean")
        evidence = seam.get("evidence")
        if not isinstance(evidence, list) or not evidence:
            problems.append(f"{tag} ({name}): evidence must be a non-empty list")
        else:
            for rel in evidence:
                if not (root / rel).exists():
                    problems.append(f"{tag} ({name}): evidence missing on disk: {rel}")
    return problems


def compute(ledger: Dict[str, Any]) -> Dict[str, Any]:
    seams = ledger["seams"]
    total = len(seams)
    l1_plus = [s["seam"] for s in seams if LEVELS.index(s["level"]) >= 1]
    level2_plus = [s["seam"] for s in seams if LEVELS.index(s["level"]) >= 2]
    met = [s["seam"] for s in seams if s["criterion_met"]]
    registered = [s["seam"] for s in seams if s.get("criterion_id")]
    return {
        "total": total,
        "l1_plus": l1_plus,
        "l2_plus": level2_plus,
        "met": met,
        "registered": registered,
        "seam_coverage": round(len(l1_plus) / total, 4),
        "value_realization_rate": round(len(met) / total, 4),
        "criterion_registration_rate": round(len(registered) / total, 4),
    }


def render(ledger: Dict[str, Any], stats: Dict[str, Any]) -> str:
    lines: List[str] = []
    lines.append("# 价值兑现率看板（自动生成）")
    lines.append("")
    lines.append(f"> 数据源：`docs/value-ledger.json`（schema {ledger.get('schema')}，更新于 {ledger.get('updated')}，"
                 f"冲刺 {ledger.get('sprint')}）。由 `scripts/value_dashboard.py` 生成，请勿手工编辑本文。")
    lines.append("")
    lines.append("## 1. 汇总指标")
    lines.append("")
    lines.append("| 指标 | 口径 | 值 |")
    lines.append("|---|---|---|")
    lines.append(f"| 接缝覆盖率 | ≥L1 的接缝 ÷ {stats['total']} | **{stats['seam_coverage']:.0%}**（{len(stats['l1_plus'])}/{stats['total']}） |")
    lines.append(f"| 价值兑现率 | 判据在真实后端/公开数据上兑现 ÷ {stats['total']} | **{stats['value_realization_rate']:.0%}**（{len(stats['met'])}/{stats['total']}） |")
    lines.append(f"| 判据登记率 | 已登记可证伪价值判据 ÷ {stats['total']} | **{stats['criterion_registration_rate']:.0%}**（{len(stats['registered'])}/{stats['total']}） |")
    lines.append(f"| 达 L2 接缝数 | 生产后端 | {len(stats['l2_plus'])}/{stats['total']} |")
    lines.append("")
    lines.append("等级口径：" + "；".join(f"**{k}** {v}" for k, v in ledger.get("level_definition", {}).items()))
    lines.append("")
    lines.append("## 2. 五接缝逐项记账")
    lines.append("")
    lines.append("| 接缝 | 模块 | 当前等级 | 目标 | 价值判据 | 兑现 | 实测值（摘要） | 缺口与下一步 |")
    lines.append("|---|---|---|---|---|---|---|---|")
    for s in ledger["seams"]:
        met = "是" if s["criterion_met"] else "否"
        lines.append(
            f"| `{s['seam']}` | {s['module']} | {s['level']} | {s['target']} | "
            f"{s['criterion_id']}：{s['criterion']} | {met} | {s['measured']} | {s['gap']}；下一步：{s['next_action']} |"
        )
    lines.append("")
    lines.append("## 3. 等级依据与证据")
    lines.append("")
    for s in ledger["seams"]:
        lines.append(f"### {s['seam']}（{s['level']}）")
        lines.append("")
        lines.append(f"- **等级依据**：{s['level_rationale']}")
        lines.append(f"- **判据**：{s['criterion_id']} — {s['criterion']}")
        lines.append(f"- **实测**：{s['measured']}")
        lines.append(f"- **缺口**：{s['gap']}")
        lines.append("- **证据**：" + "、".join(f"`{e}`" for e in s["evidence"]))
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate and render the value dashboard.")
    parser.add_argument("--ledger", type=Path, default=Path("docs/value-ledger.json"))
    parser.add_argument("--out", type=Path, default=Path("docs/value-dashboard.md"))
    parser.add_argument("--check", action="store_true", help="validate only; do not write the dashboard")
    args = parser.parse_args(argv)

    root = Path(__file__).resolve().parent.parent
    ledger_path = args.ledger if args.ledger.is_absolute() else root / args.ledger
    try:
        ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"ERROR: cannot read ledger {ledger_path}: {exc}", file=sys.stderr)
        return 2

    problems = validate(ledger, root)
    if problems:
        for p in problems:
            print(f"ERROR: {p}", file=sys.stderr)
        print(f"VALUE-DASHBOARD FAIL: {len(problems)} problem(s)", file=sys.stderr)
        return 1

    stats = compute(ledger)
    print(
        "value-dashboard: seams={total} l1_plus={l1} l2_plus={l2} seam_coverage={sc:.2f} "
        "value_realization_rate={vr:.2f} criterion_registration_rate={cr:.2f}".format(
            total=stats["total"], l1=len(stats["l1_plus"]), l2=len(stats["l2_plus"]),
            sc=stats["seam_coverage"], vr=stats["value_realization_rate"],
            cr=stats["criterion_registration_rate"],
        )
    )
    if args.check:
        print("VALUE-DASHBOARD CHECK OK")
        return 0
    out_path = args.out if args.out.is_absolute() else root / args.out
    out_path.write_text(render(ledger, stats), encoding="utf-8")
    print(f"wrote {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())