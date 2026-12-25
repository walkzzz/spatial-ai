# -*- coding: utf-8 -*-
"""Close S8 process issues via the CSIV 1.4.18 关闭问题.py entry point."""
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
    (["ISS-issuesjsonl-9bb8dbca"],
     "已修正 docs/testing-system.md：--build-dir→--gcov-dir、51→96 项、§4.1 分级 enforce_gates schema、§7 M3+ 行；verify.sh doc-audit 固化三查（stale --build-dir=0、enforce_gates 文档命中、D10/S8/归档/看板节存在）"),
    (["ISS-issuesjsonl-2db6af08"],
     "改为 examples/vln_sim.cpp；value_dashboard.py --check rc=0（seams=5 l1_plus=2 l2_plus=0 seam_coverage=0.40 value_realization_rate=0.40 criterion_registration_rate=1.00），并保留缺证据负例 rc=1"),
    (["ISS-issuesjsonl-7a642464"],
     "固化：门禁/看板/verify 全部落盘为 .csiv/s8/*.sh 经 tr -d '\\r' | bash 执行，文本补丁用 .py 脚本（patch-docs.py 等）；verify.sh 一条命令复跑全绿"),
    (["ISS-issuesjsonl-d16e0a02"],
     "已规避：多行中文文档改动改用落盘 UTF-8 Python 补丁脚本（带命中断言），三个 patch-docs*.py 全部成功；工具侧待修"),
    (["ISS-issuesjsonl-878568a6"],
     "doc-audit 块末尾 grep -c 加 || true 并补 true；重跑 verify.sh doc_audit=0，其余项仍全 0（self_test/configure/build/ctest/tests/quality/value/format/asan 全 0）"),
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