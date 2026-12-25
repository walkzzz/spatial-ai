# -*- coding: utf-8 -*-
"""Fill CI stage-2 evidence (run 51723412897, two consecutive greens) into S9 report/state."""
import json
import pathlib

ROOT = pathlib.Path(r"D:\forWorkbuddy\spatial-ai")
rp = ROOT / ".csiv/s9/执行报告.md"
s = rp.read_text(encoding="utf-8")
anchor = ("`VLA navigation / VLN success rate (S6)`、`coverage + health score`。")
if "51723412897" in s:
    print("[skip] report CI stage 2")
elif anchor in s:
    s = s.replace(anchor, anchor + """
- **连续两绿**：run `51723412897`（`261bda5`，CI 证据提交）：**11/11 success**（同上 11 作业），
  与紧前 run `51723071274`（`308405c`，11/11 success）构成**连续两次全绿**；再向上追溯 run `51713240092`
  （`503cb0d`，S8 收尾，11/11 success）亦绿。""", 1)
    rp.write_text(s, encoding="utf-8", newline="\n")
    print("[ok] report CI stage 2")
else:
    raise SystemExit("[MISS] report anchor")

sp = ROOT / ".csiv/state.json"
st = json.loads(sp.read_text(encoding="utf-8"))
st["remote_ci"] = ("2 consecutive greens: run 51723071274 @ 308405c (11/11), "
                   "run 51723412897 @ 261bda5 (11/11); prior green run 51713240092 @ 503cb0d (11/11); "
                   "first run 51721359965 @ d5d935b failed clang++ only (fixed in 308405c)")
sp.write_text(json.dumps(st, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("[ok] state CI stage 2")