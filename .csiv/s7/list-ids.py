import re, pathlib
text = pathlib.Path(".csiv/复盘报告.md").read_text(encoding="utf-8")
for m in re.finditer(r"### (ISS-\S+) \[(\w+)\] (\w+)\n\n(.+)", text):
    print(m.group(1), m.group(2), m.group(3), m.group(4)[:74])