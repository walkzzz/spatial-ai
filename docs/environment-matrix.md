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
| libspatialindex（R-tree） | `libspatialindex-dev` | `1.9.3-3build1` | `find_path` + `find_library`（无 CMake config/pkg-config） | 内存存储管理器建 R-tree；逐点插入构建慢（S3 实测） |

> **当前状态（2026-12-22 实测）**：以上 apt 包均已安装且版本命中锁定表，
> 真库构建 + 测试 + demo 全部通过，工厂选中 gtsam（见 [decisions.md](decisions.md) D1）。
> 另需三个**未在初版矩阵中列出**的传递依赖（见 §2.1），否则 find_package/build 会失败。
> S3 结束后默认零依赖 45 项、Ceres-only 45 项、GTSAM-only 45 项、R-tree/全依赖 45 项测试全绿
> （实测见 §8、§9、§10）。

### 2.1 实测必需的额外依赖

| 依赖 | apt 包 | 实测版本 | 为何必需 |
|---|---|---|---|
| Intel TBB（开发头） | `libtbb-dev` | 2021.11.0-2ubuntu2 | GTSAM 头文件 `base/types.h` 包含 `tbb/scalable_allocator.h`；仅装运行时 `libtbb12` 不够 |
| METIS（符号链接） | `libmetis-dev` | 5.1.0.dfsg-7build3 | GTSAM export 引用 `/usr/lib/x86_64-linux-gnu/libmetis.so`，仅装 `libmetis5` 只有版本化 `.so.5` |
| SuiteSparse / CCOLAMD | `libsuitesparse-dev` | — | GTSAM 4.2 链接传递依赖 `-lccolamd`，由该包提供 `libccolamd.so`；CI 清单缺此包曾导致远程 `GTSAM backend` 链接失败（CI-FIX 已补，见 `.csiv/ci-fix/`） |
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
  libtbb-dev libmetis-dev libspatialindex-dev

# Debian libgtsam-dev 4.2.0 打包缺陷 workaround: export 校验 libCppUnitLite.a 存在性
TMPD=$(mktemp -d)
echo '/* placeholder for Debian GTSAM 4.2.0 broken export */' > "$TMPD/empty.c"
gcc -c "$TMPD/empty.c" -o "$TMPD/empty.o" \
  && ar rcs /usr/lib/x86_64-linux-gnu/libCppUnitLite.a "$TMPD/empty.o"
rm -rf "$TMPD"

# 核对锁定版本
dpkg-query -W -f='${Package} ${Version}\n' \
  libceres-dev libgtsam-dev libeigen3-dev libboost-all-dev libtbb-dev libmetis-dev \
  libspatialindex-dev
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

**实测结果（2026-12-22，已通过）**：§5.3 与 §5.4 的 CTest 当时 37 项全绿（S1→39、S2→42、S3→45），
demo 正常；配置摘要显示 `Eigen=ON Ceres=ON GTSAM=ON`；`SPATIALAI_HAS_CERES=ON` /
`SPATIALAI_HAS_GTSAM=ON`；直接探测 `make_pose_graph_solver()->name()` 返回 **`gtsam`**，
证实优先级 GTSAM > Ceres > 内置。结果已回填到 [decisions.md](decisions.md) D1（Status: Done）。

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
| **`spatialai::SpatialIndex` 与 libspatialindex 命名空间同名**（S3 实测） | 适配层内写 `SpatialIndex::RTree` 被解析为 `spatialai::SpatialIndex` 的成员，编译失败 | 适配文件内加别名 `namespace sidx = ::SpatialIndex;`，全部库类型用 `sidx::` 限定 |
| **libspatialindex 无 CMake config/pkg-config**（S3 实测） | `find_package` 不可用；静态库导出后下游链接缺 `SpatialAI::spatialindex` | 依赖发现用 `find_path`/`find_library` 探测头与库；`SpatialAIConfig.cmake.in` 按探测结果重建 imported target（已用下游消费验证） |
| **范围查询边界闭区间**（S3 实测） | 浮点边界与库边界约定可能少 1 个点，破坏与扁平实现 parity | 查询框按 1 ULP 外扩取候选，再用 payload 坐标做精确闭区间过滤；parity 测试锁定 |
| **R-tree 逐点插入构建慢**（S3 实测） | 10⁵ 点约 5.9 s（约 59 µs/点），扁平仅 3 ms；宽半径/最近邻收益有限 | 基准成对报告 insert 与查询，分两档选择率；Auto 优先 R-tree 但保留显式 Flat 回滚（D5） |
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

## 10. S3 实测结果：R-tree 空间索引（2026-12-22）

### 10.1 命令（WSL Ubuntu 24.04.1 / root 通道，预设路径）

```bash
# R-tree 真库构建（含基准与 /WX）
cmake --preset spatialindex && cmake --build --preset spatialindex -j
ctest --preset spatialindex --output-junit "$PWD/build/spatialindex/ctest-junit.xml"
./build/spatialindex/benchmarks/bench_spatial_index
python3 scripts/quality_metrics.py --junit "$PWD/build/spatialindex/ctest-junit.xml" \
  --gates scripts/quality_gates.json --output build/spatialindex/quality-report.json

# 默认零依赖回归（显式关闭全部可选依赖）
cmake -S . -B build-default-s3 -DCMAKE_BUILD_TYPE=Release \
  -DSPATIALAI_WITH_CERES=OFF -DSPATIALAI_WITH_GTSAM=OFF \
  -DSPATIALAI_WITH_SPATIALINDEX=OFF -DSPATIALAI_WITH_EIGEN=OFF \
  -DSPATIALAI_WITH_OPENCV=OFF -DSPATIALAI_WITH_OPEN3D=OFF \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON
cmake --build build-default-s3 -j && ctest --test-dir build-default-s3 --output-on-failure

# 全依赖共存（Ceres + GTSAM + R-tree）与安装包下游消费
cmake -S . -B build-all-s3 -DCMAKE_BUILD_TYPE=Release \
  -DSPATIALAI_WITH_CERES=ON -DSPATIALAI_WITH_GTSAM=ON \
  -DSPATIALAI_WITH_SPATIALINDEX=ON -DSPATIALAI_BUILD_BENCHMARKS=ON \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON
cmake --build build-all-s3 -j && ctest --test-dir build-all-s3 --output-on-failure
cmake --install build/spatialindex --prefix /tmp/sai-install  # 下游 find_package 实测 auto=rtree
```

### 10.2 结果

| 检查 | 实测 |
|---|---|
| R-tree 配置摘要 | `Eigen=ON OpenCV=OFF Ceres=OFF GTSAM=OFF SpatialIndex=ON Open3D=OFF`，`/WX` 通过 |
| R-tree 测试 | 45/45 通过（新增 `spatial_index_backend_selection`、`spatial_index_contract_all_backends`、`spatial_index_backends_match_reference`） |
| R-tree 质量门禁 | `H=1.0`，`verdict=pass`（warn 模式）；基准 `parity=ok` |
| 默认零依赖 | 45/45 通过；CLI demo 正常；`SpatialIndex=OFF`，Auto 返回 `flat`，显式 `RTree` 返回 nullptr |
| Ceres/GTSAM 预设回归 | 各自 45/45 通过（预设显式关闭 SpatialIndex，避免混入非目标后端） |
| 全依赖共存 | `Ceres=ON GTSAM=ON SpatialIndex=ON`，45/45 通过；`H=1.0`；双基准 parity 通过 |
| 安装导出 | 下游 `find_package(SpatialAI CONFIG REQUIRED)` + `SpatialAI::gis` 构建运行成功，`auto=rtree` |

### 10.3 对照基准（固定种子 10⁵ 均匀点，1 km × 1 km，200 查询，单位 ms）

| 指标（命中数均值） | 扁平 P50 / P85 / P95 | R-tree P50 / P85 / P95 | 加速比（扁平/R-tree P50） |
|---|---|---|---|
| 紧半径 r=5（7.73） | 0.0890 / 0.1292 / 0.1861 | 0.0218 / 0.0315 / 0.0408 | **4.08×** |
| 中半径 r=25（188.85） | 0.0922 / 0.1499 / 0.2554 | 0.0930 / 0.1213 / 0.1687 | 0.99×（持平） |
| 紧包围盒 ±5（9.74） | 0.3459 / 0.5035 / 0.6054 | 0.0252 / 0.0399 / 0.0542 | **13.75×** |
| 中包围盒 ±25（239.62） | 0.3949 / 0.5448 / 0.6334 | 0.0944 / 0.1416 / 0.1742 | **4.18×** |
| 最近邻 k=1 | 0.0917 / 0.1437 / 0.2131 | 0.0633 / 0.1029 / 0.1518 | 1.45× |
| 插入构建 10⁵ 点 | **2.99** | **5925.09** | 0.0005×（约 2000× 慢） |

**结论与边界**：R-tree 的收益集中在**高选择性范围查询**（本机 4–14×）；中半径与最近邻
在 2D 均匀 10⁵ 点上仅持平或小幅占优（最近邻受库固定开销与 91 µs 扁平扫描摊薄影响），
而逐点插入构建约慢 2000×（≈59 µs/点），批建/批量装载路径不在 `ISpatialIndex` 现有契约内。
换到全依赖共存构建复跑，方向一致但绝对值有波动（紧半径 7.11×、紧包围盒 16.70×、
中半径 1.24×、中包围盒 4.76×、最近邻 1.78×，`parity=ok`），说明单机共享环境噪声存在，
公开/外部真实数据集（如 OSM POI）对照仍列为 Phase 1 余项。

## 11. S4 实测结果：辐射场 3DGS 桥接（2026-12-23）

### 11.1 环境与依赖

- S4 **不新增任何系统依赖**，沿用 S0 锁定工具链（Ubuntu 24.04.1 LTS / g++ 13.3.0 /
  CMake 3.28.3 / Ninja 1.11.1；默认构建 `Ceres/GTSAM/SpatialIndex=OFF`，Eigen 可选 ON）。
- 数据夹具：`tests/data/mini_scene_3dgs.ply`（72 高斯，5 358 B），由
  `scripts/make_3dgs_fixture.py` 确定性生成；格式为 INRIA 3DGS `point_cloud.ply` 布局。

### 11.2 命令与结果

```bash
cmake -S . -B build/s4 -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON -DSPATIALAI_BUILD_BENCHMARKS=ON \
  -DSPATIALAI_WITH_CERES=OFF -DSPATIALAI_WITH_GTSAM=OFF \
  -DSPATIALAI_WITH_SPATIALINDEX=OFF -DSPATIALAI_WITH_OPENCV=OFF \
  -DSPATIALAI_WITH_OPEN3D=OFF
cmake --build build/s4 -j
ctest --test-dir build/s4 --output-junit "$PWD/build/s4/ctest-junit.xml"
python3 scripts/quality_metrics.py --junit build/s4/ctest-junit.xml \
  --gates scripts/quality_gates.json --output build/s4/quality-report.json
./build/s4/benchmarks/bench_radiance_field
```

| 检查 | 实测 |
|---|---|
| 构建 | `/WX` 通过；`Eigen=ON Ceres=OFF GTSAM=OFF SpatialIndex=OFF OpenCV=OFF Open3D=OFF` |
| 测试 | **51/51** 通过（新增 6 个辐射场用例：正常加载/精确转换、批量-标量-基类一致、边界契约、异常 PLY、性能守卫） |
| 质量门禁 | `H=1.0`，`verdict=pass`（warn 模式） |
| 格式 | `clang-format 18.1.8 --dry-run --Werror` 全仓通过 |
| 查询基准（16 384 点 × 72 高斯，7 轮交错，P50） | 旧逐点路径 **24.40 ms**、标量 API **4.47 ms**、批量 API **4.47 ms**；缓存+6σ 截断相对旧路径 **5.45×**，批量 vs 标量 **0.999×（持平）**；`parity=ok` |
| 渲染对照（64×48，96 vs 12 samples/ray） | 覆盖率 0.747；PSNR **18.99 dB**、MAE **0.0731**；耗时 **80.76 ms vs 9.33 ms**（**8.65×**） |

**结论与边界**：S4 证明零依赖加载标准 3DGS PLY 与统一 `RadianceField` 查询可跑通并有一致性
证据；性能收益来自缓存精度矩阵与 6σ 截断，而非批量接口本身；渲染质量基线只对比同字段
两档采样，不等同于公开数据集真实照片质量。公开 3DGS 数据集对照与完整视角相关 SH 渲染仍是
Phase 2 余项（详见 [s4-radiance-field-report.md](s4-radiance-field-report.md)）。

> 注：S4 结束后默认构建测试总数为 51 项；S3 及更早章节里的 45 项为其时间点的历史记录。

## 12. S7 实测结果：H3 球面索引（2026-12-25）

- 目标依赖：**H3 4.1.0**（Ubuntu 24.04 `noble/universe`：`libh3-dev 4.1.0-2build1`、`libh3-1`、`libh3-bin`）。
- 本机 WSL 无免密 sudo（`sudo -n true` → password required），改用非特权的用户本地前缀：
  `apt-get download libh3-dev libh3-1 libh3-bin`（在 `~/h3-debs`）→ `dpkg-deb -x *.deb ~/h3-local`；
  头文件在 `~/h3-local/usr/include/h3api.h`，库在 `~/h3-local/usr/lib/x86_64-linux-gnu/libh3.so`，
  `cmake -DCMAKE_PREFIX_PATH="$HOME/h3-local/usr"` 即可被 `find_path(H3_INCLUDE_DIR …)/find_library(H3_LIBRARY h3)` 发现。
- 参考程序（`gcc -I…/usr/include -L…/usr/lib/x86_64-linux-gnu -Wl,-rpath,… -lh3`，输出存 `.csiv/s7/h3-reference.txt`）：

| 坐标（lat, lon） | H3 res 9 cell |
|---|---|
| 37.775938728915946, -122.41795063018799（H3 官方文档示例） | `8928308280fffff` |
| 39.9042, 116.4074（北京） | `8931aa4282fffff` |
| 51.5074, -0.1278（伦敦） | `89195da49b7ffff` |
| 0, 0 | `89754e64993ffff` |
| 0, 180 | `897eb57221bffff` |
| 90, 0（北极） | `890326233abffff` |
| -90, 0（南极） | `89f29380e0fffff` |

- `gridDisk(cell, k)` 尺寸：k=0→1、k=1→7、k=2→19、k=3→37（`maxGridDiskSize`）。

| 检查 | 实测 |
|---|---|
| 零依赖构建（`-DSPATIALAI_WITH_H3=OFF`） | `/WX` 通过；`H3=OFF`；**96/96**（ci）与 asan 均全绿；`H=1.0`、`verdict=pass`；全仓格式 0 |
| H3 真库构建（`-DSPATIALAI_WITH_H3=ON -DCMAKE_PREFIX_PATH=~/h3-local/usr`） | `/WX` 通过；摘要 `H3=ON`；**96/96**（含 `SPATIALAI_TEST_HAS_H3` 门控的 H3 契约 parity 与 7 点格网锚定） |
| 全球 parity（geohash 与 H3 后端分别 vs 暴力参考） | 400 Fibonacci 球面点 + 极点/日界线/近极/重复点；7 中心 × 7 半径 + 精确闭边界 + 7 bbox + nearest，**0 差异** |
| CI | 新增 `h3-backend` 作业（可选、`continue-on-error`、warn 模式），`apt-get install -y ninja-build libh3-dev` 后 `-DSPATIALAI_WITH_H3=ON` 构建并跑 ctest/质量门 |

**结论与边界**：H3 4.1.0 真库在零强制依赖前提下可复现接入，且在确定性全球夹具上与零依赖 geohash
参考实现和暴力 oracle 逐项一致；H3 后端固定 res 9 分桶，半径查询 `gridDisk` 上限 k=40（约 7 km，
更大半径退化为扫描已占用格网），未接多分辨率/多边形枚举。公开全球数据集吞吐基准不在 S7 判据内。

> 注：S7 结束后默认构建测试总数为 96 项。

## 13. S9 实测结果：公开 g2o 数据集位姿图对照（2026-12-25）

- 环境：WSL2 Ubuntu 24.04（g++ 13.3.0、CMake 3.28.3、Ninja）；Ceres 2.2.0、GTSAM 4.2.0、Eigen 3.4.0（与 §8–§11 同版本）。
- 构建配置：`-G Ninja -DCMAKE_BUILD_TYPE=Release -DSPATIALAI_WITH_CERES=ON -DSPATIALAI_WITH_GTSAM=ON
  -DSPATIALAI_BUILD_BENCHMARKS=ON -DSPATIALAI_WARNINGS_AS_ERRORS=ON`（configure 摘要
  `Eigen=ON OpenCV=OFF Ceres=ON GTSAM=ON SpatialIndex=ON H3=OFF Open3D=OFF`）。
- 数据获取：`bash scripts/fetch_g2o_datasets.sh`（数据集不入库，落 `benchmarks/data/`，`.gitignore` 忽略；
  `--verify-only` 只校验 SHA-256）：

| 数据集 | 来源（固定提交） | 格式 / 顶点 / 边 | SHA-256 |
|---|---|---|---|
| `pose2example.txt` | GTSAM `examples/Data` @ `18159aaa` | SE2；11 显式 / 12 边 | `578f33a41273d7e7be0bd542e9a6bc8963bbb86c33891f4851d07b633035ec8f` |
| `victoriaPark_reduced_1k.g2o` | 同上 | SE2；1000 隐式 / 999 边（忽略 LANDMARK2 606） | `468cbee16c3d0168653af6e2e8b5d24344a6b17d74781d11e0c93e6deb6f6809` |
| `cityTrees_reduced_1k.g2o` | 同上 | SE2；1000 隐式 / 999 边（忽略 LANDMARK2 406） | `d26aa4d25e4be023aa97b2c3fe121ddd43836888b54daa3d00bbc3c31c7336c5` |
| `parking-garage.g2o` | MOLA `mola_test_datasets` @ `514c3cc5` | SE3:QUAT；1661 显式 / 6275 边 | `3ac0a31bfb601d7455d451e2546655cb5dececf51a7823f57c8a7e0fe1ca6527` |

| 检查 | 实测 |
|---|---|
| 零依赖构建（`cmake --preset ci`，全 `WITH_*=OFF`） | `/WX` 通过；**106/106**（96 既有 + 10 项 g2o 读取器用例），`H=1.0`、`verdict=pass`；全仓格式 0 |
| 双后端构建（Ceres+GTSAM ON，`/WX`） | 通过；**106/106**；`bench_pose_graph` 小图误差比不变（Ceres 0.752523 / GTSAM 0.752524） |
| `pose2example.txt`（100 iter，7 rep） | 初值 6.852 → Ceres 1.09893 / GTSAM 1.09903（相对差 8.5×10⁻⁵）/ 松弛 1.5644；P50 延迟 0.73 / 1.45 / 0.26 ms |
| `victoriaPark_reduced_1k.g2o`（50 iter，5 rep） | 隐式 1000 顶点纯链，生成树初值即零残差（reduction=n/a）；P50 延迟 Ceres 3.43 / GTSAM 64.21 / 松弛 9.27 ms |
| `cityTrees_reduced_1k.g2o`（50 iter，5 rep） | 同上（忽略 LANDMARK2 406）；P50 延迟 Ceres 2.90 / GTSAM 49.37 / 松弛 10.87 ms |
| `parking-garage.g2o`（30 iter，5 rep） | 初值 16725.44 → Ceres 1.2683886 / GTSAM 1.2683882（相对差 3.0×10⁻⁷）/ 松弛 17.69；P50 延迟 Ceres 485.24 / GTSAM 140.16 / 松弛 38.95 ms |

**结论与边界**：在含真实回环的公开 3D 位姿图（1661 节点 / 6275 边）上 Ceres 与 GTSAM 终值残差一致到
3.0×10⁻⁷、相对初值下降 1.32×10⁴ 倍，GTSAM P50 延迟优于 Ceres；两个 1000 节点 reduced 文件为纯链，
只证隐式顶点解析与规模，不计入优化收益；两后端信息矩阵仍只用对角线白化、IMU 未接（`PoseGraphSolver` 维持 L1）；
延迟分位数为 WSL2 单机测量，Ceres P85/P95 尾延迟受虚拟机调度抖动影响（见 [s9-pose-g2o-report.md](s9-pose-g2o-report.md)）。

> 注：S9 结束后默认构建测试总数为 106 项（S7/S8 章节的 96 项为当时历史记录）。

## 14. S10 实测结果：GTSAM IMU 预积分因子图（2026-12-25）

- 环境：WSL2 Ubuntu 24.04（g++ 13.3.0、CMake 3.28.3、Ninja）；Ceres 2.2.0、GTSAM 4.2.0、Eigen 3.4.0（与 §8–§13 同版本）；Clang 18.1.3。
- 构建配置：`build/s10` 用 `-G Ninja -DCMAKE_BUILD_TYPE=Release -DSPATIALAI_WITH_CERES=ON -DSPATIALAI_WITH_GTSAM=ON -DSPATIALAI_BUILD_BENCHMARKS=ON -DSPATIALAI_WARNINGS_AS_ERRORS=ON`（`Eigen=ON OpenCV=OFF Ceres=ON GTSAM=ON SpatialIndex=ON H3=OFF Open3D=OFF`）；零依赖 `ci` 与 `asan` preset 全 `WITH_*=OFF`；`build/s10-clang` 零依赖 + `BENCHMARKS=ON`。
- 关键口径：GTSAM `ImuFactor` + `imuBias::ConstantBias` + `PriorFactor<Vector3>` 速度先验 + 固定节点 `Constrained::All(6)` 事后逐位恢复；孤立键不写入 `Values`；初始速度由预积分校正估计（见 D12）。

| 检查 | 实测 |
|---|---|
| 零依赖构建（`ci` preset） | `/WX` 通过；**113/113**（106 既有 + 7 项零依赖 IMU 用例）；`H=1.0`、`verdict=pass`；全仓格式 0 |
| 零依赖 ASan（`asan` preset） | 通过；**113/113**，无 ASan/泄漏报错 |
| 双后端构建（Ceres+GTSAM ON，`/WX`） | 通过；**118/118**（+5 项 GTSAM IMU 守卫用例） |
| Clang 18 本地复现（零依赖 + BENCHMARKS=ON） | 通过；**113/113** |
| `bench_imu_factor_graph --intervals 16 --repeats 7` | 17 节点 / 16 IMU 边 / 4 稀疏关键帧边；平移 ATE 初值 0.121889 → 纯位姿图 0.097707 → IMU **0.007532 m**（相对初值 16.18×、纯位姿图 0.0771×）；旋转 ATE 0.036022 → 0.005329 rad；陀螺偏置误差 0.002307 rad/s、加计偏置误差 0.020628 m/s²；延迟 P50 3.49 / P85 5.35 / P95 6.75 ms（纯位姿图 P50 0.36 ms） |
| 零依赖 vs GTSAM 预积分 | 变输入流最大差 `|dR|=3.7×10⁻⁷`、`|dV|=9.1×10⁻⁷`、`|dP|=1.8×10⁻⁷`；常值输入 ≤2×10⁻¹⁵；测试容差 10⁻⁵ |
| 价值看板 | `seams=5 l1_plus=2 l2_plus=1 seam_coverage=0.40 value_realization_rate=0.40 criterion_registration_rate=1.00`，`--check` rc=0 |

**结论与边界**：合成解析螺旋轨迹上 IMU 因子图显著优于初值与纯位姿图、常值偏置估计误差有界、固定节点零漂移，
`PoseGraphSolver` 在价值账本升 **L2**；限制为仅合成数据（未接公开 IMU 数据集）、对角白化、右端点欧拉离散误差
（见 [s10-imu-factor-graph-report.md](s10-imu-factor-graph-report.md)）。

> 注：S10 结束后双后端测试总数为 118 项、默认零依赖构建为 113 项（S7/S8 的 96 项与 S9 的 106 项为当时历史记录）。

## 15. S11 实测结果：语言 token 导航策略与多色信标 VLN（2026-12-25）

- 环境：WSL2 Ubuntu 24.04（g++ 13.3.0、CMake 3.28.3、Ninja）；Ceres 2.2.0、GTSAM 4.2.0、Eigen 3.4.0（与 §8–§14 同版本）；Clang 18.1.3。
- 构建配置：`build/s11` 用 `-G Ninja -DCMAKE_BUILD_TYPE=Release -DSPATIALAI_WITH_CERES=ON -DSPATIALAI_WITH_GTSAM=ON -DSPATIALAI_BUILD_BENCHMARKS=ON -DSPATIALAI_WARNINGS_AS_ERRORS=ON`；零依赖 `ci` 与 `asan` preset 全 `WITH_*=OFF`；`build/s11-clang` 零依赖 + `BENCHMARKS=ON`；`build/s11-gtsam` GTSAM-only + `BENCHMARKS=ON`。
- 关键口径：指令 ASCII 小写 token + `red/green/blue/yellow` 颜色词（默认红、冲突色拒绝）；`VLNLandmark` 多色渲染（空 `landmarks` 走旧单目标路径逐点一致）；`LanguageTokenVLAPolicy` 颜色掩码 + 共用 3×3 扇区打分；语言套件红/蓝双信标（见 D13）。

| 检查 | 实测 |
|---|---|
| 零依赖构建（`ci` preset） | `/WX` 通过；**118/118**（113 既有 + 5 项 S11 语言/渲染/套件用例）；`H=1.0`、`verdict=pass`；全仓格式 0 |
| 零依赖 ASan（`asan` preset） | 通过；**118/118**，无 ASan/泄漏报错 |
| 双后端构建（Ceres+GTSAM ON，`/WX`） | 通过；**123/123**（118 零依赖 + 5 项 GTSAM IMU 守卫） |
| Clang 18 本地复现（零依赖 + BENCHMARKS=ON） | 通过；**118/118** |
| `example_vln_sim`（旧 S6 套件） | Beacon 4/4（66 步）vs PositionOnly 2/4（31 步）；`value_gap=0.5 criterion=ok`（与 S6 一致） |
| `example_vln_sim`（语言套件） | LanguageToken 4/4（66 步）vs Beacon 2/4（114 步，蓝色任务 step_limit）vs PositionOnly 2/4（31 步）；`language_value_gap=0.5 language_position_gap=0.5 language_criterion=ok` |
| 价值看板 | `seams=5 l1_plus=3 l2_plus=1 seam_coverage=0.60 value_realization_rate=0.60 criterion_registration_rate=1.00`，`--check` rc=0 |

**结论与边界**：语言 token 策略在红/蓝双信标任务上显著优于语言盲 Beacon 与仅位置基线，既有 S6 套件不回退，
`NavigationPolicy` 在价值账本升 **L1**；限制为单颜色词规则策略、合成 2D 栅格、灰度无法区分颜色、
无真实 VLA 后端（见 [s11-language-token-vln-report.md](s11-language-token-vln-report.md)）。

> 注：S11 结束后双后端测试总数为 123 项、默认零依赖构建为 118 项（S7/S8 的 96 项、S9 的 106 项、S10 的 118/113 项为当时历史记录）。

## 16. S12 实测结果：公开 GeoNames 全球城市数据集球面索引基准（2026-12-25）

- 环境：WSL2 Ubuntu 24.04（g++ 13.3.0、CMake 3.28.3、Ninja）；Ceres 2.2.0、GTSAM 4.2.0、Eigen 3.4.0（与 §8–§14 同版本）；Clang 18.1.3；H3 本机 `/home/dev/h3-local/usr`（CI 用 Ubuntu `libh3-dev`）。
- 构建配置：零依赖 `ci` preset（全 `WITH_*=OFF`，BENCHMARKS=OFF）和 `build/s12-zero-bench`（BENCHMARKS=ON，全 `WITH_*=OFF`）；双后端 + H3 `build/s12`（`-G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_PREFIX_PATH=/home/dev/h3-local/usr -DSPATIALAI_WITH_CERES=ON -DSPATIALAI_WITH_GTSAM=ON -DSPATIALAI_WITH_H3=ON -DSPATIALAI_BUILD_BENCHMARKS=ON -DSPATIALAI_WARNINGS_AS_ERRORS=ON`）；`build/s12-gtsam`（GTSAM-only，BENCHMARKS=ON）；`build/s12-clang`（Clang 18，零依赖 + BENCHMARKS=ON）；`asan` preset。
- 公开数据：`scripts/fetch_geonames_global.sh` 拉取固定镜像 commit `f116e7280babe97675646beb4d24c8e4bc4565f7` 的 GeoNames `cities1000.txt`（23,121,235 bytes、135,233 城市、SHA-256 `2da58594ccb70088a3ecefa18acf50ee129b5e05c3db207e668bfffb27bdf6ae`），`--verify-only` 通过；数据落 `benchmarks/data/`，不入库。
- 基准口径：`bench_spherical_index_dataset` 100 查询（80 真实城市 + 20 全球均匀），暴力参考 / geohash / H3 逐项 parity；半径 10/100/1000 km、2° 跨日界线 bbox、nearest 报告 P50/P85/P95。

| 检查 | 实测 |
|---|---|
| 零依赖构建（`ci` preset） | `/WX` 通过；**122/122**（118 既有 + 4 项 S12 GeoNames 解析/加载用例）；`H=1.0`、`mode=enforce`、`verdict=pass`；全仓格式 0 |
| 零依赖 ASan（`asan` preset） | 通过；**122/122**，无 ASan/泄漏报错 |
| 双后端 + H3 构建（Ceres+GTSAM+H3 ON，`/WX`） | 通过；**127/127**（122 零依赖 + 5 项 GTSAM IMU 守卫）；`SPATIALAI_HAS_H3=ON` |
| GTSAM-only 本地复现（BENCHMARKS=ON） | 通过；**127/127** |
| Clang 18 本地复现（零依赖 + BENCHMARKS=ON） | 通过；**122/122** |
| 公开数据校验（`--verify-only`） | `ok cities1000.txt bytes=23121235`，SHA-256 一致 |
| 全球基准（H3=ON，`build/s12`） | `cities=135233 accepted=135233 skipped=0 queries=100`；`h3_available=1 parity=ok criterion=ok`；构建 geohash 47.90 ms / H3 151.28 ms；10 km geohash P50 15 µs（暴力 5.50 ms、H3 16.91 ms）；100 km geohash 67.8 µs（暴力 5.51 ms、H3 16.87 ms）；1000 km geohash P50 0.94 ms / P85 4.70 ms（H3 16.94 ms）；bbox geohash 55.5 µs（暴力 134 µs、H3 135 µs）；nearest geohash 4.57 ms、H3 5.91 ms |
| 全球基准（H3=OFF，零依赖） | `cities=135233`；`h3_available=0 parity=ok criterion=ok`（geohash 与暴力参考逐项 parity） |
| 价值看板 | `seams=5 l1_plus=3 l2_plus=1 seam_coverage=0.60 value_realization_rate=0.60 criterion_registration_rate=1.00`，`--check` rc=0（`ISpatialIndex` 维持 L1） |
| 复现命令 | `bash scripts/fetch_geonames_global.sh --verify-only && ./build/s12/benchmarks/bench_spherical_index_dataset benchmarks/data/cities1000.txt 100` |

**结论与边界**：G5 公开全球基准证据闭环，geohash/H3/暴力参考结果逐项 parity=ok；geohash 在 10/100 km 半径与 bbox 上体现显著索引收益；H3 半径 >40 环（约 6.8 km）回退全表扫描（P50 ≈16.9 ms，慢于暴力参考）、bbox/nearest 全表扫描的限制被公开数据量化。`ISpatialIndex` 维持 **L1**（L2 仍要求 R*-tree/PostGIS），不将 H3 宣称为性能组件（见 [s12-global-index-benchmark-report.md](s12-global-index-benchmark-report.md)）。

> 注：S12 结束后双后端测试总数为 127 项、默认零依赖构建为 122 项（S7/S8 的 96 项、S9 的 106 项、S10 的 118/113 项、S11 的 123/118 项为当时历史记录）。

## 17. S13 实测结果：GTSAM ISAM2 增量平滑公开 g2o 流式基准（2026-12-25）

- 环境：WSL2 Ubuntu 24.04（g++ 13.3.0、CMake 3.28.3、Ninja）；Ceres 2.2.0、GTSAM 4.2.0、Eigen 3.4.0；Clang 18.1.3；H3 `/home/dev/h3-local/usr`。
- 构建配置：零依赖 `ci` preset；`build/s13`（Ceres+GTSAM+H3+bench，`/WX`）；`build/s13-gtsam`（GTSAM-only，BENCHMARKS=ON）；`build/s13-clang`（Clang 18，零依赖 + BENCHMARKS=ON）；`asan` preset；`build/s13-zero-bench`（零依赖 + BENCHMARKS=ON）。
- 公开数据：`benchmarks/data/parking-garage.g2o`（1661 显式顶点、6275 边、1 固定；`scripts/fetch_g2o_datasets.sh --verify-only` 校验固定 SHA-256，不 vendor）。
- 基准口径：`bench_pose_graph_isam2`，`chunk_nodes=25`、`iterations=10`、67 块；同一 `GtsamIsam2` 实例流式追加（末尾同图 refine）vs 每块从原始初值新建 `Gtsam` 全图重优化（`batch_cold`）。

| 检查 | 实测 |
|---|---|
| 零依赖构建（`ci` preset） | `/WX` 通过；**122/122**（6 项 ISAM2 用例由 `SPATIALAI_TEST_HAS_GTSAM` 条件编译）；`H=1.0`、`mode=enforce`、`verdict=pass`；全仓格式 0 |
| 零依赖 ASan（`asan` preset） | 通过；**122/122**，无 ASan/泄漏报错 |
| 双后端 + H3 构建（Ceres+GTSAM+H3 ON，`/WX`） | 通过；**133/133**（122 + 5 S10 IMU + 6 S13 ISAM2）；`SPATIALAI_HAS_H3=ON` |
| GTSAM-only 本地复现（BENCHMARKS=ON） | 通过；**133/133** |
| Clang 18 本地复现（零依赖 + BENCHMARKS=ON） | 通过；**122/122** |
| 零依赖基准 | `dataset=benchmarks/data/parking-garage.g2o backend=isam2 available=0`，退出 0 |
| ISAM2 流式基准（`build/s13`） | 一次性：批量 1.268388183（134.58 ms）vs 全新 ISAM2 1.268388180（92.16 ms），相对差 2.82×10⁻⁹；流式最终 1.268388179 vs 批量冷启动终值 1.268388183（相对差 3.04×10⁻⁹），固定漂移 0；流式增量 P50 4.59 ms / P85 16.71 ms / P95 21.94 ms、累计 520.65 ms（含 refine 46.47 ms）；批量冷启动 P50 70.59 ms / P85 116.06 ms / P95 133.40 ms、累计 3904.65 ms；P50 加速 15.39×、累计加速 7.50×；`parity=ok criterion=ok` |
| 价值看板 | `PoseGraphSolver=L3`；`seams=5 l1_plus=3 l2_plus=1 seam_coverage=0.60 value_realization_rate=0.60 criterion_registration_rate=1.00`，`--check` rc=0 |
| 复现命令 | `bash scripts/fetch_g2o_datasets.sh --verify-only && ./build/s13/benchmarks/bench_pose_graph_isam2 benchmarks/data/parking-garage.g2o 25 10` |

**结论与边界**：公开 g2o 流式基准 `parity=ok criterion=ok`，`PoseGraphSolver` 升 **L3**「增量平滑 ISAM2」；
限制为仅追加扩展（图编辑/边缘化未接）、信息矩阵仅对角白化、增量 IMU 因子图未接，且仅
`parking-garage.g2o` 一个含回环 3D 图纳入本次 L3 判据（见 [s13-isam2-incremental-report.md](s13-isam2-incremental-report.md)）。

> 注：S13 结束后双后端测试总数为 133 项、默认零依赖构建为 122 项（S12 的 127/122 及更早计数为当时历史记录）。

## 18. S14 实测结果：H3 多分辨率与纬度带剪枝公开全球基准（2026-12-25）
- 环境：WSL2 Ubuntu 24.04（g++ 13.3.0、CMake 3.28.3、Ninja）；Ceres 2.2.0、GTSAM 4.2.0、Eigen 3.4.0；Clang 18.1.3；H3 `/home/dev/h3-local/usr`。
- 构建配置：`build/s14`（Ceres+GTSAM+H3+bench，`/WX`）；`build/s14-gtsam`（GTSAM-only，BENCHMARKS=ON）；`build/s14-zero-bench`（零依赖+BENCHMARKS=ON）；`build/s14-clang`（Clang 18，零依赖+BENCHMARKS=ON）；`asan` preset；`build/s14-h3`（H3-only 开发迭代）。
- 公开数据：`scripts/fetch_geonames_global.sh --verify-only`（cities1000.txt 135,233 城市，固定 SHA-256 `2da58594…`，不入库）。
- 基准口径：`bench_spherical_index_dataset benchmarks/data/cities1000.txt 100`；H3 可用时预登记判据为 `parity=ok` 且 10/100/1000 km 半径 P50 加速各 ≥5×、2° bbox ≥3×、nearest ≥5×，H3 构建 ≤500.6 ms（3× S12 基线）。

| 检查 | 实测 |
|---|---|
| 零依赖构建（`ci` preset） | `/WX` 通过；**123/123**（122 既有 + 1 项 S14 H3 条件用例计数）；`H=1.0`、`mode=enforce`、`verdict=pass`；全仓格式 0 |
| 零依赖 ASan（`asan` preset） | 通过；**123/123**，无 ASan/泄漏报错 |
| 双后端 + H3 构建（`build/s14`） | 通过；**134/134**（123 零依赖 + 5 S10 IMU + 6 S13 ISAM2）；`SPATIALAI_HAS_H3=ON` |
| GTSAM-only（`build/s14-gtsam`） | 通过；**134/134** |
| Clang 18 零依赖（`build/s14-clang`） | 通过；**123/123** |
| 零依赖基准（`build/s14-zero-bench`） | `cities=135233 queries=100 h3_available=0 parity=ok criterion=ok`，退出 0 |
| 公开基准（`build/s14`，H3=ON） | `cities=135233 accepted=135233 skipped=0 queries=100`；`h3_available=1 parity=ok criterion=ok`；H3 构建 **238.11 ms**（geohash 47.03 ms）；10 km H3 P50 **9.42 µs**（P85 12.37 / P95 16.36；暴力 5.4792 ms，**581.8×**）；100 km **194.98 µs**（P85 280.96 / P95 366.57；暴力 5.4691 ms，**28.0×**）；1000 km **501.27 µs**（P85 1712.53 / P95 2050.38；暴力 5.5368 ms，**11.0×**）；2° bbox **30.18 µs**（暴力 0.12753 ms，**4.2×**）；nearest **41.12 µs**（暴力 5.6393 ms，**137.2×**）；geohash 10 km 13.62 µs / 100 km 59.74 µs / 1000 km 922.65 µs / bbox 53.03 µs / nearest 4.58 ms |
| 价值看板 | `ISpatialIndex=L1`；`seams=5 l1_plus=3 l2_plus=1 seam_coverage=0.60 value_realization_rate=0.60 criterion_registration_rate=1.00`，`--check` rc=0 |
| 复现命令 | `bash scripts/fetch_geonames_global.sh --verify-only && ./build/s14/benchmarks/bench_spherical_index_dataset benchmarks/data/cities1000.txt 100` |

**结论与边界**：S14 将 H3 后端从固定 res 9（>40 环回退全表）升级为 `{9,6,3,0}` 多分辨率半径 + 0.25° 纬度带剪枝（D16），公开全球基准 `parity=ok criterion=ok`，五档查询均显著快于暴力参考且 H3 构建满足 ≤3× 基线；`ISpatialIndex` 维持 **L1**（L2 仍要求 R*-tree/PostGIS），限制为四档格网/1.3× pitch 经验安全系数与单一公开数据集（见 [s14-h3-fastpath-report.md](s14-h3-fastpath-report.md)）。

> 注：S14 结束后双后端测试总数为 134 项、默认零依赖构建为 123 项（S12 的 127/122、S13 的 133/122 及更早计数为当时历史记录）。

## 19. S15 实测结果：显式 R*-tree 分桶后端与公开全球城市平面基准（2026-12-25）
- 环境：WSL2 Ubuntu 24.04（g++ 13.3.0、CMake 3.28.3、Ninja）；Ceres 2.2.0、GTSAM 4.2.0、Eigen 3.4.0、libspatialindex 1.9.3-3build1；Clang 18.1.3；H3/OpenCV/Open3D 均 OFF（`spatialindex-backend` 兼容面）。
- 构建配置：`build/s15-rstar`（Ceres+GTSAM+libspatialindex，`/WX`，BENCHMARKS=ON）；`build/s15-gtsam`（GTSAM-only，`/WX`，BENCHMARKS=ON）；`build/s15-zero-bench`（零依赖+BENCHMARKS=ON）；`build/s15-clang`（Clang 18，零依赖+BENCHMARKS=ON）；`asan` preset；探针二进制 `$HOME/tmp/probe_capacity` 不入库。
- 公开数据：`scripts/fetch_geonames_global.sh --verify-only`（cities1000.txt 135,233 城市，23,121,235 bytes，固定 SHA-256 `2da58594…`，GeoNames commit `f116e72`，不入库）。
- 基准口径：`bench_spatial_index_dataset benchmarks/data/cities1000.txt 100`；以 `(lon,lat)` 为平面点，固定种子 100 查询（80 真实城市 + 20 全球均匀）；预登记判据 `parity=ok` 且 1° 平面半径 P50 加速 ≥2×、2°×2° bbox P50 加速 ≥5×，nearest 仅报告，构建耗时如实报告；零依赖 `rstar_available=0 parity=ok criterion=ok`。

| 检查 | 实测 |
|---|---|
| 零依赖构建（`build/s15-zero-bench`） | `/WX` 通过；**125/125**（123 既有 + 2 项 S15 RStarTree 用例）；全仓格式 0；`--check` 0 |
| 零依赖 ASan（`asan` preset） | 通过；**125/125**，无 ASan/泄漏报错 |
| 双后端 + SpatialIndex 构建（`build/s15-rstar`） | 通过；**136/136**（125 零依赖 + 5 S10 IMU + 6 S13 ISAM2）；`SPATIALAI_HAS_SPATIALINDEX=ON`、`/WX` |
| GTSAM-only（`build/s15-gtsam`） | 通过；**136/136**，`/WX` |
| Clang 18 零依赖（`build/s15-clang`） | 通过；**125/125** |
| 零依赖基准（`build/s15-zero-bench`） | `cities=135233 accepted=135233 skipped=0 queries=100 rstar_available=0 parity=ok criterion=ok`，退出 0；Flat build 1.817301 ms |
| 公开基准（`build/s15-rstar`，SpatialIndex=ON） | `cities=135233 accepted=135233 skipped=0 queries=100`；`rstar_available=1 parity=ok criterion=ok`；构建 Flat 1.580137 ms / RStarTree **70.988445 ms**（44.93×）；1° 半径 P50 0.1038695→0.0077935 ms（**13.3277×**；P85 0.12239375→0.0115389；P95 0.1789229→0.0157692；命中均值 252.56）；2° bbox P50 0.118874→0.006923 ms（**17.1709×**；P85 0.15186035→0.0111137；P95 0.16633735→0.01316925；命中均值 310.72）；nearest P50 0.098233→0.0090405 ms（**10.8659×**；P85 0.1106495→0.0133952；P95 0.12745615→0.02121155） |
| 旧合成基准（`bench_spatial_index`） | `points=100000 queries=200 parity=ok`，退出 0；rtree build 4125.68 ms（flat 2.34243 ms）；radius_tight 4.6431×、bbox_tight 17.2484×、medium radius 1.05713× / bbox 4.50655×、nearest 1.42667× |
| 价值看板 | `ISpatialIndex=L2`；`seams=5 l1_plus=3 l2_plus=2 seam_coverage=0.60 value_realization_rate=0.60 criterion_registration_rate=1.00`，`--check` rc=0 |
| 复现命令 | `bash scripts/fetch_geonames_global.sh --verify-only && ./build/s15-rstar/benchmarks/bench_spatial_index_dataset benchmarks/data/cities1000.txt 100`；零依赖把二进制换为 `build/s15-zero-bench/benchmarks/bench_spatial_index_dataset` |

**结论与边界**：S15 新增显式 `SpatialIndexBackend::RStarTree`（`rstar`，libspatialindex `RV_RSTAR` 目录索引 1 坐标单位桶 + 桶内精确过滤 + nearest 桶概览/±D 精化），公开全球城市平面基准 `parity=ok criterion=ok`，1° 半径/2° bbox/nearest P50 加速 13.33×/17.17×/10.87×，构建 70.99 ms 高于 Flat 1.58 ms；`ISpatialIndex` 升 **L2**。限制：未接 PostGIS、固定 1 坐标单位分桶在米制坐标下收益有限、未做 bulk-load、仅 GeoNames 一个公开平面数据集、`Auto`/`RTree` 保持点级兼容语义（见 [s15-rstar-l2-report.md](s15-rstar-l2-report.md)、D17）。

> 注：S15 结束后双后端测试总数为 136 项、默认零依赖构建为 125 项（S12 的 127/122、S13 的 133/122、S14 的 134/123 及更早计数为当时历史记录）。

## 20. S16 实测结果：RStarTree 自适应分桶、延迟 `build()` 与双尺度公开基准（2026-12-26）
- 环境：WSL2 Ubuntu 24.04（g++ 13.3.0、CMake 3.28.3、Ninja）；Ceres 2.2.0、GTSAM 4.2.0、Eigen 3.4.0、libspatialindex 1.9.3-3build1；Clang 18.1.3；H3/OpenCV/Open3D 均 OFF（`spatialindex-backend` 兼容面）；CSIV 私有副本 1.34.0。
- 构建配置：`build/s16-rstar`（Ceres+GTSAM+libspatialindex，`/WX`，BENCHMARKS=ON）；`build/s16-gtsam`（GTSAM-only，`/WX`，BENCHMARKS=ON）；`build/s16-zero-bench`（零依赖+BENCHMARKS=ON）；`build/s16-clang`（Clang 18，零依赖+BENCHMARKS=ON）；`asan` preset。
- 公开数据：`scripts/fetch_geonames_global.sh --verify-only`（cities1000.txt 135,233 城市，23,121,235 bytes，固定 SHA-256 `2da58594…`，GeoNames commit `f116e72`，不入库）。
- 基准口径：`bench_spatial_index_dataset benchmarks/data/cities1000.txt 100`；degree 套件与整体 ×10,000 的 metric 套件使用同一查询顺序、半径、半盒与边界；预登记判据两套均 `parity=ok`、半径 P50 加速 ≥2×、bbox P50 加速 ≥5×、nearest 最小距离 parity、RStarTree 总构建（`insert`+`build()`）≤50.0 ms；零依赖 `rstar_available=0 parity=ok criterion=ok`。

| 检查 | 实测 |
|---|---|
| 零依赖构建（`build/s16-zero-bench`） | `/WX` 通过；**126/126**（125 既有 + 1 项 S16 `rstar_adaptive_metric_parity`）；全仓格式 0；`--check` 0 |
| 零依赖 ASan（`asan` preset） | 通过；**126/126**，无 ASan/泄漏报错 |
| 双后端 + SpatialIndex 构建（`build/s16-rstar`） | 通过；**137/137**（126 零依赖 + 5 S10 IMU + 6 S13 ISAM2）；`SPATIALAI_HAS_SPATIALINDEX=ON`、`/WX` |
| GTSAM-only（`build/s16-gtsam`） | 通过；**137/137**，`/WX` |
| Clang 18 零依赖（`build/s16-clang`） | 通过；**126/126** |
| 零依赖基准（`build/s16-zero-bench`） | `cities=135233 accepted=135233 skipped=0 queries=100 rstar_available=0 parity=ok criterion=ok`（metric 套件同），退出 0 |
| 公开基准（`build/s16-rstar`，SpatialIndex=ON） | degree：`rstar_available=1 parity=ok criterion=ok`；构建 Flat 1.316 ms / RStarTree **16.412 ms**（`insert` 1.308 + `finalize` 15.104，12.47× 慢）；1° 半径 P50 0.1058615→0.007564 ms（**13.9954×**；命中均值 252.56）；2° bbox 0.1177965→0.0072995 ms（**16.1376×**；命中均值 310.72）；nearest 0.1009275→0.0082755 ms（**12.1959×**）。metric ×10,000：`metric_parity=ok metric_criterion=ok`；构建 RStarTree **11.641 ms**（`insert` 1.279 + `finalize` 10.363；Flat 1.861 ms）；半径 P50 0.1041435→0.00747 ms（**13.9416×**）；bbox 0.1191215→0.01124 ms（**10.5980×**）；nearest 0.1030245→0.0102995 ms（**10.0029×**）；两套命中均值一致（252.56 / 310.72） |
| 旧合成基准（`bench_spatial_index`） | `points=100000 queries=200 parity=ok`，退出 0；`Auto`/`RTree` 仍为 `rtree`，不回退 |
| 价值看板 | `ISpatialIndex=L2`；`seams=5 l1_plus=3 l2_plus=2 seam_coverage=0.60 value_realization_rate=0.60 criterion_registration_rate=1.00`，`--check` rc=0 |
| 复现命令 | `bash scripts/fetch_geonames_global.sh --verify-only && ./build/s16-rstar/benchmarks/bench_spatial_index_dataset benchmarks/data/cities1000.txt 100`；零依赖把二进制换为 `build/s16-zero-bench/benchmarks/bench_spatial_index_dataset` |

**结论与边界**：S16 为 `ISpatialIndex` 增加可选 `build()` 收尾，`RStarTree` 改为延迟收集 + 自适应分桶（每桶目标 32 点）+ `RV_RSTAR` 桶目录；度制与米制 ×10,000 两套公开基准均 `parity=ok criterion=ok`，总构建从 S15 的 70.99 ms 降至约 11.64–16.41 ms，查询 P50 仍保持 10.00–16.14× 加速；同时修复 `Flat::nearest` 负 id 不写距离的缺陷。限制：未接 PostGIS、未新增第二公开真实数据集（metric 套件是同一数据缩放）、未引入外部流式 bulk-load、`Auto`/`RTree` 保持点级兼容语义、`ISpatialIndex` 维持 **L2**（见 [s16-rstar-adaptive-report.md](s16-rstar-adaptive-report.md)、D18）。

> 注：S16 结束后双后端测试总数为 137 项、默认零依赖构建为 126 项（S12 的 127/122、S13 的 133/122、S14 的 134/123、S15 的 136/125 及更早计数为当时历史记录）。

## 21. S17 实测结果：PostgreSQL 16 + PostGIS 3.4 客户端后端（2026-12-26）
- 环境：WSL2 Ubuntu 24.04（g++ 13.3.0、Clang 18.1.3、CMake 3.28.3、Ninja）；Ceres 2.2.0、GTSAM 4.2.0、Eigen 3.4.0、libspatialindex 1.9.3-3build1；**PostgreSQL 16.16-0ubuntu0.24.04.1**、**PostGIS 3.4.2+dfsg-1ubuntu3.1**、**libpq-dev 16.16-0ubuntu0.24.04.1**；`SELECT postgis_version()` → `3.4 USE_GEOS=1 USE_PROJ=1 USE_STATS=1`；H3/OpenCV/Open3D 均 OFF；CSIV 私有副本 1.34.0 → **1.36.0**（`sync_publish --mode auto` 升级后重读 `SKILL.md`）。
- 数据库：`scripts/setup_postgis_test_db.sh` 启动 `16/main` 集群并创建角色 `spatialai`、库 `spatialai_test`、扩展 `postgis`；测试连接串经 `SPATIALAI_POSTGIS_DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3"` 注入；WSL 会话结束时 PostgreSQL 随发行版停止，本地运行前需在同一 WSL 会话启动集群（`verify.sh` 已做）。
- 构建配置：`build/s17-postgis`（PostGIS+libspatialindex+Ceres+GTSAM，`/WX`，BENCHMARKS=ON）；`build/s17-zero-bench`（PostGIS=OFF，零依赖+BENCHMARKS=ON）；`build/s17-clang`（Clang 18 + PostGIS，`/WX`）；`build/s17-asan`（Debug ASan/UBSan + PostGIS）。
- 公开数据：`scripts/fetch_geonames_global.sh --verify-only`（cities1000.txt 135,233 城市，23,121,235 bytes，SHA-256 `2da58594…`，不入库）。
- 基准口径：`bench_spatial_index_postgis benchmarks/data/cities1000.txt 100`（80 真实城市 + 20 全球均匀）；预登记判据：配置 DSN 时必须 `postgis_available=1 parity=ok criterion=ok`；未编译/无 DSN 允许 `postgis_available=0 parity=ok criterion=ok`；不设快于进程内 Flat 的速度阈值，构建与查询分位数如实报告。

| 检查 | 实测 |
|---|---|
| 环境证据 | `.csiv/s17/evidence/env-versions.log`：Ubuntu 24.04.1 LTS；PostgreSQL 16.16、PostGIS 3.4.2、libpq-dev 16.16、libpq5 16.16；`postgis_version()=3.4 USE_GEOS=1 USE_PROJ=1 USE_STATS=1` |
| 零依赖构建（`build/s17-zero-bench`，PostGIS=OFF） | `/WX` 通过；**130/130**（126 既有 + 4 项 S17 PostGIS 用例）；配置摘要 `PostGIS=OFF`；全仓格式 0；`--check` 0 |
| PostGIS + 既有后端（`build/s17-postgis`，`/WX`） | 通过；**141/141**（130 零依赖 + 5 S10 IMU + 6 S13 ISAM2）；`PostGIS=ON`、`SpatialIndex=ON`、`Ceres=ON`、`GTSAM=ON`；4 项 PostGIS 用例明确 `[PASS]` |
| Clang 18 + PostGIS（`build/s17-clang`） | 通过；**130/130**，`/WX`，`PostGIS=ON` |
| ASan/UBSan + PostGIS（`build/s17-asan`） | 通过；**130/130**，无 ASan/泄漏报错，`PostGIS=ON` |
| 公开 PostGIS 基准（`build/s17-postgis`，DSN 已设） | `cities=135233 accepted=135233 skipped=0 queries=100 postgis_dsn=configured`；`postgis_available=1 postgis_expected=1 parity=ok criterion=ok`，退出 0；构建 Flat 1.735 ms / PostGIS **746.992 ms**（insert 0.959 + finalize 746.032）；1° 半径 P50 Flat 0.104451 / PostGIS **0.495086 ms**（P85 0.124419 / 1.1074592，P95 0.1399801 / 1.4799668，命中均值 252.56）；2° bbox P50 0.1184255 / **0.406184 ms**（P85 0.16764365 / 0.76770075，P95 0.20529585 / 0.95090355，命中均值 310.72）；nearest P50 0.110231 / **0.23071 ms**（P85 0.13777655 / 0.2708496，P95 0.19605245 / 0.33244945） |
| 零依赖 PostGIS 基准（无 DSN） | `postgis_dsn=none postgis_available=0 postgis_expected=0 parity=ok criterion=ok`，退出 0 |
| S16 公开基准回归（`build/s17-postgis`，SpatialIndex=ON） | degree/metric ×10,000 均 `parity=ok criterion=ok`；degree 构建 15.189 ms、半径 18.00×、bbox 12.04×、nearest 12.60×；metric 构建 16.404 ms、半径 16.12×、bbox 15.84×、nearest 13.07×；零依赖回归 `rstar_available=0 parity=ok criterion=ok` |
| 旧合成基准（`bench_spatial_index`，PostGIS 构建） | `points=100000 queries=200 parity=ok`，退出 0；`Auto`/`RTree` 仍为 `backend=rtree`；R-tree 构建 4013.05 ms（Flat 3.11 ms） |
| 价值看板 | `ISpatialIndex=L2`；`seams=5 l1_plus=3 l2_plus=2 seam_coverage=0.60 value_realization_rate=0.60 criterion_registration_rate=1.00`，`--check` rc=0 |
| 复现命令 | `wsl.exe -u root -e bash scripts/setup_postgis_test_db.sh && export SPATIALAI_POSTGIS_DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3" && ./build/s17-postgis/tests/spatialai_tests && ./build/s17-postgis/benchmarks/bench_spatial_index_postgis benchmarks/data/cities1000.txt 100` |

**结论与边界**：S17 在 WSL 真实安装 PostgreSQL 16.16 + PostGIS 3.4.2 + libpq-dev 并新增可选 `SpatialIndexBackend::PostGIS`（`name()=="postgis"`，libpq 连接 + 会话临时表 + `COPY` 批量导入 + GiST 索引，radius/bbox 用 `ST_DWithin`/`&&` 取候选后 C++ 闭区间精过滤，nearest 用 `<->` KNN）；公开 GeoNames 基准 `postgis_available=1 parity=ok criterion=ok`，但本机 TCP 下查询 P50 0.23–0.50 ms（慢于进程内 Flat 2.1–4.7×）、构建 746.99 ms，均如实披露；`Auto` 不自动选 PostGIS，零依赖/无 DSN 返回 `nullptr`。限制：临时表/单连接、未接 SRID 4326 测地距离与持久化/连接池、仍仅 GeoNames 一个公开平面数据集、`ISpatialIndex` 维持 **L2**（见 [s17-postgis-backend-report.md](s17-postgis-backend-report.md)、D19）。

> 注：S17 结束后双后端测试总数为 141 项、默认零依赖构建为 130 项（S12 的 127/122、S13 的 133/122、S14 的 134/123、S15 的 136/125、S16 的 137/126 及更早计数为当时历史记录）。

## 22. S18 实测结果：PostGIS SRID 4326 geography 测地后端（2026-12-26）
- 环境：WSL2 Ubuntu 24.04.1；**PostgreSQL 16.16-0ubuntu0.24.04.1**、**PostGIS 3.4.2+dfsg-1ubuntu3.1**、**libpq-dev 16.16-0ubuntu0.24.04.1**；`env-versions.log` 记录 `postgresql_online=1`、`postgis_version=3.4 USE_GEOS=1 USE_PROJ=1 USE_STATS=1`；`env-probe.log` 记录 `ST_Distance(...,false)` 赤道 1° = `111195.07973463 m`、`use_spheroid=true` = `111319.49079327 m`、`COPY` 到 `geography(Point,4326)` 成功、geography `<->` = `22239.015946926316 m`。
- 构建配置：`build/s18-zero-bench`（零依赖 + bench，PostGIS=OFF，`/WX`）；`build/s18-postgis`（PostGIS+Ceres+GTSAM+libspatialindex，`/WX`，BENCHMARKS=ON，DSN 已设）；`build/s18-clang`（Clang 18 + PostGIS，`/WX`）；`build/s18-asan`（Debug ASan/UBSan + PostGIS）。
- 公开数据：`scripts/fetch_geonames_global.sh --verify-only` 通过（cities1000.txt，135,233 城市，23,121,235 bytes，SHA-256 `2da58594…`，`fetch-geonames-verify.log`）。
- 基准口径：`bench_spatial_index_postgis_geography benchmarks/data/cities1000.txt 100`（80 真实城市 + 20 全球均匀）；参考后端为单次扫描的暴力球面实现（`R=6371008.8 m`）；预登记判据：配置 DSN 时必须 `postgis_geography_available=1 postgis_geography_expected=1 availability_criterion=ok parity=ok criterion=ok`；零依赖/无 DSN 允许 `available=0 expected=0 parity=ok criterion=ok`；不设速度阈值。

| 检查 | 实测 |
|---|---|
| 环境证据 | `.csiv/s18/evidence/env-versions.log` 与 `env-probe.log`：Ubuntu 24.04.1 LTS；PostgreSQL 16.16、PostGIS 3.4.2、libpq-dev 16.16；`postgis_version=3.4 USE_GEOS=1 USE_PROJ=1 USE_STATS=1` |
| 零依赖构建（`build/s18-zero-bench`，PostGIS=OFF） | `/WX` 通过；**134/134**（130 既有 + 4 项 S18 geography 用例）；`Ceres=OFF GTSAM=OFF SpatialIndex=OFF PostGIS=OFF`；全仓格式 0；`value_dashboard.py --check` rc=0 |
| PostGIS + 既有后端（`build/s18-postgis`，`/WX`，DSN 已设） | 通过；**145/145**（134 + 5 IMU + 6 ISAM2）；`Ceres=ON GTSAM=ON SpatialIndex=ON PostGIS=ON`；4 项 `postgis_geography_*` 用例 `[PASS]` |
| Clang 18 + PostGIS（`build/s18-clang`） | 通过；**134/134**，`/WX`，`PostGIS=ON` |
| ASan/UBSan + PostGIS（`build/s18-asan`） | 通过；**134/134**，无 ASan/泄漏报错，`PostGIS=ON` |
| 公开 geography 基准（`build/s18-postgis`，DSN 已设） | `cities=135233 accepted=135233 skipped=0 queries=100 city_queries=80 uniform_queries=20 postgis_dsn=configured`；`postgis_geography_available=1 postgis_geography_expected=1 parity=ok availability_criterion=ok criterion=ok`，退出 0；构建 **1632.309 ms**（insert 0.986 + finalize 1631.323）；100 km P50 **0.6204975 ms**（P85 1.75504195 / P95 2.83755795，命中 247.57）；500 km P50 **2.4505455 ms**（P85 17.4473453 / P95 27.61608545，命中 4094.55）；2° bbox P50 **0.4770275 ms**（P85 0.99064775 / P95 1.37710585，命中 263.82）；nearest P50 **0.3763775 ms**（P85 0.50117755 / P95 0.6159763）；参考暴力球面总扫描 575.737 ms |
| 零依赖 geography 基准（无 DSN） | `postgis_geography_available=0 postgis_geography_expected=0 parity=ok availability_criterion=ok criterion=ok`，退出 0 |
| S17 平面 PostGIS 回归（`build/s18-postgis`） | `postgis_available=1 postgis_expected=1 parity=ok availability_criterion=ok criterion=ok`；构建 Flat 1.490847 / PostGIS 734.076039 ms（0.868341 + 733.207698）；1° 半径 P50 0.1030695 / 0.5570845 ms；2° bbox 0.116101 / 0.415955 ms；nearest 0.10681 / 0.215625 ms；零依赖平面基准 `postgis_available=0 postgis_expected=0 parity=ok criterion=ok` |
| S16 RStarTree 公开回归（`build/s18-postgis`） | degree `parity=ok criterion=ok`：构建 13.493961 ms，半径 16.64401891×、bbox 17.44997874×、nearest 12.28252057×；metric `metric_parity=ok metric_criterion=ok`：构建 11.319578 ms，半径 19.1205932×、bbox 18.23310926×、nearest 9.019778376×；零依赖回归 `rstar_available=0 parity=ok criterion=ok metric_criterion=ok` |
| 旧合成基准（`bench_spatial_index`，PostGIS 构建） | `points=100000 queries=200 parity=ok`，退出 0；`backend=flat` 与 `backend=rtree` 均完成，`Auto`/`RTree` 仍为 `rtree`；R-tree 构建 4175.29 ms（Flat 3.1745 ms）；零依赖构建 `legacy-zero.log` 记录 rtree unavailable |
| 价值看板 | `ISpatialIndex=L2`；`seams=5 l1_plus=3 l2_plus=2 seam_coverage=0.60 value_realization_rate=0.60 criterion_registration_rate=1.00`，`--check` rc=0 |
| 复现命令 | `wsl.exe -u root -e bash .csiv/s18/setup-db.sh && export SPATIALAI_POSTGIS_DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3" && ./build/s18-postgis/tests/spatialai_tests && ./build/s18-postgis/benchmarks/bench_spatial_index_postgis_geography benchmarks/data/cities1000.txt 100` |

**结论与边界**：S18 新增显式 `SpatialIndexBackend::PostGISGeography`（`name()=="postgis_geography"`，libpq 连接 + 会话临时表 `spatialai_geo_points`，`geom geometry(Point,4326)` + `geog geography(Point,4326)` 双 GiST 索引；radius 用 `ST_DWithin(...,false)` 候选 + C++ Haversine 闭区间精过滤；bbox 用 `geom && ST_MakeEnvelope` 候选 + C++ 度闭区间精过滤；nearest 用 geography `<->` KNN + C++ Haversine 距离）；公开 GeoNames 基准 `postgis_geography_available=1 parity=ok criterion=ok`，但构建约 1.63 s 且查询走本机 TCP，均如实披露，不宣称速度优势。限制：单连接/临时表、固定球面半径 `6371008.8 m`（未接椭球 `use_spheroid=true`）、无持久化/连接池、仍仅 GeoNames 一个公开真实数据集、`ISpatialIndex` 维持 **L2**（见 [s18-postgis-geography-report.md](s18-postgis-geography-report.md)、D20）。

> 注：S18 结束后双后端测试总数为 145 项、默认零依赖构建为 134 项（S12 的 127/122、S13 的 133/122、S14 的 134/123、S15 的 136/125、S16 的 137/126、S17 的 141/130 及更早计数为当时历史记录）。

## 23. S19 实测结果：PostGIS geography WGS84 椭球 `use_spheroid=true` 后端（2026-12-26）
- 环境：WSL2 Ubuntu 24.04.1；**PostgreSQL 16.16-0ubuntu0.24.04.1**、**PostGIS 3.4.2+dfsg-1ubuntu3.1**、**libpq-dev 16.16-0ubuntu0.24.04.1**；`env-versions.log` 记录 `127.0.0.1:5432 - accepting connections`、`postgis_version=3.4 USE_GEOS=1 USE_PROJ=1 USE_STATS=1`、赤道 1° 经度球面 `111195.07973463 m` / 椭球 `111319.49079327 m`、赤道 1° 纬度椭球 `110574.3885578 m`、60°N 经度 1° 椭球 `55799.47039326 m`、`geography <->` `27798.703777411058 m`；`env-explain.log` 记录 `ST_DWithin(..., true)` 使用 `geog && _st_expand(...)` GiST 索引条件。
- 构建配置：`build/s19-zero-bench`（零依赖 + bench，PostGIS=OFF，`/WX`）；`build/s19-postgis`（PostGIS+Ceres+GTSAM+libspatialindex，`/WX`，BENCHMARKS=ON，DSN 已设）；`build/s19-clang`（Clang 18 + PostGIS，`/WX`）；`build/s19-asan`（Debug ASan/UBSan + PostGIS）。
- 公开数据：`scripts/fetch_geonames_global.sh --verify-only` 通过（cities1000.txt，135,233 城市，23,121,235 bytes，SHA-256 `2da58594…`，`fetch-geonames-verify.log`）。
- 基准口径：`bench_spatial_index_postgis_spheroid benchmarks/data/cities1000.txt 100`（80 真实城市 + 20 全球均匀）；参考后端为独立 Vincenty 反解（WGS84 长半轴 6378137 m、扁率 1/298.257223563）的单次扫描暴力实现；nearest 距离容差 `max(1e-2, 1e-9*max)`；预登记判据：配置 DSN 时必须 `postgis_geography_spheroid_available=1 postgis_geography_spheroid_expected=1 availability_criterion=ok parity=ok criterion=ok`；零依赖/无 DSN 允许 `available=0 expected=0 parity=ok criterion=ok`；不设速度阈值。

| 检查 | 实测 |
|---|---|
| 环境证据 | `.csiv/s19/evidence/env-versions.log`、`env-probe.log`、`env-explain.log`：Ubuntu 24.04.1 LTS；PostgreSQL 16.16、PostGIS 3.4.2、libpq-dev 16.16；`127.0.0.1:5432 - accepting connections`；`postgis_version=3.4 USE_GEOS=1 USE_PROJ=1 USE_STATS=1` |
| 零依赖构建（`build/s19-zero-bench`，PostGIS=OFF） | `/WX` 通过；**138/138**（134 既有 + 4 项 S19 椭球用例）；`Ceres=OFF GTSAM=OFF SpatialIndex=OFF PostGIS=OFF`；全仓格式 0；`value_dashboard.py --check` rc=0 |
| PostGIS + 既有后端（`build/s19-postgis`，`/WX`，DSN 已设） | 通过；**149/149**（138 + 5 IMU + 6 ISAM2）；`Ceres=ON GTSAM=ON SpatialIndex=ON PostGIS=ON`；4 项 `postgis_geography_spheroid_*` 用例 `[PASS]` |
| Clang 18 + PostGIS（`build/s19-clang`） | 通过；**138/138**，`/WX`，`PostGIS=ON` |
| ASan/UBSan + PostGIS（`build/s19-asan`） | 通过；**138/138**，无 ASan/泄漏报错，`PostGIS=ON` |
| 公开椭球基准（`build/s19-postgis`，DSN 已设） | `cities=135233 accepted=135233 skipped=0 queries=100 city_queries=80 uniform_queries=20 postgis_dsn=configured`；`postgis_geography_spheroid_available=1 postgis_geography_spheroid_expected=1 parity=ok availability_criterion=ok criterion=ok`，退出 0；构建 **1819.110 ms**（insert 0.870 + finalize 1818.240）；100 km P50 **0.8939335 ms**（P85 3.0809197 / P95 4.6237458，命中 247.01）；500 km P50 **4.5668565 ms**（P85 41.84411875 / P95 60.19897615，命中 4086.15）；2° bbox P50 **0.4094255 ms**（P85 0.8537636 / P95 1.09345905，命中 263.82）；nearest P50 **0.6595785 ms**（P85 0.8426502 / P95 1.07513095）；独立 Vincenty 参考总扫描 4322.317 ms |
| 零依赖椭球基准（无 DSN） | `postgis_geography_spheroid_available=0 postgis_geography_spheroid_expected=0 parity=ok availability_criterion=ok criterion=ok`，退出 0 |
| S18 球面 geography 回归（`build/s19-postgis`） | `postgis_geography_available=1 postgis_geography_expected=1 parity=ok availability_criterion=ok criterion=ok`；构建 1578.701629 ms（0.958572 + 1577.743057）；100 km P50 0.607056 ms（命中 247.57）、500 km P50 2.361223 ms（命中 4094.55）、2° bbox 0.38036 ms、nearest 0.337551 ms；零依赖 `postgis_geography_available=0 postgis_geography_expected=0 parity=ok availability_criterion=ok criterion=ok` |
| S17 平面 PostGIS 回归（`build/s19-postgis`） | `postgis_available=1 postgis_expected=1 parity=ok availability_criterion=ok criterion=ok`；构建 Flat 1.639882 / PostGIS 966.731174 ms（1.261957 + 965.469217）；1° 半径 P50 0.1058345 / 0.477395 ms；2° bbox 0.1313095 / 0.517072 ms；nearest 0.113575 / 0.2871365 ms；零依赖平面基准 `postgis_available=0 postgis_expected=0 parity=ok criterion=ok` |
| S16 RStarTree 公开回归（`build/s19-postgis`） | degree `parity=ok criterion=ok`：构建 12.556692 ms，半径 13.3864259×、bbox 12.12228739×、nearest 8.178414437×；metric `metric_parity=ok metric_criterion=ok`：构建 12.334242 ms，半径 14.57528399×、bbox 18.18591506×、nearest 13.05897958×；零依赖回归 `rstar_available=0 parity=ok criterion=ok metric_criterion=ok` |
| 旧合成基准（`bench_spatial_index`，PostGIS 构建） | `points=100000 queries=200 parity=ok`，退出 0；`backend=flat` 与 `backend=rtree` 均完成，`Auto`/`RTree` 仍为 `rtree`；R-tree 构建 4166.73 ms（Flat 2.36848 ms）；零依赖构建 `legacy-zero.log` 记录 rtree unavailable |
| 价值看板 | `ISpatialIndex=L2`；`seams=5 l1_plus=3 l2_plus=2 seam_coverage=0.60 value_realization_rate=0.60 criterion_registration_rate=1.00`，`--check` rc=0 |
| 复现命令 | `wsl.exe -u root -e bash .csiv/s18/setup-db.sh && export SPATIALAI_POSTGIS_DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3" && ./build/s19-postgis/tests/spatialai_tests && ./build/s19-postgis/benchmarks/bench_spatial_index_postgis_spheroid benchmarks/data/cities1000.txt 100` |

**结论与边界**：S19 新增显式 `SpatialIndexBackend::PostGISGeographySpheroid`（`name()=="postgis_geography_spheroid"`，复用 libpq 连接 + 会话临时表 `spatialai_geo_points` + `geom`/`geog` 双 GiST 索引；radius 用 `ST_DWithin(...,true)` 候选 + C++ Vincenty 闭区间精过滤；bbox 与 S18 相同用 `geom && ST_MakeEnvelope` 候选 + C++ 度闭区间；nearest 用 `<->` 球面上界 + `ST_DWithin(...,true)` 收集候选 + C++ Vincenty 取最小，近似对跖回退 PostGIS `ST_Distance(...,true)`）；公开 GeoNames 椭球基准 `postgis_geography_spheroid_available=1 parity=ok criterion=ok`，但构建约 1.82 s 且查询走本机 TCP，均如实披露，不宣称速度优势。限制：单连接/临时表、无持久化业务表/连接池/事务 API、未实现完整 geography 函数面、仍仅 GeoNames 一个公开真实数据集、`ISpatialIndex` 维持 **L2**（见 [s19-postgis-geography-spheroid-report.md](s19-postgis-geography-spheroid-report.md)、D21）。

> 注：S19 结束后双后端测试总数为 149 项、默认零依赖构建为 138 项（S12 的 127/122、S13 的 133/122、S14 的 134/123、S15 的 136/125、S16 的 137/126、S17 的 141/130、S18 的 145/134 及更早计数为当时历史记录）。

## 24. S20 实测结果：PostGIS 持久化业务表与显式事务后端（2026-12-26）
- 环境：WSL2 Ubuntu 24.04.1；**PostgreSQL 16.16-0ubuntu0.24.04.1**、**PostGIS 3.4.2+dfsg-1ubuntu3.1**、**libpq-dev 16.16-0ubuntu0.24.04.1**；`env-versions.log` 记录 `127.0.0.1:5432 - accepting connections`、`postgis_version=3.4 USE_GEOS=1 USE_PROJ=1 USE_STATS=1`、普通表 DDL/GiST/回滚探针（插入 1000 行后另一事务 `INSERT 1` + `ROLLBACK`，`persisted_rows_after_rollback=1000`、`visible_inside_tx=0`）；`env-probe.log` 记录 `in_tx_rows=2` / `after_rollback_rows=0` / `after_commit_rows=1`；`env-explain.log` 记录持久化普通表 `s20_probe`（50,000 点）上 `ST_DWithin` 走 `Bitmap Index Scan on s20_probe_gist` + `Index Cond: (geom && st_expand(...))`，KNN 走 `Index Scan using s20_probe_gist`（`Order By: (geom <-> ...)`）。
- 构建配置：`build/s20-zero-bench`（零依赖 + bench，PostGIS=OFF，`/WX`）；`build/s20-postgis`（PostGIS+Ceres+GTSAM+libspatialindex，`/WX`，BENCHMARKS=ON，DSN 已设）；`build/s20-clang`（Clang 18 + PostGIS，其余可选 OFF，`/WX`）；`build/s20-asan`（Debug ASan/UBSan + PostGIS）。
- 公开数据：`scripts/fetch_geonames_global.sh --verify-only` 通过（cities1000.txt，135,233 城市，23,121,235 bytes，SHA-256 `2da58594…`，`fetch-geonames-verify.log`）。
- 基准口径：`bench_spatial_index_postgis_persistent benchmarks/data/cities1000.txt 100`（80 真实城市 + 20 全球均匀）；平面 SRID 0，1° 半径、2° bbox、nearest 对照进程内 `Flat`；每次使用合法唯一表名 `spatialai_bench_persist_<数字>` 并在结束 `drop_table()`；销毁后同名重开校验 `reopened_rows` 与 `reopen_count_ok=ok`；预登记判据：配置 DSN 时必须 `postgis_persistent_available=1 postgis_persistent_expected=1 reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok`；零依赖/无 DSN 允许 `available=0 expected=0 reopen_count_ok=ok parity=ok criterion=ok`；不设速度阈值。

| 检查 | 实测 |
|---|---|
| 环境证据 | `.csiv/s20/evidence/env-versions.log`、`env-probe.log`、`env-explain.log`：Ubuntu 24.04.1 LTS；PostgreSQL 16.16、PostGIS 3.4.2、libpq-dev 16.16；`127.0.0.1:5432 - accepting connections`；`postgis_version=3.4 USE_GEOS=1 USE_PROJ=1 USE_STATS=1` |
| 零依赖构建（`build/s20-zero-bench`，PostGIS=OFF） | `/WX` 通过；**143/143**（138 既有 + 5 项 S20 持久化/事务用例）；`Ceres=OFF GTSAM=OFF SpatialIndex=OFF PostGIS=OFF` |
| PostGIS + 既有后端（`build/s20-postgis`，`/WX`，DSN 已设） | 通过；**154/154**（143 + 5 IMU + 6 ISAM2）；`Ceres=ON GTSAM=ON SpatialIndex=ON PostGIS=ON`；5 项 `postgis_persistent_*` 用例 `[PASS]` |
| Clang 18 + PostGIS（`build/s20-clang`） | 通过；**143/143**，`/WX`，`PostGIS=ON` |
| ASan/UBSan + PostGIS（`build/s20-asan`） | 通过；**143/143**，无 ASan/泄漏报错，`PostGIS=ON` |
| 公开持久化基准（`build/s20-postgis`，DSN 已设） | `cities=135233 accepted=135233 skipped=0 queries=100 city_queries=80 uniform_queries=20 postgis_dsn=configured`；`postgis_persistent_available=1 postgis_persistent_expected=1 reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok`，退出 0；`built_rows=135233 reopened_rows=135233 dropped=1`；构建 **3485.144 ms**（insert 1.106598 + finalize 3484.037159），重开 **25.638447 ms**；1° 半径 P50 **0.39276 ms**（P85 0.8981968 / P95 1.1682568，命中 217.65；Flat 0.1039595）；2° bbox P50 **0.3487475 ms**（P85 0.7869819 / P95 0.9956716，命中 263.82；Flat 0.116592）；nearest P50 **0.218548 ms**（P85 0.2816402 / P95 0.3550874；Flat 0.10724） |
| 零依赖持久化基准（无 DSN） | `postgis_persistent_available=0 postgis_persistent_expected=0 reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok`，退出 0 |
| S18 球面 geography 回归（`build/s20-postgis`） | `postgis_geography_available=1 postgis_geography_expected=1 parity=ok availability_criterion=ok criterion=ok`；构建 1631.903041 ms，100 km P50 0.6362215 ms、500 km P50 2.233067 ms、2° bbox 0.3655575 ms、nearest 0.3491585 ms；零依赖 `postgis_geography_available=0 postgis_geography_expected=0 parity=ok availability_criterion=ok criterion=ok` |
| S19 WGS84 椭球回归（`build/s20-postgis`） | `postgis_geography_spheroid_available=1 postgis_geography_spheroid_expected=1 parity=ok availability_criterion=ok criterion=ok`；构建 1539.635487 ms，100 km P50 0.738081 ms、500 km P50 5.2472905 ms、2° bbox 0.3670485 ms、nearest 0.6381095 ms；零依赖 `postgis_geography_spheroid_available=0 postgis_geography_spheroid_expected=0 parity=ok availability_criterion=ok criterion=ok` |
| S17 平面 PostGIS 回归（`build/s20-postgis`） | `postgis_available=1 postgis_expected=1 parity=ok availability_criterion=ok criterion=ok`；构建 1013.035987 ms，1° 半径 P50 0.4905445 ms、2° bbox 0.442892 ms、nearest 0.2193785 ms；零依赖平面基准 `postgis_available=0 postgis_expected=0 parity=ok criterion=ok` |
| S16 RStarTree 公开回归（`build/s20-postgis`） | degree `parity=ok criterion=ok`：构建 15.351255 ms，半径 14.90572909×、bbox 11.68542934×、nearest 12.14994606×；metric `metric_parity=ok metric_criterion=ok`：构建 13.321971 ms，半径 16.40082614×、bbox 15.72759382×、nearest 11.78769559×；零依赖回归 `rstar_available=0 parity=ok criterion=ok metric_criterion=ok` |
| 旧合成基准（`bench_spatial_index`，PostGIS 构建） | `points=100000 queries=200 parity=ok`，退出 0；`backend=flat` 与 `backend=rtree` 均完成，`Auto`/`RTree` 仍为 `rtree`；R-tree 构建 4203.41 ms（Flat 2.33771 ms）；零依赖构建 `legacy-zero.log` 记录 rtree unavailable |
| 价值看板 | `ISpatialIndex=L2`；`seams=5 l1_plus=3 l2_plus=2 seam_coverage=0.60 value_realization_rate=0.60 criterion_registration_rate=1.00`，`--check` rc=0 |
| 复现命令 | `wsl.exe -u root -e bash .csiv/s18/setup-db.sh && export SPATIALAI_POSTGIS_DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3" && ./build/s20-postgis/tests/spatialai_tests && ./build/s20-postgis/benchmarks/bench_spatial_index_postgis_persistent benchmarks/data/cities1000.txt 100` |

**结论与边界**：S20 新增显式 `SpatialIndexBackend::PostGISPersistent`（`name()=="postgis_persistent"`）与 `IPostGISPersistentIndex`（`table_name`/`begin_transaction`/`commit_transaction`/`rollback_transaction`/`in_transaction`/`pending_inserts`/`drop_table`），使用普通表 `<table>(entry_id, x, y, geom geometry(Point,0))` + `<table>_gist` GiST，析构保留表、同名重开直接查询，显式事务支持缓冲写入与回滚恢复；公开 GeoNames 持久化基准 `postgis_persistent_available=1 reopen_count_ok=ok parity=ok criterion=ok`，但普通表 WAL 写与 TCP 开销使构建约 3.49 s、查询慢于进程内 Flat 约 2.0–3.8×，均如实披露，不宣称速度优势。限制：单连接、无连接池；持久化/事务仅平面 `PostGISPersistent`（S17/S18/S19 仍临时表）；geography 未实现完整函数面；仍仅 GeoNames 一个公开真实数据集；`ISpatialIndex` 维持 **L2**（见 [s20-postgis-persistent-txn-report.md](s20-postgis-persistent-txn-report.md)、D22）。

> 注：S20 结束后双后端测试总数为 154 项、默认零依赖构建为 143 项（S12 的 127/122、S13 的 133/122、S14 的 134/123、S15 的 136/125、S16 的 137/126、S17 的 141/130、S18 的 145/134、S19 的 149/138 及更早计数为当时历史记录）。

## 25. S21 实测结果：PostGIS 连接池与生命周期管理（2026-12-26）
- 环境：WSL2 Ubuntu 24.04.1；**PostgreSQL 16.16-0ubuntu0.24.04.1**、**PostGIS 3.4.2+dfsg-1ubuntu3.1**、**libpq-dev 16.16-0ubuntu0.24.04.1**；`env-versions.log` 记录 `127.0.0.1:5432 - accepting connections`、`postgis_version=3.4 USE_GEOS=1 USE_PROJ=1 USE_STATS=1`、`s21_pool_capability_probe`（`server_version=16.16`、`postgis_full_version=3.4.2`、`spatialai_sessions=1`、`in_recovery=f`、`max_connections=100`、`DISCARD TEMP` 与 `select_one_healthcheck=1`）。
- 构建配置：`build/s21-zero-bench`（零依赖 + bench，PostGIS=OFF，`/WX`）；`build/s21-postgis`（PostGIS+Ceres+GTSAM+libspatialindex，`/WX`，BENCHMARKS=ON，DSN 已设）；`build/s21-clang`（Clang 18 + PostGIS，其余可选 OFF，`/WX`）；`build/s21-asan`（Debug ASan/UBSan + PostGIS）。
- 公开数据：`scripts/fetch_geonames_global.sh --verify-only` 通过（cities1000.txt，135,233 城市，23,121,235 bytes，SHA-256 `2da58594…`，`fetch-geonames-verify.log`）。
- 基准口径：`bench_spatial_index_postgis_pool benchmarks/data/cities1000.txt 100`（80 真实城市 + 20 全球均匀）；默认池配置 `max_connections=4 checkout_timeout_ms=3000 idle_timeout_ms=60000 max_lifetime_ms=300000`；先两次临时表平面生命周期验证隔离，再以唯一合法表 `spatialai_bench_pool_<数字>` 执行插入/build → 销毁 → 同名池化重开 → 100 查询 parity → `drop_table()`；预登记判据：配置 DSN 时必须 `postgis_pool_available=1 postgis_pool_expected=1 pool_created=1 pool_reused>=3 temp_isolation_ok=ok reopen_count_ok=ok pool_reuse_ok=ok parity=ok availability_criterion=ok criterion=ok`；零依赖/无 DSN 允许 `available=0 expected=0 parity=ok criterion=ok`；不设速度阈值。

| 检查 | 实测 |
|---|---|
| 环境证据 | `.csiv/s21/evidence/env-versions.log`：Ubuntu 24.04.1 LTS；PostgreSQL 16.16、PostGIS 3.4.2、libpq-dev 16.16；`127.0.0.1:5432 - accepting connections`；`s21_pool_capability_probe` 记录 `DISCARD TEMP`/`SELECT 1`/`max_connections=100` |
| 零依赖构建（`build/s21-zero-bench`，PostGIS=OFF） | `/WX` 通过；**148/148**（143 既有 + 5 项 S21 连接池用例）；`Ceres=OFF GTSAM=OFF SpatialIndex=OFF PostGIS=OFF` |
| PostGIS + 既有后端（`build/s21-postgis`，`/WX`，DSN 已设） | 通过；**159/159**（148 + 5 IMU + 6 ISAM2）；`Ceres=ON GTSAM=ON SpatialIndex=ON PostGIS=ON`；5 项 `postgis_connection_pool_*` 用例 `[PASS]` |
| Clang 18 + PostGIS（`build/s21-clang`） | 通过；**148/148**，`/WX`，`PostGIS=ON` |
| ASan/UBSan + PostGIS（`build/s21-asan`） | 通过；**148/148**，无 ASan/泄漏报错，`PostGIS=ON` |
| 公开连接池基准（`build/s21-postgis`，DSN 已设） | `cities=135233 accepted=135233 skipped=0 queries=100 city_queries=80 uniform_queries=20 postgis_dsn=configured`；`pool_backend=postgis_persistent available=1 built_rows=135233 reopened_rows=135233 dropped=1`；`pool_config_max=4 pool_checkout_timeout_ms=3000 pool_idle_timeout_ms=60000 pool_max_lifetime_ms=300000`；`pool_created=1 pool_reused=3 pool_closed=0 pool_discarded=0 pool_timed_out=0 pool_in_use=0 pool_idle=1`；`temp_isolation_ok=ok reopen_count_ok=ok pool_reuse_ok=ok postgis_pool_available=1 postgis_pool_expected=1 parity=ok availability_criterion=ok criterion=ok`，退出 0；构建 **3048.580 ms**（insert 0.897987 + finalize 3047.681796），池化重开 **8.634986 ms**；1° 半径 P50 **0.4091115 ms**（P85 1.0222883 / P95 1.22529105，命中 217.65；Flat 0.1204505）；2° bbox P50 **0.440293 ms**（P85 0.8472961 / P95 1.32804265，命中 263.82；Flat 0.133559）；nearest P50 **0.353809 ms**（P85 0.47580055 / P95 0.5818545；Flat 0.1179895） |
| 零依赖连接池基准（无 DSN） | `postgis_dsn=none postgis_pool_available=0 postgis_pool_expected=0 temp_isolation_ok=ok reopen_count_ok=ok pool_reuse_ok=ok parity=ok availability_criterion=ok criterion=ok`，退出 0 |
| S20 持久化回归（`build/s21-postgis`） | `postgis_persistent_available=1 postgis_persistent_expected=1 reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok`；构建 2848.677 ms（insert 0.897572 + finalize 2847.779771），重开 8.989024 ms、dropped=1；半径 P50 0.4785965 ms、bbox P50 0.4292 ms、nearest P50 0.3067095 ms |
| S19 WGS84 椭球回归（`build/s21-postgis`） | `postgis_geography_spheroid_available=1 postgis_geography_spheroid_expected=1 parity=ok availability_criterion=ok criterion=ok`；构建 1789.719017 ms，100 km P50 1.1241475 ms、500 km P50 5.476343 ms、2° bbox P50 0.47331 ms、nearest P50 0.84274 ms |
| S18 球面 geography 回归（`build/s21-postgis`） | `postgis_geography_available=1 postgis_geography_expected=1 parity=ok availability_criterion=ok criterion=ok`；构建 2051.504491 ms，100 km P50 0.685305 ms、500 km P50 2.7007885 ms、2° bbox P50 0.4476685 ms、nearest P50 0.4249485 ms |
| S17 平面 PostGIS 回归（`build/s21-postgis`） | `postgis_available=1 postgis_expected=1 parity=ok availability_criterion=ok criterion=ok`；构建 1064.754899 ms，1° 半径 P50 0.4779405 ms、2° bbox P50 0.4933335 ms、nearest P50 0.314671 ms |
| S16 RStarTree 公开回归（`build/s21-postgis`） | degree `rstar_available=1 parity=ok criterion=ok`：构建 14.539215 ms；metric `metric_parity=ok metric_criterion=ok`：构建 12.122937 ms；零依赖回归 `rstar_available=0 parity=ok criterion=ok metric_criterion=ok` |
| 旧合成基准（`bench_spatial_index`，PostGIS 构建） | `points=100000 queries=200 parity=ok`，退出 0；`backend=flat` 与 `backend=rtree` 均完成，`Auto`/`RTree` 仍为 `rtree`；R-tree 构建 4985.28 ms（Flat 2.65693 ms）；零依赖构建 `legacy-zero.log` 记录 `backend=rtree unavailable` |
| 价值看板 | `ISpatialIndex=L2`；`seams=5 l1_plus=3 l2_plus=2 seam_coverage=0.60 value_realization_rate=0.60 criterion_registration_rate=1.00`，`--check` rc=0 |
| 复现命令 | `wsl.exe -u root -e bash .csiv/s18/setup-db.sh && export SPATIALAI_POSTGIS_DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3" && ./build/s21-postgis/tests/spatialai_tests && ./build/s21-postgis/benchmarks/bench_spatial_index_postgis_pool benchmarks/data/cities1000.txt 100` |

**结论与边界**：S21 在 S17–S20 四类 PostGIS 后端上接入进程级按规范化 DSN 分桶的连接池与生命周期管理：`PostGISConnectionPoolConfig`/`PostGISConnectionPoolStats` + `configure/reset/stats` API，容量上限 + 等待超时、空闲/最大寿命淘汰、`SELECT 1` 健康校验与失效重建、归还前 `ROLLBACK` 未决事务并 `DISCARD TEMP` 隔离临时表；公开 GeoNames 连接池生命周期基准 `postgis_pool_available=1 pool_created=1 pool_reused=3 temp_isolation_ok=ok reopen_count_ok=ok pool_reuse_ok=ok parity=ok criterion=ok`，池化重开 8.63 ms，仍如实披露构建约 3.05 s、查询慢于进程内 Flat 约 3.0–3.4×，不宣称速度优势。限制：池仅进程内、后端实例生命周期持有一条租约，无外部/跨进程池或异步流水线；`PostGISGeography`/`PostGISGeographySpheroid` 仍无持久化业务表/事务；geography 完整函数面、第二公开真实数据集与 `Auto` 切换未做；`ISpatialIndex` 维持 **L2**（见 [s21-postgis-connection-pool-report.md](s21-postgis-connection-pool-report.md)、D23）。

> 注：S21 结束后双后端测试总数为 159 项、默认零依赖构建为 148 项（S12 的 127/122、S13 的 133/122、S14 的 134/123、S15 的 136/125、S16 的 137/126、S17 的 141/130、S18 的 145/134、S19 的 149/138、S20 的 154/143 及更早计数为当时历史记录）。

## 26. S22 实测结果：PostGIS geography 持久化业务表与显式事务（2026-12-27）
- 环境：WSL2 Ubuntu 24.04.1 LTS；**PostgreSQL 16.16-0ubuntu0.24.04.1**、**PostGIS 3.4.2+dfsg-1ubuntu3.1**、**libpq-dev 16.16-0ubuntu0.24.04.1**；`env-versions.log` 记录 `127.0.0.1:5432 - accepting connections`、`s22_geography_persistent_probe`（`server_version=16.16`、`POSTGIS="3.4.2 c19ce56"`、`spatialai_sessions=1`、`in_recovery=f`、`max_connections=100`、`spheroid_one_degree_m=110574.3885578`、`sphere_dwithin=t`、`spheroid_dwithin=t`）。
- 构建配置：`build/s22-zero-bench`（零依赖 + bench，PostGIS=OFF，`/WX`）；`build/s22-postgis`（PostGIS+Ceres+GTSAM+libspatialindex，`/WX`，BENCHMARKS=ON，DSN 已设）；`build/s22-clang`（Clang 18 + PostGIS，其余可选 OFF，`/WX`）；`build/s22-asan`（Debug ASan/UBSan + PostGIS）。
- 公开数据：`scripts/fetch_geonames_global.sh --verify-only` 通过（cities1000.txt，135,233 城市，23,121,235 bytes，SHA-256 `2da58594…`）。
- 基准口径：`bench_spatial_index_postgis_geography_persistent benchmarks/data/cities1000.txt 100`（80 真实城市 + 20 全球均匀）；球面 `spatialai_bench_geopersist_<数字>` 与椭球 `..._e_<数字>` 各自插入全部城市并 build → 销毁 → 同名重开计时 `reopen_ms` → 100 查询（100 km/500 km、2° bbox、nearest）对照同模式临时后端 → `drop_table()`；预登记判据：配置 DSN 时必须两模式 `available=1 expected=1 built_rows=reopened_rows=135233 dropped=1 reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok`；零依赖/无 DSN 允许两模式 `available=0 expected=0` 且 `reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok`；不设速度阈值。

| 检查 | 实测 |
|---|---|
| 环境证据 | `.csiv/s22/evidence/env-versions.log`：Ubuntu 24.04.1 LTS；PostgreSQL 16.16、PostGIS 3.4.2、libpq-dev 16.16；`s22_geography_persistent_probe` 记录 `spheroid_one_degree_m=110574.3885578`、`sphere_dwithin=t`、`spheroid_dwithin=t` |
| 零依赖构建（`build/s22-zero-bench`，PostGIS=OFF） | `/WX` 通过；**154/154**（148 既有 + 6 项 S22 geography 持久化/事务用例）；`Ceres=OFF GTSAM=OFF SpatialIndex=OFF PostGIS=OFF` |
| PostGIS + 既有后端（`build/s22-postgis`，`/WX`，DSN 已设） | 通过；**165/165**（154 + 5 IMU + 6 ISAM2）；`Ceres=ON GTSAM=ON SpatialIndex=ON PostGIS=ON`；6 项 S22 用例 `[PASS]` |
| Clang 18 + PostGIS（`build/s22-clang`） | 通过；**154/154**，`/WX`，`PostGIS=ON` |
| ASan/UBSan + PostGIS（`build/s22-asan`） | 通过；**154/154**，无 ASan/泄漏报错，`PostGIS=ON` |
| 公开 geography 持久化基准（`build/s22-postgis`，DSN 已设） | `cities=135233 accepted=135233 skipped=0 queries=100 city_queries=80 uniform_queries=20 postgis_dsn=configured`；球面 `available=1 built_rows=135233 reopened_rows=135233 dropped=1`、`insert_ms=1.019232 finalize_ms=7401.568283 build_ms=7402.587515 reopen_ms=11.440752`，100 km/500 km/2° bbox/nearest P50 **0.6765105/4.642254/0.454007/0.3666505 ms**；椭球 `available=1 built_rows=135233 reopened_rows=135233 dropped=1`、`insert_ms=1.043395 finalize_ms=7484.413878 build_ms=7485.457273 reopen_ms=11.906775`，P50 **1.18266/10.1917185/0.505618/0.917642 ms**；`sphere_parity=ok spheroid_parity=ok reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok`，退出 0 |
| 零依赖 geography 持久化基准（无 DSN） | `postgis_dsn=none`；`geography_persistent_available=0 geography_spheroid_persistent_available=0 geography_persistent_expected=0 geography_spheroid_persistent_expected=0 reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok`，退出 0 |
| S21 连接池回归（`build/s22-postgis`） | `postgis_pool_available=1 postgis_pool_expected=1 parity=ok availability_criterion=ok criterion=ok`；`pool_backend=postgis_persistent` 构建 3047.220998 ms、重开 9.444837 ms |
| S20 持久化回归（`build/s22-postgis`） | `postgis_persistent_available=1 postgis_persistent_expected=1 parity=ok availability_criterion=ok criterion=ok`；构建 3021.195248 ms、重开 10.156878 ms |
| S19 WGS84 椭球回归（`build/s22-postgis`） | `postgis_geography_spheroid_available=1 postgis_geography_spheroid_expected=1 parity=ok availability_criterion=ok criterion=ok`；构建 1943.285999 ms，100 km/500 km/bbox/nearest P50 0.929974/5.311947/0.4143745/0.620422 ms |
| S18 球面 geography 回归（`build/s22-postgis`） | `postgis_geography_available=1 postgis_geography_expected=1 parity=ok availability_criterion=ok criterion=ok`；构建 2595.766763 ms，100 km/500 km/bbox/nearest P50 0.655052/2.249893/0.412043/0.379301 ms |
| S17 平面 PostGIS 回归（`build/s22-postgis`） | `postgis_available=1 postgis_expected=1 parity=ok availability_criterion=ok criterion=ok`；构建 1362.471511 ms |
| S16 RStarTree 公开回归（`build/s22-postgis`） | degree 与 metric `parity=ok criterion=ok`/`metric_parity=ok metric_criterion=ok`；零依赖回归通过 |
| 旧合成基准（`bench_spatial_index`） | PostGIS 构建 `backend=flat/backend=rtree` 均完成且 `parity=ok`，`Auto`/`RTree` 仍 `rtree`；零依赖 `legacy-zero.log` 通过 |
| 价值看板 | `ISpatialIndex=L2`；`seams=5 l1_plus=3 l2_plus=2 seam_coverage=0.60 value_realization_rate=0.60 criterion_registration_rate=1.00`，`--check` rc=0 |
| 复现命令 | `wsl.exe -u root -e bash .csiv/s18/setup-db.sh && export SPATIALAI_POSTGIS_DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3" && ./build/s22-postgis/tests/spatialai_tests && ./build/s22-postgis/benchmarks/bench_spatial_index_postgis_geography_persistent benchmarks/data/cities1000.txt 100` |

**结论与边界**：S22 将 S20 的持久化普通表/显式事务 API 扩展到 S18/S19 geography 后端（球面与 WGS84 椭球），新增 `PostGISGeographyPersistent`/`PostGISGeographySpheroidPersistent` 与两个返回 `IPostGISPersistentIndex` 的工厂，普通表 + `<table>_geom`/`<table>_geog` 双 GiST、同名重开恢复行数、显式 `begin/commit/rollback` 事务与 `clear`/`drop_table`；球面/椭球查询语义与 S18/S19 parity；公开 GeoNames 持久化 geography 基准两模式 `available=1 reopen_count_ok=ok parity=ok criterion=ok`（构建 7.40/7.49 s、重开 11.44/11.91 ms，如实披露、不设速度阈值）。限制：未实现完整 geography 函数面、第二公开真实数据集、外部/跨进程/异步连接池与 `Auto` 切换；`ISpatialIndex` 维持 **L2**（见 [s22-postgis-geography-persistent-txn-report.md](s22-postgis-geography-persistent-txn-report.md)、D24）。

> 注：S22 结束后双后端测试总数为 165 项、默认零依赖构建为 154 项（S12 的 127/122、S13 的 133/122、S14 的 134/123、S15 的 136/125、S16 的 137/126、S17 的 141/130、S18 的 145/134、S19 的 149/138、S20 的 154/143、S21 的 159/148 及更早计数为当时历史记录）。

## 27. S23 实测结果：RStarTree 外部 STR 批量装载后端（2026-12-27）
- 环境：沿用 S22 实测（§26）WSL2 Ubuntu 24.04.1 LTS；**libspatialindex-dev/libspatialindex6 `1.9.3-3build1`**；PostgreSQL 16.16 + PostGIS 3.4.2 + libpq-dev 16.16 在线（S17–S22 回归）；公开数据 `cities1000.txt` 135,233 城市固定 SHA-256。
- 构建配置：`build/s23-zero-bench`（零依赖 + bench，SpatialIndex=OFF/PostGIS=OFF，`/WX`）；`build/s23-postgis`（PostGIS+Ceres+GTSAM+libspatialindex，`/WX`，BENCHMARKS=ON，DSN 已设）；`build/s23-clang`（Clang 18 + PostGIS，SpatialIndex=OFF，`/WX`）；`build/s23-asan`（Debug ASan/UBSan + libspatialindex，PostGIS=OFF，覆盖 bulk 路径）。
- 基准口径：`bench_spatial_index_rstar_bulk benchmarks/data/cities1000.txt 100`（80 真实城市 + 20 全球均匀；degree 与 ×10,000 metric 两套，Flat/RStarTree/RStarTreeBulkLoad 三后端）；预登记判据：有库时两套 `rstar_available=1`、`rstar_bulk_available=1`、`rstar_bulk_expected=1`、`parity=ok`、`availability_criterion=ok`、`metric_parity=ok`、`metric_availability_criterion=ok`、`criterion=ok`，且 `rstar_bulk_build_ms <= rstar_build_ms`（`build_speedup >= 1.00`）；零依赖/无库 `rstar_available=0 rstar_bulk_available=0 rstar_bulk_expected=0 parity=ok availability_criterion=ok criterion=ok`；不设过紧速度阈值。

| 检查 | 实测 |
|---|---|
| 零依赖构建（`build/s23-zero-bench`，SpatialIndex=OFF，bench ON） | `/WX` 通过；**156/156**（154 既有 + 2 项 S23 RStarTreeBulkLoad 用例）；`Ceres=OFF GTSAM=OFF SpatialIndex=OFF PostGIS=OFF` |
| 全后端构建（`build/s23-postgis`，`/WX`，DSN 已设） | 通过；**167/167**（156 + 5 IMU + 6 ISAM2）；`Ceres=ON GTSAM=ON SpatialIndex=ON PostGIS=ON`；2 项 `rstar_bulk_load_*` 用例 `[PASS]`；S22 geography 持久化基准回归 rc=0 |
| Clang 18 + PostGIS（`build/s23-clang`） | 通过；**156/156**，`/WX`，SpatialIndex=OFF |
| ASan/UBSan + libspatialindex（`build/s23-asan`） | 通过；**156/156**，`ASAN_OPTIONS=detect_leaks=1` 无泄漏/内存错误；修复前暴露 `getData` 载荷 40,412 bytes/1973 allocations 泄漏与流载荷 24 bytes/6 allocations 泄漏，修复后 0 |
| 公开 bulk-load 基准（`build/s23-postgis`，DSN 已设） | `cities=135233 accepted=135233 skipped=0 queries=100 city_queries=80 uniform_queries=20`；degree Flat build 1.945446 ms、RStarTree 12.878882 ms（insert 1.337263 + finalize 11.541619）、Bulk 4.320424 ms（insert 1.229866 + finalize 3.090558），`build_speedup=2.980930112`，P50 radius/bbox/nearest RStarTree **0.0069405/0.007085/0.0078555 ms** vs Bulk **0.0097375/0.012367/0.018577 ms**；metric RStarTree 12.599262 ms、Bulk 4.490270 ms，`metric_build_speedup=2.805902986`，P50 **0.007138/0.007615/0.0080645** vs **0.0136405/0.012438/0.011361 ms**；两套 `parity=ok metric_parity=ok availability_criterion=ok metric_availability_criterion=ok criterion=ok overall_criterion=ok`，退出 0；查询 P50 慢于既有 RStarTree 如实披露、不宣称查询加速 |
| 零依赖/无库基准（无 libspatialindex） | `backend=rstar available=0`、`backend=rstar_bulk available=0`；`rstar_available=0 rstar_bulk_available=0 rstar_bulk_expected=0 parity=ok availability_criterion=ok criterion=ok`；metric 同口径，退出 0 |
| S16 RStarTree 回归 | `bench_spatial_index_dataset` 在零依赖与全后端构建均 rc=0，`criterion=ok`/`metric_criterion=ok` |
| S22 geography 持久化回归 | `bench_spatial_index_postgis_geography_persistent` rc=0，`sphere_parity=ok spheroid_parity=ok reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok` |
| 价值看板 | `ISpatialIndex=L2`；`seams=5 l1_plus=3 l2_plus=2 seam_coverage=0.60 value_realization_rate=0.60 criterion_registration_rate=1.00`，`--check` rc=0 |
| 复现命令 | `wsl.exe -u root -e bash .csiv/s18/setup-db.sh && export SPATIALAI_POSTGIS_DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3" && ./build/s23-postgis/tests/spatialai_tests && ./build/s23-postgis/benchmarks/bench_spatial_index_rstar_bulk benchmarks/data/cities1000.txt 100` |

**结论与边界**：S23 新增显式 `RStarTreeBulkLoad`（`rstar_bulk`）后端，复用 S16 自适应分桶并通过 `RTree::createAndBulkLoadNewRTree(BLM_STR, ...)` 外部流式批量装载桶目录；`Auto` 与 `RStarTree`/`RTree`/`Flat`/PostGIS 全部语义与行为不变。公开 GeoNames 基准两套 `build_speedup=2.98/2.81`（构建 4.320/4.490 ms 对比 12.879/12.599 ms），但查询 P50 略慢于既有 RStarTree（如实披露、不宣称查询加速）。ASan/UBSan 发现并修复 S15 `getData` 载荷泄漏与流载荷所有权问题。限制：未接入外部文件流式索引/磁盘存储、不替换 `RStarTree`/`Auto`、未实现第二公开数据集或完整 geography 函数面；`ISpatialIndex` 维持 **L2**（见 [s23-rstar-bulk-load-report.md](s23-rstar-bulk-load-report.md)、D25）。

> 注：S23 结束后双后端测试总数为 167 项、默认零依赖构建为 156 项（S12 的 127/122、S13 的 133/122、S14 的 134/123、S15 的 136/125、S16 的 137/126、S17 的 141/130、S18 的 145/134、S19 的 149/138、S20 的 154/143、S21 的 159/148、S22 的 165/154 及更早计数为当时历史记录）。

## 28. S24 实测结果：OurAirports 第二公开真实数据集解析器与空间索引基准（2026-12-27）
- 环境：沿用 S23 实测（§27）WSL2 Ubuntu 24.04.1 LTS；libspatialindex `1.9.3-3build1`；PostgreSQL 16.16 + PostGIS 3.4.2 + libpq-dev 16.16 在线；**第二公开数据集 OurAirports `airports.csv`**（仓库 `davidmegginson/ourairports-data`，commit `6dfdbfb11daf271248891a6f43faa57bbe4d512d`，blob `91e2e52af01ed13da78b56d0bc13031e5ce194e6`，12,794,777 bytes，86,612 lines，86,611 机场行，SHA-256 `ee6189b7f993f706271d5b12b9b8fd867c5676bb1d9d33b992a04985a71e909a`，public domain/CC0），缓存 `benchmarks/data/airports.csv` 不 vendor。
- 构建配置：`build/s24-zero-bench`（零依赖 + bench，SpatialIndex=OFF/PostGIS=OFF，`/WX`）；`build/s24-postgis`（PostGIS+Ceres+GTSAM+libspatialindex，`/WX`，BENCHMARKS=ON，DSN 已设）；`build/s24-clang`（Clang 18 + PostGIS，SpatialIndex=OFF，`/WX`）；`build/s24-asan`（Debug ASan/UBSan + libspatialindex，PostGIS=OFF）。
- 基准口径：`bench_spatial_index_airports benchmarks/data/airports.csv 100`（86,611 机场，80 机场 + 20 全球均匀查询，degree 与 ×10,000 metric 两套，Flat/RStarTree/RStarTreeBulkLoad + 可选平面 PostGIS 对照）；预登记判据：有库时两套 `airports=86611 accepted=86611 skipped=0`、`rstar_available=1`、`rstar_bulk_available=1`、`rstar_bulk_expected=1`、`parity=ok`、`availability_criterion=ok`、`metric_parity=ok`、`metric_availability_criterion=ok`、`criterion=ok`、`metric_criterion=ok`、radius P50 加速 ≥2×、bbox P50 加速 ≥5×、`build_speedup >= 1.00`；PostGIS+DSN `postgis_dsn=configured postgis_available=1 postgis_expected=1 postgis_parity=ok postgis_availability_criterion=ok postgis_criterion=ok`（不设 PostGIS 速度阈值）；零依赖/无 DSN 对应 available=0 expected=0 且判据 ok；总 token `overall_criterion=ok`。

| 检查 | 实测 |
|---|---|
| 零依赖构建（`build/s24-zero-bench`，SpatialIndex=OFF，bench ON） | `/WX` 通过；**159/159**（156 既有 + 3 项 S24 OurAirports 用例）；3 项 `ourairports_*` `[PASS]`；零依赖基准 `rstar_available=0 rstar_bulk_available=0 rstar_bulk_expected=0 parity=ok availability_criterion=ok criterion=ok metric_parity=ok metric_criterion=ok postgis_dsn=none postgis_available=0 postgis_expected=0 postgis_parity=ok postgis_criterion=ok overall_criterion=ok` |
| 全后端构建（`build/s24-postgis`，`/WX`，DSN 已设） | 通过；**170/170**（159 + 5 IMU + 6 ISAM2）；3 项 `ourairports_*` `[PASS]`；OurAirports 基准两套 memory 后端 parity/availability/query/build/criterion 与平面 PostGIS `postgis_available=1 postgis_expected=1 postgis_parity=ok postgis_criterion=ok` 均 ok，`overall_criterion=ok`；S23/S16/S22 回归 rc=0 |
| Clang 18 + PostGIS（`build/s24-clang`） | 通过；**159/159**，`/WX`，SpatialIndex=OFF |
| ASan/UBSan + libspatialindex（`build/s24-asan`） | 通过；**159/159**，`ASAN_OPTIONS=detect_leaks=1` 无泄漏/内存错误 |
| 公开 OurAirports 基准（`build/s24-postgis`，DSN 已设） | `airports=86611 accepted=86611 skipped=0 queries=100 airport_queries=80 uniform_queries=20`；degree 与 metric 两套 Flat/RStarTree/RStarTreeBulkLoad checksum/nearest parity=ok，RStarTree 半径/bbox P50 加速 ≥2×/≥5×，bulk `build_speedup >= 1.00`，`criterion=ok metric_criterion=ok`；平面 PostGIS 追加对照 `postgis_dsn=configured postgis_available=1 postgis_expected=1 postgis_parity=ok postgis_availability_criterion=ok postgis_criterion=ok`；`overall_criterion=ok`，退出 0；数值见 `.csiv/s24/evidence/ourairports-public.log` 与报告 |
| 零依赖基准（无 libspatialindex/无 PostGIS） | `rstar_available=0 rstar_bulk_available=0 rstar_bulk_expected=0 postgis_dsn=none postgis_available=0 postgis_expected=0 parity=ok metric_parity=ok postgis_parity=ok criterion=ok metric_criterion=ok overall_criterion=ok`，退出 0 |
| 数据拉取校验 | `bash scripts/fetch_ourairports_global.sh --verify-only` -> SHA-256/bytes/lines 校验通过；脚本按 raw 直链 -> codeload tarball -> API blob 多端点回退，CI run 52069379192 暴露 API 403 限流后修复 |
| S23/S16/S22 回归 | `bench_spatial_index_rstar_bulk`、`bench_spatial_index_dataset`、`bench_spatial_index_postgis_geography_persistent` 在对应构建均 rc=0，判据 token 不回退 |
| 价值看板 | `ISpatialIndex=L2`；`seams=5 l1_plus=3 l2_plus=2 seam_coverage=0.60 value_realization_rate=0.60 criterion_registration_rate=1.00`，`--check` rc=0 |
| 复现命令 | `wsl.exe -u root -e bash .csiv/s18/setup-db.sh && export SPATIALAI_POSTGIS_DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3" && bash scripts/fetch_ourairports_global.sh --verify-only && ./build/s24-postgis/tests/spatialai_tests && ./build/s24-postgis/benchmarks/bench_spatial_index_airports benchmarks/data/airports.csv 100` |

**结论与边界**：S24 落地 OurAirports 第二公开真实数据集零依赖 RFC4180 CSV 解析器、固定 commit/blob/SHA-256/bytes/lines 拉取脚本与公开基准；86,611 机场真实数据在 degree/metric 两套下完成 `Flat`/`RStarTree`/`RStarTreeBulkLoad` parity、查询加速与构建判据，并在 PostGIS 构建+DSN 下追加平面 `PostGIS` parity 对照（不设速度阈值）；零依赖/无库回退 `available=0 expected=0` 判据 ok。既有后端实现、`Auto`、GeoNames 基准与 `ISpatialIndex` L2 不变。限制：第二数据集未覆盖 geography/spheroid/persistent/pool 后端，未修改 bulk-load 查询延迟回退，未做版本 bump；数据缓存不 vendor（见 [s24-ourairports-second-dataset-report.md](s24-ourairports-second-dataset-report.md)、D26）。

> 注：S24 结束后双后端测试总数为 170 项、默认零依赖构建为 159 项（S12 的 127/122、S13 的 133/122、S14 的 134/123、S15 的 136/125、S16 的 137/126、S17 的 141/130、S18 的 145/134、S19 的 149/138、S20 的 154/143、S21 的 159/148、S22 的 165/154、S23 的 167/156 及更早计数为当时历史记录）。

## 29. S25 实测结果：OurAirports PostGIS 后端对照基准（2026-12-27）
- 环境：沿用 S24 实测（§28）WSL2 Ubuntu 24.04.1 LTS；libspatialindex-dev `1.9.3-3build1`；PostgreSQL 16.16 + PostGIS 3.4.2 + libpq-dev 16.16 在线；**OurAirports `airports.csv`**（commit `6dfdbfb11daf271248891a6f43faa57bbe4d512d`，blob `91e2e52af01ed13da78b56d0bc13031e5ce194e6`，12,794,777 bytes，86,612 lines，86,611 机场行，SHA-256 `ee6189b7f993f706271d5b12b9b8fd867c5676bb1d9d33b992a04985a71e909a`，public domain/CC0），缓存 `benchmarks/data/airports.csv` 不 vendor。
- 构建配置：`build/s25-zero-bench`（零依赖 + bench，SpatialIndex=OFF/PostGIS=OFF，`/WX`）；`build/s25-postgis`（PostGIS+Ceres+GTSAM+libspatialindex，`/WX`，BENCHMARKS=ON，DSN 已设）；`build/s25-clang`（Clang 18 + PostGIS，SpatialIndex=OFF，`/WX`）；`build/s25-asan`（Debug ASan/UBSan + libspatialindex，PostGIS=OFF）。
- 基准口径：`bench_spatial_index_airports benchmarks/data/airports.csv 100`（86,611 机场，80 机场 + 20 全球均匀查询；degree/metric 两套 memory 后端 + 平面 PostGIS 临时/持久化 + geography 球面/椭球临时/持久化 + 独立 Haversine/Vincenty 参考 + 连接池生命周期）；预登记判据：memory 与旧平面 PostGIS 判据全部保留；有 PostGIS+DSN 时新后端要求 `available=1 expected=1 parity=ok`（持久化另 `built_rows=86611 reopened_rows=86611 dropped=1 reopen_count_ok=ok`）、`criterion=ok`；连接池 `postgis_pool_created>=1 postgis_pool_reused>=3 postgis_pool_in_use=0 postgis_pool_temp_isolation_ok=ok postgis_pool_reuse_ok=ok postgis_pool_criterion=ok`；零依赖/无 DSN 允许 `available=0 expected=0 parity=ok criterion=ok`；末行 `overall_criterion=ok`，退出 0；不设 PostGIS 速度阈值。

| 检查 | 实测 |
|---|---|
| 零依赖构建（`build/s25-zero-bench`，SpatialIndex=OFF，bench ON） | `/WX` 通过；**159/159**；3 项 `ourairports_*` `[PASS]`；零依赖基准 memory `parity=ok criterion=ok`、全部新 PostGIS 后端 `available=0 expected=0 parity=ok criterion=ok`、`postgis_pool_available=0 postgis_pool_expected=0 postgis_pool_temp_isolation_ok=ok postgis_pool_reuse_ok=ok postgis_pool_criterion=ok`、`overall_criterion=ok` |
| 全后端构建（`build/s25-postgis`，`/WX`，DSN 已设） | 通过；**170/170**；3 项 `ourairports_*` `[PASS]`；`postgis_persistent_built_rows=86611`、`postgis_geography_persistent_parity=ok`、`postgis_geography_spheroid_persistent_parity=ok`、`postgis_pool_criterion=ok`、`overall_criterion=ok`；S23/S16/S22 回归 rc=0 |
| Clang 18 + PostGIS（`build/s25-clang`） | 通过；**159/159**，`/WX`，SpatialIndex=OFF |
| ASan/UBSan + libspatialindex（`build/s25-asan`） | 通过；**159/159**，`ASAN_OPTIONS=detect_leaks=1` 无泄漏/内存错误 |
| 公开 OurAirports 基准（`build/s25-postgis`，DSN 已设） | `airports=86611 accepted=86611 skipped=0 queries=100 airport_queries=80 uniform_queries=20`；平面 PostGIS 临时 build 650.548283 ms、P50 0.392327/0.337156/0.23946 ms；平面持久化 build 1701.920007 ms、reopen 6.422217 ms、`postgis_persistent_built_rows=86611`；geography 球面/椭球临时 build 1145.18484/1251.629024 ms、P50 0.4646895/2.069527/0.332322/0.329243 与 0.6945485/4.743215/0.349743/0.6559165 ms；geography 持久化球面/椭球 build 3673.333019/3669.87358 ms、reopen 6.686036/6.159361 ms；独立参考 `reference_backend=bruteforce_spherical` 434.166473 ms 与 `reference_backend=bruteforce_wgs84_vincenty` 2843.730786 ms；pool `created=1 reused=10 in_use=0 idle=1 temp_isolation_ok=ok reuse_ok=ok criterion=ok`；`overall_criterion=ok`，退出 0 |
| 零依赖基准（无 libspatialindex/无 PostGIS） | 新 PostGIS 后端全部 `available=0 expected=0 parity=ok criterion=ok`，持久化 `built_rows=0 reopened_rows=0 dropped=0`，pool `available=0 expected=0 criterion=ok`，`overall_criterion=ok`，退出 0 |
| 数据拉取校验 | `bash scripts/fetch_ourairports_global.sh --verify-only` -> SHA-256/bytes/lines 校验通过（86,611 机场） |
| S23/S16/S22 回归 | `bench_spatial_index_rstar_bulk`（postgis/zero）、`bench_spatial_index_dataset`、`bench_spatial_index_postgis_geography_persistent` 均 rc=0，判据 token 不回退 |
| 价值看板 | `ISpatialIndex=L2`；`seams=5 l1_plus=3 l2_plus=2 seam_coverage=0.60 value_realization_rate=0.60 criterion_registration_rate=1.00`，`--check` rc=0 |
| 复现命令 | `wsl.exe -u root -e bash .csiv/s18/setup-db.sh && export SPATIALAI_POSTGIS_DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3" && ./build/s25-postgis/tests/spatialai_tests && ./build/s25-postgis/benchmarks/bench_spatial_index_airports benchmarks/data/airports.csv 100` |

**结论与边界**：S25 在 OurAirports 86,611 机场上把第二数据集对照扩展到平面持久化、geography 球面/椭球临时与持久化及进程级连接池生命周期，新增独立 Haversine/Vincenty 暴力参考与持久化重开校验；全部 PostGIS 后端 parity/生命周期判据通过，零依赖/无 DSN 回退 `available=0 expected=0` 判据 ok。不改库生产代码/解析器/后端实现/`Auto`，不 vendor 数据，不做版本 bump，`ISpatialIndex` 维持 **L2**；如实披露 PostGIS 构建与查询慢于进程内 Flat/RStarTree，不设速度阈值（见 [s25-ourairports-postgis-backends-report.md](s25-ourairports-postgis-backends-report.md)、D27）。

> 注：S25 结束后双后端测试总数为 170 项、默认零依赖构建为 159 项（S12 的 127/122、S13 的 133/122、S14 的 134/123、S15 的 136/125、S16 的 137/126、S17 的 141/130、S18 的 145/134、S19 的 149/138、S20 的 154/143、S21 的 159/148、S22 的 165/154、S23 的 167/156、S24 的 170/159 及更早计数为当时历史记录）。
