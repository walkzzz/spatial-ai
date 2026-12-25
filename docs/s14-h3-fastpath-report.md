# S14 — H3 球面索引多分辨率快速路径与公开全球基准升级（`ISpatialIndex` 维持 L1）

- **日期**：2026-12-25
- **分支/基线**：`main`，起点 `4c448c4`（S13 收口）；本轮为 Phase 4 backlog 的 D9/D14 revisit trigger 兑现
- **规格/任务/验证**：`.csiv/s14/规格卡.md`、`.csiv/s14/任务卡.md`、`.csiv/s14/验证矩阵.md`
- **决策**：`docs/decisions.md` D16

## 1. 背景与目标

S12（G5）在公开 GeoNames `cities1000.txt`（135,233 城市）上量化了 H3 后端的限制：固定 res 9 分桶，
半径超过 40 环（约 6.8 km）后退化为扫描已占用格网 + 全表排序，10/100/1000 km 半径查询 P50 约
16.6–18.1 ms，慢于暴力参考约 5.6 ms；bbox 与 nearest 也是全表线性扫描。S14 不改公开 API、不新增
第三方依赖，只优化 H3 后端的实现路径：

1. 半径查询按半径选择 H3 多分辨率档位（`{9, 6, 3, 0}`），用 `gridDisk` 枚举候选格网，按 cell 排序
   去重后只对命中桶内条目做几何过滤；
2. bbox / nearest 引入 0.25° 纬度带（720 条）辅助桶：bbox 只扫覆盖纬度带；nearest 先扫查询带，
   再按南北两侧纬度带的大圆下界择优扩带，两侧下界均大于当前最优距离时停止；
3. 所有筛选项仍以精确大圆距离 / 经纬度闭区间判定，跨日界线、极区、倒置盒、整球、并列 tie-break
   语义保持与暴力参考一致；
4. 基准程序新增 H3 与暴力参考的加速比输出及**预登记判据**，任一不满足返回非零退出：
   - H3 可用时：`parity=ok`，且 10/100/1000 km 半径 P50 加速各 ≥5×、2° bbox P50 加速 ≥3×、
     nearest P50 加速 ≥5×；
   - H3 构建耗时 ≤ S12 基线 `166.86 ms` 的 3×（≤500.6 ms）；
   - H3 未编译时：只要求 geohash 与暴力参考 `parity=ok`，不产出速度数字。

`ISpatialIndex` 等级维持 **L1**：本轮是 H3 后端性能修复，不是 R*-tree/PostGIS 平面索引后端，不改变
D5 对 L2 的定义，也不把 H3 宣称为 L2 能力。

## 2. 实现要点

- **多分辨率半径**：档位为 `{9, 6, 3, 0}`，按 `getHexagonEdgeLengthAvgM(res)` 取平均边长，选最细且
  `k <= 40` 的档位；`k = ceil(radius / (1.3·edge)) + 2`。1.3 倍安全系数与额外 2 环来自 S14 环形几何探测
  （`.csiv/s14/evidence/h3-ring-probe.log`：覆盖半径/环数约 1.20–1.55 倍平均边长，且公开数据 135,233 城市
  parity 验证）；`k` 越小候选格网越少。
- **候选过滤**：`gridDisk` 返回 cell 排序去重后遍历 `unordered_map<H3Index, vector<size_t>>` 桶；
  先用单位球向量点积与 `1e-12` 余量做快速拒绝，再以 `great_circle_distance` 做精确闭区间判定。
  覆盖半径达到 `πR` 时直接返回全部条目；`gridDisk` 失败时退回全表扫描。过大的半径（`πR` 以上）
  与极区/日界线语义由既有边界点和本 S14 新用例覆盖。
- **纬度带辅助桶**：插入时同步写入 720 条 0.25° 纬度带；bbox 仅遍历 `[lat_lo, lat_hi]` 覆盖的带，
  按经纬度闭区间精确过滤并保留跨日界线（`lon_min > lon_max`）、极区、倒置与整球语义；
  nearest 从查询纬度带开始，按南北带的大圆下界扩带并在两侧下界均大于当前最优距离时剪枝，
  并列距离按最小插入序号打破（与暴力参考一致）。
- **接口与注释**：`spherical_index.hpp` 头部注释、`SphericalIndexBackend::H3` 说明与
  `make_h3_spherical_index` 的 `@details` 更新为多分辨率半径 + 0.25° 纬度带剪枝与精确过滤；
  `h3_cell_id`、`make_h3_spherical_index`、零依赖不可用态保持兼容。
- **测试**：`tests/test_gis.cpp` 新增 `h3_multilevel_large_radius_and_nearest_parity`
  （`SPATIALAI_TEST_HAS_H3` 条件体；零依赖构建分支为空仍计入用例数），构造 1200 个 Fibonacci 全球点 +
  12 个既有边界点，覆盖 10/100/1000/3000 km 半径、跨日界线/极区 bbox、跨日界线/极区 nearest、
  并列与锚点；H3-only 与双后端/H3 构建均通过。

## 3. TDD RED 证据（实现前）

先用 `.csiv/s14/red.sh` 临时恢复 `git HEAD` 的旧 H3 源码、重建基准并运行（trap 自动恢复新版源码）：

```text
red-bench-rc = 1（旧实现）
parity=ok
h3_radius_10km_speedup=0.3371701564
h3_radius_100km_speedup=0.3353980535
h3_radius_1000km_speedup=0.3345253978
h3_bbox2deg_speedup=0.9442049332
h3_nearest_speedup=1.022493556
criterion=fail
```

旧实现在公开数据上的 10/100/1000 km P50 约 16.8–17.1 ms、bbox 135.7 µs、nearest 5.61 ms，
加速比均不满足预登记判据，真实 RED 成立。日志：`.csiv/s14/evidence/red-criterion-bench.log`、
`red-build.log`。

## 4. 验证结果

### 4.1 多工具链构建与测试

环境：WSL2 Ubuntu 24.04、g++ 13.3.0、CMake 3.28.3、Ninja、Clang 18.1.3；Ceres 2.2.0、GTSAM 4.2.0、
Eigen 3.4.0；H3 本地前缀 `/home/dev/h3-local/usr`。全部开启 `/WX`（`SPATIALAI_WARNINGS_AS_ERRORS=ON`）。

| 构建 | 配置 | 结果 |
|---|---|---|
| 双后端 + H3 + bench（`build/s14`） | Ceres/GTSAM/H3 ON，Release，`/WX` | **134/134** 通过（`tests/spatialai_tests`），`SPATIALAI_HAS_H3=ON` |
| GTSAM-only（`build/s14-gtsam`） | GTSAM ON，H3/Ceres OFF，BENCHMARKS=ON | **134/134** 通过 |
| 零依赖 + bench（`build/s14-zero-bench`） | 全 `WITH_*=OFF`，BENCHMARKS=ON | **123/123** 通过（新增 H3 条件用例计数 +1，分支为空） |
| Clang 18 零依赖 + bench（`build/s14-clang`） | Clang 18，全 `WITH_*=OFF` | **123/123** 通过 |
| ASan（`build/asan` preset） | Debug + ASan/LSan | **123/123** 通过，无 ASan/泄漏报错 |
| 格式 | `clang-format --dry-run --Werror` 全仓 | 0 违规（见 `.csiv/s14/evidence/format-check.log`） |

### 4.2 公开 GeoNames 全球基准（`build/s14`，parity=ok / criterion=ok）

数据与 S12 相同：固定镜像 commit `f116e7280babe97675646beb4d24c8e4bc4565f7` 的
`cities1000.txt`（23,121,235 bytes、135,233 城市、SHA-256 `2da58594ccb70088a3ecefa18acf50ee129b5e05c3db207e668bfffb27bdf6ae`），
100 查询（80 真实城市 + 20 全球均匀）。日志：`.csiv/s14/evidence/dual-global-index.log`。

| 指标（命中均值） | 暴力参考 P50 / P85 / P95 (ms) | geohash P50 / P85 / P95 (ms) | H3 P50 / P85 / P95 (ms) | H3 加速比（P50） |
|---|---|---|---|---|
| 10 km 半径（6.54） | 5.4792 / 5.9864 / 6.4761 | 0.01362 / 0.01956 / 0.02514 | **0.00942 / 0.01237 / 0.01636** | **581.8×** |
| 100 km 半径（264.52） | 5.4691 / 5.9761 / 6.2668 | 0.05974 / 0.15781 / 0.19862 | **0.19498 / 0.28096 / 0.36657** | **28.0×** |
| 1000 km 半径（11053.18） | 5.5368 / 6.0505 / 6.3751 | 0.92265 / 4.9239 / 6.3726 | **0.50127 / 1.71253 / 2.05038** | **11.0×** |
| 2° 包围盒（305.47） | 0.12753 / 0.17993 / 0.19766 | 0.05303 / 0.13931 / 0.18244 | **0.03018 / 0.06140 / 0.08179** | **4.2×** |
| nearest（1） | 5.6393 / 6.1707 / 6.7486 | 4.5835 / 5.2053 / 5.4482 | **0.04112 / 0.09353 / 0.17457** | **137.2×** |
| 构建 135,233 点 | 1.06 ms | 47.03 ms | **238.11 ms** | —（≤500.6 ms 判据通过） |

- `h3_available=1 parity=ok criterion=ok`，H3 构建 `238.11 ms`（S12 基线 `166.86 ms` 的 1.43×，
  低于 3× 上限 `500.6 ms`）。
- 与 S12 基线对比：H3 半径 10/100/1000 km P50 从约 16.6–18.1 ms 降到 0.009/0.195/0.501 ms；
  bbox 从 163 µs 降到 30.2 µs；nearest 从 5.85 ms 降到 0.041 ms。geohash 路径未被修改，
  仍保持与暴力参考逐项 parity，作为参照留在表中。
- 零依赖（H3=OFF）基准：`h3_available=0 parity=ok criterion=ok`
  （`.csiv/s14/evidence/zero-bench-global-index.log`），确认不把 H3 加速数字暴露给未编译 H3 的构建。
- 开发期 H3-only 迭代（`.csiv/s14/evidence/global-index-bench-h3.log`）与双后端重复运行显示
  1000 km 加速 `11.0–13.1×`、2° bbox `4.2–6.0×`、H3 构建 `215–270 ms`，方向一致且均满足预登记判据；
  正式数字以最终双后端日志 `dual-global-index.log` 为准。

## 5. 限制与边界

- H3 档位仅有 `{9, 6, 3, 0}` 四档；超过当前最细/最粗档位 k 限制时按上述规则选档，覆盖半径达到
  `πR` 时返回全部条目；`gridDisk` 失败或 H3 未编译时退回全表扫描，正确性优先。
- 1.3 倍 pitch 系数来自 9 档×k 的环形几何探测与公开数据 parity 交叉验证，不是解析定理；若未来改变
  H3 版本或增加档位，必须复跑 `h3_ring_probe` 与公开基准（D16 revisit trigger）。
- H3 构建耗时仍高于 geohash（约 4.5×），这是多分辨率父格与纬度带双索引的代价；构建判据只要求
  ≤3× S12 H3 基线，已满足。
- 不新增数据集（仍为 GeoNames cities1000）；不改变 `ISpatialIndex` L1 等级，不宣称 R*-tree/PostGIS。
- 基准延迟为 WSL2 单机共享环境测量，绝对毫秒值存在运行间波动；判据以同次运行内 H3 与暴力参考的
  加速比及 parity 为准，日志保留完整分位数。

## 6. 过程问题与收口

本轮在 `.csiv/issues.jsonl` 记录 7 项过程问题（2 major + 5 minor）：H3 配置遗漏 `CMAKE_PREFIX_PATH`、
RED 基准首次误用新源码目标、WSL/PowerShell 内联命令 `$?` 展开、探针 `TMPDIR` 不可写、bbox 球冠/
nearest 倍增剪枝收益不足、1000 km 加速首测 5.99× 余量不足、中文 docs 读取乱码。均已修复并以
测试/基准/脚本沉淀，按 `关闭问题.py --strict` 关闭；处置见 `.csiv/s14/close-issues.sh` 与
`.csiv/复盘报告.md`。

## 7. 复现命令

```bash
# 公开数据校验与基准（双后端 + H3）
bash scripts/fetch_geonames_global.sh --verify-only
./build/s14/benchmarks/bench_spherical_index_dataset benchmarks/data/cities1000.txt 100

# 零依赖基准（H3=OFF，只要求 geohash parity）
./build/s14-zero-bench/benchmarks/bench_spherical_index_dataset benchmarks/data/cities1000.txt 100
```

## 8. 关联文档

- 价值账本与看板：`docs/value-ledger.json`、`docs/value-dashboard.md`
- 决策：`docs/decisions.md` D16（H3 多分辨率 + 纬度带剪枝、预登记判据、构建约束、L1 不变）
- 迭代记录：`docs/sprints.md` S14、`docs/roadmap.md` §3/§4/§9、`docs/testing-system.md`、
  `docs/environment-matrix.md` §18、`CHANGELOG.md`
- 规格与证据：`.csiv/s14/`（规格卡、任务卡、验证矩阵、`evidence/`、脚本）