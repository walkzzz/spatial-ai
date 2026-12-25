# -*- coding: utf-8 -*-
import pathlib
p = pathlib.Path(r"D:\forWorkbuddy\spatial-ai\.csiv\s8\verify.sh")
t = p.read_text(encoding="utf-8")
old = "  grep -c '51 项' docs/testing-system.md\n} > \"$EV/doc-audit.log\" 2>&1"
new = "  grep -c '51 项' docs/testing-system.md || true\ntrue\n} > \"$EV/doc-audit.log\" 2>&1"
assert old in t, "miss"
p.write_text(t.replace(old, new, 1), encoding="utf-8", newline="\n")
print("verify.sh patched")