# -*- coding: utf-8 -*-
"""Fill S8 execution report CI evidence (stage 1) and state remote_ci (stage 1)."""
import json
import pathlib

root = pathlib.Path(r"D:\forWorkbuddy\spatial-ai")
rep = root / ".csiv/s8/执行报告.md"
text = rep.read_text(encoding="utf-8")
old = "## CI 证据\n\n（推送后回填连续成功 run 编号与逐作业结论。）"
assert old in text
new = (
    "## CI 证据\n\n"
    "- **run `51712705957`**（`9f82bfe`，fix `de0d8aa` + docs）：**11/11 success**——`ubuntu-latest / g++`、\n"
    "  `ubuntu-latest / clang++`、`clang-format`、`VLA navigation / VLN success rate (S6)`、`Radiance field / 3DGS PLY (S4)`、\n"
    "  `Generation / structured latent (S5)`、`Ceres backend`、`GTSAM backend`、`R-tree spatial index`、\n"
    "  `H3 spherical index`、`coverage + health score`。其中 `coverage + health score` 作业在\n"
    "  `quality_gates.json` `enforce=true` 分级阻断下运行 `scripts/check.sh --coverage`（显式阻断门\n"
    "  `min_pass_rate`/`min_health` 均 pass），证明本轮 threshold 整定在真实 CI 上不产生假红。\n"
    "- 连续两绿见下一节回填。"
)
rep.write_text(text.replace(old, new, 1), encoding="utf-8", newline="\n")

st = root / ".csiv/state.json"
state = json.loads(st.read_text(encoding="utf-8"))
state["remote_ci"] = "run 51712705957 @ 9f82bfe (11/11 success, coverage+health job passed under enforced gates)"
st.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
print("ci evidence stage1 written")