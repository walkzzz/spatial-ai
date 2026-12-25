# -*- coding: utf-8 -*-
"""Close the S11 issues via the private CSIV 1.4.23 关闭问题.py."""
import subprocess
import sys
from pathlib import Path

SKILL = Path(r"D:\forWorkbuddy\spatial-ai\.csiv\tools\@user_c9c99682\controlled-sdd-tdd-cybernetics-engineering")
PROJECT = Path(r"D:\forWorkbuddy\spatial-ai")
CLOSE = SKILL / "scripts" / "关闭问题.py"
ITEMS = [
    (
        "ISS-issuesjsonl-732ea166",
        "tests/test_embodied.cpp 空地标列表改用显式 std::vector<VLNLandmark>{}；多色渲染用例与既有渲染用例全部通过（零依赖 118/118、双后端 123/123）",
    ),
    (
        "ISS-issuesjsonl-f01d9e8e",
        "move_token_count/move_token 前移到 beacon_waypoint 之前；零依赖 /WX 构建 rc=0，118/118 全绿，双后端 123/123",
    ),
    (
        "ISS-issuesjsonl-6bf57368",
        "verify.sh 直接采集 value_dashboard --check rc（0）与输出；value-check.sh 改为匹配看板中文指标行；看板 l1_plus=3 value_realization_rate=0.60",
    ),
]
rc_all = 0
for issue_id, resolution in ITEMS:
    cmd = [sys.executable, str(CLOSE), str(PROJECT), issue_id, "--resolution", resolution]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    print(issue_id, proc.returncode, (proc.stdout or "").strip()[:160])
    if proc.returncode not in (0, 3):
        print("stderr:", (proc.stderr or "")[:300])
        rc_all = 1
sys.exit(rc_all)