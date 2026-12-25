# -*- coding: utf-8 -*-
"""Close the S9 CI clang++ failure issue via CSIV 1.4.21 关闭问题.py."""
import subprocess
import sys
from pathlib import Path

SKILL = Path(
    r"C:\Users\Administrator\AppData\Local\Doubao\User Data\Profile 4\.doubao\agent_mode\workspace\.user_skills"
    r"\@user_c9c99682\controlled-sdd-tdd-cybernetics-engineering"
)
PROJECT = Path(r"D:\forWorkbuddy\spatial-ai")
CLOSE = SKILL / "scripts" / "关闭问题.py"
IDS = ["ISS-issuesjsonl-0ee04fe4"]
RES = "删除未使用的 kSqrtHalf；新增 .csiv/s9/clang-build.sh 本地 clang++ 18.1.3 + /WX 构建通过 106/106；重推后以 CI 双硬门为准"
cmd = [sys.executable, str(CLOSE), str(PROJECT), *IDS, "--resolution", RES]
proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
print(proc.returncode, (proc.stdout or "").strip())
if proc.returncode not in (0, 3):
    print("stderr:", (proc.stderr or "")[:300])
    sys.exit(1)