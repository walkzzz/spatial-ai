# -*- coding: utf-8 -*-
"""Fill S8 execution report CI evidence (stage 2: consecutive greens) and state remote_ci."""
import json
import pathlib

root = pathlib.Path(r"D:\forWorkbuddy\spatial-ai")
rep = root / ".csiv/s8/执行报告.md"
text = rep.read_text(encoding="utf-8")
old = "- 连续两绿见下一节回填。"
assert old in text
new = (
    "- **连续两绿**：run `51712937356`（`fb1808c`，CI 证据提交）：**11/11 success**（同上 11 作业，\n"
    "  `coverage + health score` 在 `enforce=true` 分级阻断下 success），与紧前 run `51712705957`（`9f82bfe`，11/11 success）\n"
    "  构成**连续两次全绿**；再向上追溯 run `51706061872`（`54c5ebb`，S7 收尾，11/11 success）亦绿——跨轮连续三次全成功。\n"
    "- `enforce=true` 生效后 CI 首次真实运行：`coverage + health score` 作业（`check.sh --coverage` → `quality_metrics.py`\n"
    "  默认读取 `quality_gates.json` 与同目录 `gate_exemptions.json`）判定 `mode=enforce`、`min_pass_rate`/`min_health` pass，\n"
    "  其余四门告警不阻断，退出码 0；`g++`/`clang++` 双硬门禁、`clang-format`、S1–S7 全部可选后端作业同为本轮改动前状态。"
)
rep.write_text(text.replace(old, new, 1), encoding="utf-8", newline="\n")

st = root / ".csiv/state.json"
state = json.loads(st.read_text(encoding="utf-8"))
state["remote_ci"] = (
    "2 consecutive greens (1 round): run 51712705957 @ 9f82bfe (11/11), run 51712937356 @ fb1808c (11/11); "
    "prior green run 51706061872 @ 54c5ebb (11/11)"
)
st.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
print("ci evidence stage2 written")