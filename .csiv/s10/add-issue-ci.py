# -*- coding: utf-8 -*-
"""S10: record the CI GTSAM-only GCC 15 null-dereference failure."""
import json
from pathlib import Path

issues = Path(r"D:\forWorkbuddy\spatial-ai\.csiv\issues.jsonl")
entry = {
    "severity": "minor",
    "stage": "VERIFY",
    "summary": "远端 CI 首轮 GTSAM backend 作业构建失败：GCC 15 -Werror=null-dereference 在 std::vector<bool> 内部 stl_bvector.h 触发假阳性",
    "detail": (
        "run 51731563655（ce77b29）：ubuntu-latest / g++ 与 clang++ 通过，GTSAM backend 作业 Build 失败："
        "FAILED: modules/slam/CMakeFiles/spatialai_slam.dir/src/imu.cpp.o；/usr/include/c++/15/bits/stl_bvector.h:113:15: "
        "error: potential null pointer dereference [-Werror=null-dereference]（pose_key_used/velocity_key_used 使用 std::vector<bool>）。"
        "处置：imu.cpp 的两个标志向量改为 std::vector<char>（0/1），新增 .csiv/s10/gtsam-only-build.sh 按 CI 同参数（GTSAM ON/Ceres OFF/BENCHMARKS ON/WX）本地复现构建与测试通过，再重推。"
    ),
    "target": "project",
    "fix_hint": "在 GCC 15 + /WX 下避免 std::vector<bool> 代理引用触发 null-dereference 假阳性，用 std::vector<char> 字节标志；本地需按 CI 的 GTSAM-only 配置复现构建。",
    "at": "2026-12-25T05:35:00Z",
}
with issues.open("a", encoding="utf-8", newline="\n") as f:
    f.write(json.dumps(entry, ensure_ascii=False) + "\n")
print("appended CI issue, total lines:", sum(1 for _ in issues.open(encoding="utf-8")))