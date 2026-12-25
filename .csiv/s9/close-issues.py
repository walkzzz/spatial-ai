# -*- coding: utf-8 -*-
"""Close S9 process issues via the CSIV 1.4.21 关闭问题.py entry point."""
import subprocess
import sys
from pathlib import Path

SKILL = Path(
    r"C:\Users\Administrator\AppData\Local\Doubao\User Data\Profile 4\.doubao\agent_mode\workspace\.user_skills"
    r"\@user_c9c99682\controlled-sdd-tdd-cybernetics-engineering"
)
PROJECT = Path(r"D:\forWorkbuddy\spatial-ai")
CLOSE = SKILL / "scripts" / "关闭问题.py"

GROUPS = [
    (["ISS-issuesjsonl-90082d25"],
     "g2o.cpp 改为 4KB 分块 ifstream::read() 循环；ci 与双后端 /WX 构建通过、106/106"),
    (["ISS-issuesjsonl-c0ee61ac"],
     "按上三角顺序核对 I_g(4,2)=14/(5,2)=15/(3,4)=17 修正断言；g2o 10 用例全过（ci 与双后端 106/106）"),
    (["ISS-issuesjsonl-a4def7a7"],
     "报告 §4.2/4.3/§5、sprints S9、D11 明确纯链数据集初值零残差仅作规模/延迟证据；优化收益改用 pose2example 与 parking-garage"),
    (["ISS-issuesjsonl-a173e28e"],
     "全部操作落盘 .csiv/s9/*.sh 经 wsl.exe -e bash 执行；verify.sh 全套 0；构建统一在 WSL 内"),
    (["ISS-issuesjsonl-7c734c6a"],
     "5 个 C++ 文件 clang-format -i 后重跑 verify.sh：format=0 且其余全 0；dual-build 重跑 106/106"),
    (["ISS-issuesjsonl-4d722077"],
     "从规范副本重新 sync 得到 1.4.21 嵌套副本并 doctor PASS；按 1.4.21 重读后继续复盘并关闭"),
    (["ISS-issuesjsonl-10e46402"],
     "fetch 脚本 --max-time 120 + 固定 sha256；verify --verify-only 4 文件 ok（dataset_sha256=0）"),
    (["ISS-issuesjsonl-914ee411"],
     "报告以 P50 为主并在 §5 记录 WSL 调度抖动；保留原始 dataset-bench.log/bench-pose-graph.log"),
]

for ids, resolution in GROUPS:
    cmd = [sys.executable, str(CLOSE), str(PROJECT), *ids, "--resolution", resolution]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = (proc.stdout or "").strip().splitlines()[-1] if proc.stdout and proc.stdout.strip() else ""
    print(proc.returncode, ids[0], out[:140])
    if proc.returncode not in (0, 3):
        print("stderr:", (proc.stderr or "")[:300])
        sys.exit(1)
print("groups processed:", len(GROUPS))