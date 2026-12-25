# -*- coding: utf-8 -*-
"""Append the S11 close-out block to .csiv/问题处置台账.md (UTF-8 safe)."""
from pathlib import Path

p = Path(r"D:\forWorkbuddy\spatial-ai\.csiv\问题处置台账.md")
text = p.read_text(encoding="utf-8")
marker = "## S11 增补 — `S11-LANG-TOKEN-VLN`"
if marker in text:
    print("already appended")
else:
    block = """

## S11 增补 — `S11-LANG-TOKEN-VLN`（2026-12-25，CSIV 1.4.23 私有副本）

| 编号 | 严重度 | 问题 | 处置 | 状态 |
|---|---|---|---|---|
| ISS-issuesjsonl-732ea166 | minor | `render_grid_observation(grid, agent, {}, ...)` 空花括号实参在单目标 `Vec2` 与多色 `vector<VLNLandmark>` 重载间二义，测试编译失败 | 用例改用显式 `std::vector<VLNLandmark>{}`；多色渲染与既有渲染用例全部通过（零依赖 118/118、双后端 123/123） | **已修复并关闭** |
| ISS-issuesjsonl-f01d9e8e | minor | `beacon_waypoint` 定义早于 `move_token_count`，零依赖 `/WX` 构建报未声明与未使用函数 | `move_token_count`/`move_token` 前移到 `beacon_waypoint` 之前；零依赖构建 rc=0，118/118；双后端 123/123 | **已修复并关闭** |
| ISS-issuesjsonl-6bf57368 | nit | 临时脚本 `value-check.sh` 末尾 grep 模式未匹配生成的看板表头，脚本 rc=1 而 `--check` 实为 rc=0 | `verify.sh` 直接采集 `value_dashboard --check` rc（0）与输出；`value-check.sh` 改匹配中文指标行；看板 `l1_plus=3 value_realization_rate=0.60` | **已修复并关闭** |

- 新增过程问题 3 条（minor 2 / nit 1）；jsonl 累计 **62 条**，经 `关闭问题.py` 全部关闭（major 17 / minor 32 / nit 13），
  复跑 `事后复盘.py` 得 `issues: 0 / closed: 62 / blocking: false`（rc=0）；`自我迭代.py` 生成 23 条提案（仅提案未应用）。
  证据：`.csiv/s11/`（规格卡/任务卡/验证矩阵/evidence/retro/执行报告）。
- **Θ 修订生效（D13）**：语言指令 ASCII 小写 token + `red/green/blue/yellow` 颜色词（默认红兼容、冲突色拒绝）；
  `VLNLandmark` 多色渲染（空 `landmarks` 走旧单目标路径逐点一致）；`LanguageTokenVLAPolicy` 颜色掩码 + 共用 3×3 扇区打分；
  语言套件红/蓝双信标（直通红、直通蓝、带缺口竖墙蓝、L 形绕障红）。
- **验证 VM-1101..1116 全过**：零依赖 ci `118/118`、ASan `118/118`、双后端 `/WX` `123/123`、GTSAM-only `123/123`、Clang 18 `118/118`、格式 0；
  `H=1.0 verdict=pass`；既有套件 Beacon 1.00 vs PositionOnly 0.50（`value_gap=0.5`），语言套件 Language 1.00（4/4，66 步）
  vs Beacon 0.50（2/4，114 步）/ PositionOnly 0.50（2/4，31 步）（`language_value_gap=0.5 language_criterion=ok`）；
  价值看板 `l1_plus=3 l2_plus=1 seam_coverage=0.60 value_realization_rate=0.60 criterion_registration_rate=1.00`。
- **结论**：G3 前半（语言 token 规则策略）闭环，`NavigationPolicy` 达 **L1**；限制（单颜色词规则策略、合成 2D 栅格、
  灰度无法区分颜色、无真实 VLA 后端）如实写入 `docs/s11-language-token-vln-report.md` §5。
"""
    p.write_text(text.rstrip("\n") + block, encoding="utf-8", newline="\n")
    print("appended S11 block")