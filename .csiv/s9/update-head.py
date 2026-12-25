# -*- coding: utf-8 -*-
"""Point state.json head/history at the S9 fix commit."""
import json
import pathlib

COMMIT = "7024087"
p = pathlib.Path(r"D:\forWorkbuddy\spatial-ai\.csiv\state.json")
st = json.loads(p.read_text(encoding="utf-8"))
st["head"] = COMMIT
if st["history"] and st["history"][0]["task_id"] == "S9-POSE-G2O-BENCH":
    st["history"][0]["commit"] = COMMIT
p.write_text(json.dumps(st, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("head =", COMMIT)