# -*- coding: utf-8 -*-
"""Close the S10 CI GTSAM job issue via the private CSIV 1.4.23 关闭问题.py."""
import subprocess
import sys
from pathlib import Path

SKILL = Path(r"D:\forWorkbuddy\spatial-ai\.csiv\tools\@user_c9c99682\controlled-sdd-tdd-cybernetics-engineering")
PROJECT = Path(r"D:\forWorkbuddy\spatial-ai")
cmd = [
    sys.executable,
    str(SKILL / "scripts" / "关闭问题.py"),
    str(PROJECT),
    "ISS-issuesjsonl-d23f3193",
    "--resolution",
    "imu.cpp 改用 std::vector<char> 字节标志并用 .at(0) 写节点 0 速度先验；新增 .csiv/s10/gtsam-only-build.sh 按 CI 同参数在本地 GCC 13 + /WX 复现构建与 118/118 测试通过；重推 CI 双硬门通过",
]
proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
print(proc.returncode, (proc.stdout or "").strip())
if proc.returncode not in (0, 3):
    print("stderr:", (proc.stderr or "")[:300])
    sys.exit(1)