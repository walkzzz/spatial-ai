# -*- coding: utf-8 -*-
"""Update S10 ledger counts after closing the CI GTSAM issue (59 total)."""
from pathlib import Path

p = Path(r"D:\forWorkbuddy\spatial-ai\.csiv\问题处置台账.md")
text = p.read_text(encoding="utf-8")
old_row = "| ISS-issuesjsonl-a91ca742 | nit | 新增 4 个 C++ 文件未按 `.clang-format` 排版（145 行违规） | `clang-format -i` 后重跑 `format-check.sh`：format_rc=0、全仓 0 违规 | **已修复并关闭** |"
new_row = old_row + "\n| ISS-issuesjsonl-d23f3193 | minor | 远端 CI 首轮 GTSAM backend 作业构建失败：GCC 15 `/WX` 下 `-Werror=null-dereference` 在 `std::vector<bool>`（`stl_bvector.h`）触发假阳性 | `imu.cpp` 改用 `std::vector<char>` 字节标志并用 `.at(0)` 写节点 0 速度先验；新增 `.csiv/s10/gtsam-only-build.sh` 按 CI 同参数本地复现 `118/118`；重推后 CI 11/11 全绿（run 51732623428） | **已修复并关闭** |"
assert old_row in text
text = text.replace(old_row, new_row, 1)
old_counts = "- 新增过程问题 6 条（major 1 / minor 4 / nit 1）；jsonl 累计 **58 条**，经 `关闭问题.py` 全部关闭（major 17 / minor 29 / nit 12），"
new_counts = "- 新增过程问题 7 条（major 1 / minor 5 / nit 1）；jsonl 累计 **59 条**，经 `关闭问题.py` 全部关闭（major 17 / minor 30 / nit 12），"
assert old_counts in text
text = text.replace(old_counts, new_counts, 1)
old_retro = "复跑 `事后复盘.py` 得 `issues: 0 / closed: 58 / blocking: false`（rc=0）"
new_retro = "复跑 `事后复盘.py` 得 `issues: 0 / closed: 59 / blocking: false`（rc=0）"
assert old_retro in text
text = text.replace(old_retro, new_retro, 1)
p.write_text(text, encoding="utf-8")
print("ledger updated (59 issues)")