# -*- coding: utf-8 -*-
"""Fill CI stage-1 evidence (run 51723071274) into S9 report and state."""
import json
import pathlib

ROOT = pathlib.Path(r"D:\forWorkbuddy\spatial-ai")
rp = ROOT / ".csiv/s9/执行报告.md"
s = rp.read_text(encoding="utf-8")
old = "## CI 证据\n\n- 待首轮 push 后回填。"
if old in s:
    new = """## CI 证据

- **首轮失败（已修复）**：run `51721359965`（`d5d935b`，feat + docs 收口提交）**10/11**——
  `ubuntu-latest / clang++` 在 Build 步骤失败：`tests/test_g2o.cpp:15:18: error: unused variable
  'kSqrtHalf' [-Werror,-Wunused-const-variable]`；`ubuntu-latest / g++`、clang-format、Ceres/GTSAM/R-tree/H3
  后端、S4/S5/S6 作业与 `coverage + health score` 均 success。修复：删除未使用常量 + 新增
  `.csiv/s9/clang-build.sh` 本地 Clang 18.1.3 + `/WX` 复现（106/106），追加并关闭问题 `ISS-issuesjsonl-0ee04fe4`。
- **run `51723071274`**（`308405c`，fix 提交）：**11/11 success**——`ubuntu-latest / g++`、
  `ubuntu-latest / clang++`、`clang-format`、`R-tree spatial index`、`H3 spherical index`、
  `Ceres backend`、`GTSAM backend`、`Radiance field / 3DGS PLY (S4)`、`Generation / structured latent (S5)`、
  `VLA navigation / VLN success rate (S6)`、`coverage + health score`。"""
    s = s.replace(old, new, 1)
    rp.write_text(s, encoding="utf-8", newline="\n")
    print("[ok] report CI stage 1")
else:
    print("[skip] report CI stage 1")

sp = ROOT / ".csiv/state.json"
st = json.loads(sp.read_text(encoding="utf-8"))
st["head"] = "308405c"
if st["history"] and st["history"][0]["task_id"] == "S9-POSE-G2O-BENCH":
    st["history"][0]["commit"] = "308405c"
st["remote_ci"] = ("stage1: run 51723071274 @ 308405c 11/11 success (after fixing clang++ kSqrtHalf failure "
                   "in first run 51721359965 @ d5d935b 10/11)")
sp.write_text(json.dumps(st, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("[ok] state CI stage 1")