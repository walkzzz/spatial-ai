# -*- coding: utf-8 -*-
"""Append the S9 supplement to .csiv/问题处置台账.md."""
import pathlib

p = pathlib.Path(r"D:\forWorkbuddy\spatial-ai\.csiv\问题处置台账.md")
text = p.read_text(encoding="utf-8")
marker = "## S9 增补 — `S9-POSE-G2O-BENCH`（2026-12-25，CSIV 1.4.18→1.4.21）"
assert marker not in text
text = text.rstrip() + "\n" + """
---

## S9 增补 — `S9-POSE-G2O-BENCH`（2026-12-25，CSIV 1.4.18→1.4.21）

- 新增过程问题 8 条（minor 6 / nit 2）；jsonl 累计 **51 条**，经 `关闭问题.py` 全部关闭（major 16 / minor 24 / nit 11），
  复跑 `事后复盘.py` 得 `issues: 0 / closed: 51 / blocking: false`（rc=0）。证据：`.csiv/s9/`（规格卡/任务卡/验证矩阵/evidence/retro/执行报告）。

| 编号 | 严重度 | 问题 | 处置 | 状态 |
|---|---|---|---|---|
| ISS-issuesjsonl-90082d25 | minor | `g2o.cpp` 初版用 `std::istreambuf_iterator` 读文件，GCC 13 `-Werror` 下触发 null-dereference 假阳性 | 改为 4KB 分块 `ifstream::read()` 循环；ci/双后端 `/WX` 构建通过、106/106 | **已修复并关闭** |
| ISS-issuesjsonl-c0ee61ac | minor | `tests/test_g2o.cpp` 的 SE3 21 元上三角信息矩阵下标两次写错（`I_g(4,2)=14`、`(5,2)=15`、`(3,4)=17`） | 按上三角顺序逐项核对修正；g2o 10 用例全过（ci/双后端 106/106） | **已修复并关闭** |
| ISS-issuesjsonl-a4def7a7 | minor | `victoriaPark_reduced_1k` / `cityTrees_reduced_1k` 为纯里程计链（无回环），生成树初值即零残差 | 报告 §4.2/4.3/§5、sprints、D11 明确只作规模/延迟证据；优化收益改用 `pose2example` 与 `parking-garage` | **已修复并关闭** |
| ISS-issuesjsonl-a173e28e | minor | PowerShell 5.1 双引号内 `$?` 被展开、`wsl.exe -e bash -c` 引号/管道被拆坏；Git Bash cmake 不能操作 WSL `build/ci` | 全部落盘 `.csiv/s9/*.sh` 经 `wsl.exe -e bash` 执行；构建统一在 WSL 内 | **已规避并关闭** |
| ISS-issuesjsonl-7c734c6a | minor | 首次 `verify.sh` 得 `format=1`（95 行 clang-format 违规） | 5 个 C++ 文件 `clang-format -i` 后重跑 verify：format=0 且其余全 0；dual-build 重跑 106/106 | **已修复并关闭** |
| ISS-issuesjsonl-4d722077 | minor | 收口中途嵌套 CSIV 副本变为空目录；`sync_publish --mode auto` 升级 1.4.21 返回 `verify-failed` 但实际已安装且 doctor PASS | 从规范副本重新同步并复核 `_meta.json`/SKILL.md 为 1.4.21、doctor PASS；按 1.4.21 重读后继续复盘关闭 | **已修复并关闭** |
| ISS-issuesjsonl-10e46402 | nit | `parking-garage.g2o` 默认 curl 超时 | fetch 脚本 `--max-time 120` + 固定 SHA-256；`--verify-only` 4 文件 ok | **已修复并关闭** |
| ISS-issuesjsonl-914ee411 | nit | WSL2 调度抖动使小图 P85/P95 延迟离群（Ceres P95 2014 ms、GTSAM 742 ms） | 报告以 P50 为主并在限制中记录抖动，保留原始 benchmark log | **已规避并关闭** |

### 自我迭代与收敛判定

- `自我迭代.py`（不带 `--apply`）产生 **21 条**提案，仅生成未应用。
- **Θ 修订生效（D11）**：公开 g2o 数据集对照成为位姿图接缝慢环证据口径；g2o 读取约定（id 稠密升序、无 FIX 固定最小 id、
  隐式顶点多源 BFS 生成树、平移优先信息矩阵重排到 `Mat6`、SE2 平面正则化先验）；Ceres `>64` 节点切 `SPARSE_NORMAL_CHOLESKY`。
- **验证 VM-901..914 全过**：ci `106 test(s), 0 failure(s)`、asan `106 test(s), 0 failure(s)`、双后端 106/106；
  4 个公开数据集基准 `status=ok`（parking-garage 初值 16725.44 → Ceres 1.2683886 / GTSAM 1.2683882 / 松弛 17.69）；
  小图误差比 0.752523/0.752524 不变；`verify-summary.txt` 全 0；`H=1.0 verdict=pass`；格式 0；看板 40%/40%/100% 不变。
- **结论**：`PoseGraphSolver` 公开数据集对照子项达成，仍如实维持 **L1**（缺 GTSAM IMU 预积分因子）；G4 余项进入下一轮。
"""
p.write_text(text, encoding="utf-8", newline="\n")
print("台账 appended; lines:", len(text.splitlines()))