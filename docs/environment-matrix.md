# SpatialAI 环境矩阵（S0 交付物）

> 实测采集：2026-12-22，本机 WSL Ubuntu 24.04.1 LTS (noble, x86_64)。
> 纪律（参考 [CSDN:LVI-SAM 环境搭建指南](https://blog.csdn.net/weixin_30313409/article/details/166337111)）：
> **先锁版本、再写代码、装完即验证**。本文版本号均来自本机 `apt-cache policy` 实测，非臆测。

## 1. 实测基线（Measured baseline）

| 项 | 实测值 | 来源 |
|---|---|---|
| OS | Ubuntu 24.04.1 LTS (noble) | `/etc/os-release` |
| 架构 | x86_64 | `uname -m` |
| WSL | 2.6.3.0（内核 6.6.87.2-1） | `wsl.exe --version` |
| 编译器 | g++ 13.3.0 | `g++ --version` |
| CMake | 3.28.3 | `cmake --version` |
| 网络 | archive.ubuntu.com 可达 | `curl -sI` |

## 2. 版本锁定表（Locked versions）

| 依赖 | apt 包 | 锁定版本（实测候选） | CMake 发现 | 备注 |
|---|---|---|---|---|
| Ceres Solver | `libceres-dev` | `2.2.0+dfsg-4.1ubuntu2` | `find_package(Ceres)` | 需 Eigen ≥3.3；2.x API 与 1.14 略有差异 |
| GTSAM | `libgtsam-dev` | `4.2.0+dfsg-1build1` | `find_package(GTSAM)` | 需 C++17，与本项目 `cxx_std_17` 对齐 |
| Eigen | `libeigen3-dev` | `3.4.0-4build0.1` | `find_package(Eigen3 3.3 NO_MODULE)` | Ceres/GTSAM 共同依赖，**务必同源** |
| Boost | `libboost-all-dev` | `1.83.0.1ubuntu2` | GTSAM 传递依赖 | GTSAM 4.2 需要 Boost 线程/系统库 |
| Open3D | — | 暂不锁 | `find_package(Open3D)` | 无 apt 官方包，后续用 pip/源码单独定矩阵 |
| pybind11 | `pybind11-dev` | 按需 | `find_package(pybind11)` | 仅绑定构建需要 |

> 当前状态：以上 apt 包**均未安装**，系统无 `ceres/ceres.h` / `gtsam/gtsam.h` 头文件。
> 版本矩阵已锁定，安装待 sudo 授权（见 §3）。

## 3. 本机约束（Critical constraints）

| 约束 | 实测 | 影响与对策 |
|---|---|---|
| `sudo -n` | 不可用（`SUDO_NOPASS=NO`），用户 `dev` uid=1000 | `apt install` 需交互密码 → 本轮不执行，交由用户在有 sudo 的会话执行 §4 |
| WSL 根分区 | `/dev/sdd` 931G 可用 | 安装与构建**放 WSL 根分区**（`~/`、`/opt`） |
| `/mnt/c` | 238G 中仅余 6.7G（98% 占用） | **禁止**把 build 目录或依赖装到 `/mnt/c` |
| 项目路径 | 当前在 Windows 盘 `D:/forWorkbuddy/spatial-ai` | 真库验证前先 `git clone` 到 WSL 根分区，避免跨文件系统权限/性能问题 |

## 4. 安装命令（在 WSL 内，需 sudo）

```bash
sudo apt-get update
sudo apt-get install -y \
  build-essential cmake \
  libceres-dev libgtsam-dev libeigen3-dev libboost-all-dev

# 核对锁定版本是否命中
apt-cache policy libceres-dev libgtsam-dev libeigen3-dev libboost-all-dev \
  | grep -E '^[a-z]|Candidate:'
```

## 5. 验证命令（装完即验证）

```bash
# 5.1 头文件与库就位
ls /usr/include/ceres/ceres.h /usr/include/gtsam/gtsam.h

# 5.2 把项目克隆到 WSL 根分区（勿用 /mnt/[cd]）
git clone <your-origin> ~/spatial-ai && cd ~/spatial-ai

# 5.3 默认零依赖构建回归（必须保持绿）
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j
ctest --test-dir build --output-on-failure

# 5.4 真库后端构建（不再用桩头文件）
cmake -S . -B build-real \
  -DCMAKE_BUILD_TYPE=Release \
  -DSPATIALAI_WITH_CERES=ON \
  -DSPATIALAI_WITH_GTSAM=ON
cmake --build build-real -j
ctest --test-dir build-real --output-on-failure

# 5.5 确认配置摘要打印 Ceres/GTSAM 已发现，且后端选择测试通过
grep -iE 'ceres|gtsam' build-real/CMakeCache.txt | head
```

预期：§5.3 与 §5.4 的 CTest 全绿；配置摘要显示 `SPATIALAI_HAS_CERES=ON` / `SPATIALAI_HAS_GTSAM=ON`；
`make_pose_graph_solver()` 优先级为 GTSAM > Ceres > 内置。结果回填到 [decisions.md](decisions.md) D1。

## 6. 坑表（Pitfalls）

| 坑 | 表现 | 对策 |
|---|---|---|
| GTSAM 4.2 需 C++17 | 旧 `-std=c++14` 编译失败 | 项目已用 `cxx_std_17`，勿在下游降级 |
| Eigen/Boost 混源 ABI 冲突 | 同时用 apt 与 conan/vcpkg 的头导致链接错 | 单一来源：真库验证统一用 apt 同源包 |
| Ceres 2.x vs 1.14 API 差异 | 旧教程的 API 在新版废弃 | 以本机 2.2.0 头文件为准，不照搬 CSDN 的 1.14 代码 |
| MSVC C4819 | Windows 代码页 936 下中文注释告警 | 已由 `compile_options` 的 `/utf-8` 消除；WSL GCC 无此问题 |
| `--coverage` 在 MSVC 无效 | Windows 上覆盖率构建失败 | 覆盖率验证用 GCC/WSL（见 [build.md](build.md)） |
| C 盘空间不足 | `/mnt/c` 98% 占用 | 所有构建/依赖落 WSL 根分区 |
| 跨文件系统编译慢 | 在 `/mnt/d` 上 build 权限/性能差 | 先 clone 到 `~/spatial-ai` 再构建 |

## 7. 与 roadmap 的关系

- 本矩阵是 [decisions.md](decisions.md) D1 与 [sprints.md](sprints.md) S0 的核心交付物。
- §5 验证通过后，接缝 `PoseGraphSolver` 具备达 L1 的真实库证据，S1/S2 方可进入价值验证。
- CSDN 文中的版本号（Ubuntu 20.04 / Ceres 1.14 / GTSAM 4.0.3）是其 2021 年场景经验，
  本文按本机 C++17 工具链重新定矩阵，仅沿用「先锁版本、再写代码、装完即验证」的纪律。
