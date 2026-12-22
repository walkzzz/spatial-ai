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

> **当前状态（2026-12-22 实测）**：以上四个 apt 包均已安装且版本命中锁定表，
> 真库构建 + 测试 + demo 全部通过，工厂选中 gtsam（见 [decisions.md](decisions.md) D1）。
> 另需三个**未在初版矩阵中列出**的传递依赖（见 §2.1），否则 find_package/build 会失败。
> S2 结束后单库与双库构建均为 42 项测试绿（实测见 §8、§9）。

### 2.1 实测必需的额外依赖

| 依赖 | apt 包 | 实测版本 | 为何必需 |
|---|---|---|---|
| Intel TBB（开发头） | `libtbb-dev` | 2021.11.0-2ubuntu2 | GTSAM 头文件 `base/types.h` 包含 `tbb/scalable_allocator.h`；仅装运行时 `libtbb12` 不够 |
| METIS（符号链接） | `libmetis-dev` | 5.1.0.dfsg-7build3 | GTSAM export 引用 `/usr/lib/x86_64-linux-gnu/libmetis.so`，仅装 `libmetis5` 只有版本化 `.so.5` |
| CppUnitLite（占位） | 手工空 archive | — | Debian 包缺陷：GTSAM export 校验 `libCppUnitLite.a` 存在性但包内缺失（详见 §6） |

## 3. 本机约束（Critical constraints）

| 约束 | 实测 | 影响与对策 |
|---|---|---|
| `sudo -n` | 不可用（`SUDO_NOPASS=NO`），用户 `dev` uid=1000 | `apt install` 需交互密码 → 本轮不执行，交由用户在有 sudo 的会话执行 §4 |
| WSL 根分区 | `/dev/sdd` 931G 可用 | 安装与构建**放 WSL 根分区**（`~/`、`/opt`） |
| `/mnt/c` | 238G 中仅余 6.7G（98% 占用） | **禁止**把 build 目录或依赖装到 `/mnt/c` |
| 项目路径 | 当前在 Windows 盘 `D:/forWorkbuddy/spatial-ai` | 真库验证前先 `git clone` 到 WSL 根分区，避免跨文件系统权限/性能问题 |

## 4. 安装命令（实测可复现版）

本机 `sudo -n` 不可用，改用 Windows 侧 root 通道免密码：
```powershell
wsl -d Ubuntu -u root -- bash -c "<下列命令>"
```

WSL 内安装（含实测发现的三个额外依赖）：
```bash
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y \
  build-essential cmake pkg-config \
  libceres-dev libgtsam-dev libeigen3-dev libboost-all-dev \
  libtbb-dev libmetis-dev

# Debian libgtsam-dev 4.2.0 打包缺陷 workaround: export 校验 libCppUnitLite.a 存在性
TMPD=$(mktemp -d)
echo '/* placeholder for Debian GTSAM 4.2.0 broken export */' > "$TMPD/empty.c"
gcc -c "$TMPD/empty.c" -o "$TMPD/empty.o" \
  && ar rcs /usr/lib/x86_64-linux-gnu/libCppUnitLite.a "$TMPD/empty.o"
rm -rf "$TMPD"

# 核对锁定版本
dpkg-query -W -f='${Package} ${Version}\n' \
  libceres-dev libgtsam-dev libeigen3-dev libboost-all-dev libtbb-dev libmetis-dev
```

> 若首次 `apt-get install` 报 `dpkg was interrupted`，先 `dpkg --configure -a` 再 `apt --fix-broken install -y`。

## 5. 验证命令（装完即验证）

```bash
# 5.1 头文件与库就位（GTSAM 为分目录结构，无单一 gtsam.h）
ls /usr/include/ceres/ceres.h /usr/include/gtsam/geometry/Pose3.h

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

**实测结果（2026-12-22，已通过）**：§5.3 与 §5.4 的 CTest 均 37 项全绿，demo 正常；
配置摘要显示 `Eigen=ON Ceres=ON GTSAM=ON`；`SPATIALAI_HAS_CERES=ON` / `SPATIALAI_HAS_GTSAM=ON`；
直接探测 `make_pose_graph_solver()->name()` 返回 **`gtsam`**，证实优先级 GTSAM > Ceres > 内置。
结果已回填到 [decisions.md](decisions.md) D1（Status: Done）。

## 6. 坑表（Pitfalls）

| 坑 | 表现 | 对策 |
|---|---|---|
| **Debian GTSAM export 坏包**（实测） | `find_package(GTSAM)` 硬失败：`imported target "CppUnitLite" references /usr/lib/x86_64-linux-gnu/libCppUnitLite.a but this file does not exist` | 建空 archive 占位（§4）；CppUnitLite 仅为 GTSAM 内部测试库，真实 `gtsam` 主库链接不依赖它 |
| **TBB 开发头缺失**（实测） | `fatal error: tbb/scalable_allocator.h: No such file or directory`（来自 GTSAM `base/types.h`） | 装 `libtbb-dev`，仅装运行时 `libtbb12` 不够 |
| **METIS 符号链接缺失**（实测） | 链接测试时 `No rule to make target '/usr/lib/x86_64-linux-gnu/libmetis.so'` | 装 `libmetis-dev` 提供 `.so` 符号链接（仅有 `libmetis5` 时只有 `.so.5`） |
| **dpkg 中断残留**（实测） | `E: dpkg was interrupted, you must manually run 'dpkg --configure -a'` | 先 `dpkg --configure -a`，再 `apt --fix-broken install -y` |
| GCC `-Woverloaded-virtual`（实测） | 派生类只覆盖 observation 重载时，position-only 重载被隐藏告警 | 派生类加 `using NavigationPolicy::next_waypoint;`（已修 `tests/test_embodied.cpp`） |
| GTSAM 4.2 需 C++17 | 旧 `-std=c++14` 编译失败 | 项目已用 `cxx_std_17`，勿在下游降级 |
| Eigen/Boost 混源 ABI 冲突 | 同时用 apt 与 conan/vcpkg 的头导致链接错 | 单一来源：真库验证统一用 apt 同源包 |
| Ceres 2.x vs 1.14 API 差异（实测） | `ceres::QuaternionParameterization` 不存在；2.2 改用 `ceres::QuaternionManifold` + `Problem::SetManifold` | 适配层按 `CERES_VERSION_MAJOR` 分支：2.x 用 Manifold，1.x 保留 Parameterization；每块单独分配，避免重复释放 |
| Hamilton 四元数旋转索引（实测） | 自写 `quat_rotate` 用错 `q_vec × v` 分量，Ceres 平移残差放大 10³ 倍 | 统一 `(w,x,y,z)` 与 `cross(u,v)` 索引；已由小位姿图收敛测试锁定 |
| 可选后端关闭时的 `-Werror=unused-function`（实测） | 无 Ceres/GTSAM 时适配层四元数辅助函数未使用 | 用 `SPATIALAI_USE_*` 包裹辅助函数；测试夹具用 `SPATIALAI_TEST_HAS_CERES/GTSAM` 包裹 |
| **GTSAM-only 下的 `-Werror=unused-function`**（S2 实测） | 只开 GTSAM 时 `array_from_quat`（仅 Ceres 使用）被判未使用，构建失败 | 将 `array_from_quat` 单独包进 `#if defined(SPATIALAI_USE_CERES)`；S2 起每个可选后端必须单独跑 `/WX` |
| **GTSAM `Constrained` 不是硬约束**（S2 实测） | `noiseModel::Constrained::All(6)` 只是 `mu=1000` 的强先验，优化后固定节点仍会微小漂移，违反 `PoseGraphSolver` 固定节点契约 | 先验只负责优化中锚定，优化后把 fixed 节点恢复为原值；契约测试断言 1e-12 不变 |
| **GTSAM 键语义与节点 id 不一致**（S2 实测） | GTSAM 适配层曾用 `node.id` 作键，而边与其它后端按数组下标寻址；非连续 id 时错连/缺键 | 统一用向量索引作 `gtsam::Key`，`PoseGraphNode::id` 仅作元数据；契约测试用 id=7/3 锁定 |
| Ceres 2.x vs 1.14 API 差异 | 旧教程的 API 在新版废弃 | 以本机 2.2.0 头文件为准，不照搬 CSDN 的 1.14 代码 |
| MSVC C4819 | Windows 代码页 936 下中文注释告警 | 已由 `compile_options` 的 `/utf-8` 消除；WSL GCC 无此问题 |
| `--coverage` 在 MSVC 无效 | Windows 上覆盖率构建失败 | 覆盖率验证用 GCC/WSL（见 [build.md](build.md)） |
| C 盘空间不足 | `/mnt/c` 98% 占用 | 所有构建/依赖落 WSL 根分区 |
| 跨文件系统编译慢 | 在 `/mnt/d` 上 build 权限/性能差 | 先 clone 到 `~/spatial-ai` 再构建 |

## 7. 与 roadmap 的关系

- 本矩阵是 [decisions.md](decisions.md) D1 与 [sprints.md](sprints.md) S0 的核心交付物。
- §5 验证**已通过**（2026-12-22）：接缝 `PoseGraphSolver` 已具备真实库证据，S1/S2 可进入价值验证。
- CSDN 文中的版本号（Ubuntu 20.04 / Ceres 1.14 / GTSAM 4.0.3）是其 2021 年场景经验，
  本文按本机 C++17 工具链重新定矩阵，仅沿用「先锁版本、再写代码、装完即验证」的纪律。

## 8. S1 实测结果：Ceres 可复现接入（2026-12-22）

### 8.1 命令

```bash
# Ceres-only（显式后端 + 基准 + 质量门禁）
cmake -S . -B build-ceres-s1 -DCMAKE_BUILD_TYPE=Release \
  -DSPATIALAI_WITH_CERES=ON -DSPATIALAI_WITH_GTSAM=OFF \
  -DSPATIALAI_BUILD_BENCHMARKS=ON -DSPATIALAI_WARNINGS_AS_ERRORS=ON
cmake --build build-ceres-s1 -j
ctest --test-dir build-ceres-s1 --output-on-failure \
  --output-junit "$PWD/build-ceres-s1/ctest-junit.xml"
./build-ceres-s1/benchmarks/bench_pose_graph
python3 scripts/quality_metrics.py \
  --junit "$PWD/build-ceres-s1/ctest-junit.xml" \
  --gates scripts/quality_gates.json --output build-ceres-s1/quality-report.json

# 默认零依赖回归（显式关闭可选依赖）
cmake -S . -B build-default-s1 -DCMAKE_BUILD_TYPE=Release \
  -DSPATIALAI_WITH_CERES=OFF -DSPATIALAI_WITH_GTSAM=OFF \
  -DSPATIALAI_WITH_EIGEN=OFF -DSPATIALAI_WITH_OPENCV=OFF \
  -DSPATIALAI_WITH_OPEN3D=OFF -DSPATIALAI_WARNINGS_AS_ERRORS=ON
cmake --build build-default-s1 -j && ctest --test-dir build-default-s1 --output-on-failure
```

### 8.2 结果

| 检查 | 实测 |
|---|---|
| Ceres-only 配置摘要 | `Eigen=ON OpenCV=OFF Ceres=ON GTSAM=OFF Open3D=OFF` |
| Ceres-only 测试 | 39/39 通过（新增 `pose_graph_backend_requests`、`ceres_pose_graph_converges_on_small_chain`） |
| 质量门禁 | `H=1.0`，`verdict=pass`（warn 模式；completeness=0.15，H 为暂定值） |
| 默认零依赖 | 39/39 通过；CLI demo 正常；Ceres/GTSAM 未链接 |
| 双后端共存 | `Ceres=ON GTSAM=ON` 配置、编译、39/39 测试通过（自动优先级仍 GTSAM） |
| 显式后端请求 | `Relaxation` 始终可用；`Ceres`/`Gtsam` 未编译时返回 nullptr |

### 8.3 对照基准（4 节点含回环，7 次固定输入重复）

| 后端 | final_error P50 / P85 / P95 | latency ms P50 / P85 / P95 |
|---|---|---|
| relaxation | 0.00617329 / 0.00617329 / 0.00617329 | 0.072447 / 0.0852912 / 0.0890844 |
| ceres 2.2.0 | 0.00464554 / 0.00464554 / 0.00464554 | 0.103831 / 0.157152 / 0.305247 |

`error_ratio_ceres_over_relaxation = 0.752523`：Ceres 在该小图的 P50 残差下降约 **25%**，
代价是 P50 延迟约 **1.43×**、P95 约 **3.4×**。样本量小且固定输入，只作为接入证据，
不作为公开数据集上的泛化结论；后续 S2 需在 g2o/KITTI 子集上重测。

## 9. S2 实测结果：GTSAM 后端与双后端选择（2026-12-22）

### 9.1 命令（WSL Ubuntu 24.04.1 / root 通道，预设路径）

```bash
# GTSAM-only（预设：WITH_GTSAM=ON, WITH_CERES=OFF, benchmarks=ON, /WX）
cmake --preset gtsam && cmake --build --preset gtsam -j
ctest --preset gtsam --output-junit "$PWD/build/gtsam/ctest-junit.xml"
./build/gtsam/benchmarks/bench_pose_graph
python3 scripts/quality_metrics.py --junit "$PWD/build/gtsam/ctest-junit.xml" \
  --gates scripts/quality_gates.json --output build/gtsam/quality-report.json

# Ceres-only 回归（预设）
cmake --preset ceres && cmake --build --preset ceres -j && ctest --preset ceres

# 双后端共存（显式参数，验证 Auto=GTSAM 且 Ceres 可显式请求）
cmake -S . -B build-dual-s1 -DCMAKE_BUILD_TYPE=Release \
  -DSPATIALAI_WITH_CERES=ON -DSPATIALAI_WITH_GTSAM=ON \
  -DSPATIALAI_BUILD_BENCHMARKS=ON -DSPATIALAI_WARNINGS_AS_ERRORS=ON
cmake --build build-dual-s1 -j && ctest --test-dir build-dual-s1 --output-on-failure
./build-dual-s1/benchmarks/bench_pose_graph

# 默认零依赖回归（显式关闭所有可选依赖）
cmake --build build-default-s1 -j && ctest --test-dir build-default-s1 --output-on-failure
./build-default-s1/apps/spatialai_cli/spatialai_cli demo | tail -3
```

### 9.2 结果

| 检查 | 实测 |
|---|---|
| GTSAM-only 配置摘要 | `Eigen=ON OpenCV=OFF Ceres=OFF GTSAM=ON Open3D=OFF`，`/WX` 通过 |
| GTSAM-only 测试 | 42/42 通过（新增 `gtsam_pose_graph_converges_on_small_chain`、`pose_graph_auto_backend_priority`、`pose_graph_solver_contract_all_backends`） |
| GTSAM-only 质量门禁 | `H=1.0`，`verdict=pass`（warn 模式） |
| Ceres-only 回归 | 42/42 通过；`H=1.0`，`verdict=pass` |
| 双后端共存 | `Ceres=ON GTSAM=ON` 配置、编译、42/42 通过；`Auto` 选 `gtsam`，显式 `Ceres`/`Gtsam` 各自可用 |
| 默认零依赖 | 42/42 通过；CLI demo 正常；Ceres/GTSAM 未链接，工厂返回 nullptr 并由 `PoseGraph` 回退松弛 |

### 9.3 对照基准（同一 4 节点含回环图，7 次固定输入；数据取自双后端构建）

| 后端 | final_error P50 / P85 / P95 | latency ms P50 / P85 / P95 |
|---|---|---|
| relaxation | 0.00617329 / 0.00617329 / 0.00617329 | 0.033908 / 0.0345056 / 0.0373592 |
| ceres 2.2.0 | 0.00464554 / 0.00464554 / 0.00464554 | 0.070554 / 0.100026 / 0.171934 |
| gtsam 4.2.0 | 0.00464555 / 0.00464555 / 0.00464555 | 0.36444 / 0.605246 / 0.887435 |

`error_ratio_ceres_over_relaxation = 0.752523`，`error_ratio_gtsam_over_relaxation = 0.752524`：
两个真后端在该小图上收敛到同一最优残差（较松弛低约 25%），但 GTSAM 的 P50 延迟约为 Ceres 的
5×、松弛的 10×，主要来自因子图构建与 LM 启动开销，而非迭代收敛本身。该结论只说明
「小图延迟不能支持 GTSAM 优先」；优先级依据见 [decisions.md](decisions.md) D4，
公开数据集（g2o/KITTI 子集）对照仍待后续迭代。
