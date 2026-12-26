# S16 执行报告：RStarTree 自适应分桶、延迟 `build()` 与米制缩放公开基准

- 日期：2026-12-26；Sprint：`S16-RSTAR-ADAPTIVE-BUILD`；基线：`da92001`（S15 收口）；CSIV 1.34.0。
- 变更范围：`modules/gis/include/spatialai/gis/index.hpp`、`modules/gis/src/spatial_index_backends.cpp`、`modules/gis/src/index.cpp`、`tests/test_gis.cpp`、`benchmarks/bench_spatial_index_dataset.cpp`、文档与台账（`.csiv/s16/`）。

## 1. 背景与目标

S15 显式 `SpatialIndexBackend::RStarTree`（`rstar`）在公开 GeoNames cities1000 平面基准上达到 `parity=ok criterion=ok`，但台账与 D17 如实登记了两个缺口：

1. **固定 1 坐标单位分桶**：适配平面经纬度度制，但在米制坐标（如 1 km 量级或 10⁴ 倍缩放）下退化为近点级目录，桶粒度不再自适应；
2. **构建耗时 70.99 ms 高于 Flat 1.58 ms（约 44.9×）**：每个新桶即时插入 `RV_RSTAR`，没有可选的批式收尾。

S16 目标：

1. 为 `ISpatialIndex` 增加可选 `build()` 收尾接口，保持旧后端源码兼容；
2. 将 `RStarTree` 改为**延迟收集 + 自适应分桶 + `build()` 批式构建**，同一实现同时适配经纬度与米制坐标尺度；
3. 公开基准增加 **metric ×10,000** 套件，并以预登记判据（总构建 ≤50.0 ms、半径 ≥2×、bbox ≥5×、parity）验证；
4. 修复过程中暴露的 `Flat::nearest` 负 id 距离写回缺陷，并用新增测试钉住。

## 2. 预登记判据（未下调）

规格卡（`.csiv/s16/规格卡.md`）在实现前预登记：

- **C1 正确性**：旧测试不回退；零依赖 126、双后端/GTSAM-only 137、Clang 18 126、ASan 126；全仓 clang-format 0 违规。
- **C2 公开经纬度套件**：`parity=ok`；1° 半径 P50 ≥2×；2° bbox P50 ≥5×；nearest 最小距离 parity（容差 1e-9，允许并列）；RStarTree 总构建（`insert`+`build()`）≤50.0 ms。
- **C3 米制缩放套件**：同一 GeoNames 坐标与查询（含半径、半盒、边界）整体 ×10,000；`parity=ok`；半径 P50 ≥2×、bbox P50 ≥5×、nearest parity、总构建 ≤50.0 ms。
- **C4 零依赖**：`rstar_available=0 parity=ok criterion=ok` 退出 0；显式 `RStarTree` 返回 `nullptr`、`Auto` 回退 `flat` 不变。
- **C5 旧合成基准**：`bench_spatial_index` 保持 `parity=ok`；`Auto`/`RTree` 名称仍为 `rtree`。
- **C6 文档与门禁**：新增本报告与 `docs/design-development-process-overview.md`、D18、`environment-matrix.md` §20、ledger 更新；`value_dashboard.py --check` 与 `verify.sh` 全链 rc=0；CI 连续两绿。
- **非目标**：不接 PostGIS、不新增第二公开真实数据集（米制套件是同数据缩放，不冒充第二数据集）、不改 `Auto`/`RTree`、不引入 libspatialindex `createAndBulkLoadNewRTree` 外部流式 API、不做版本 bump。

## 3. 实现要点

### 3.1 公开 API

- `ISpatialIndex` 新增 `virtual void build() {}`（默认空实现，旧 `Flat`/`RTree` 后端无需改动）；
- `SpatialIndexBackend` 枚举与工厂保持不变：`RStarTree` libspatialindex 可用时返回自适应 `RStarTreeSpatialIndex`（`name()=="rstar"`），零依赖返回 `nullptr`；`Auto`/`RTree` 仍为点级 `rtree`（零依赖 `Auto` 回退 `flat`）。

### 3.2 自适应分桶与延迟 `build()`（`RStarTreeSpatialIndex`）

- `insert`：仅校验坐标有限并追加到 `points_`，置 `dirty_=true`；异常保持 `noexcept` 语义（失败不改变 `size()`）；
- `build()`：
  1. `dirty_ == false` 时幂等返回；空集合释放树并清 dirty；
  2. 遍历 `points_` 求包围盒 `[min_x,max_x]×[min_y,max_y]`；
  3. 目标桶数 `ceil(n / 32)`（`kTargetPointsPerBucket=32`），`cell = sqrt(area / target)`；退化面积用 `span / sqrt(target)`，仍无法得到正有限值时回退 `1.0`，并设 `max(1, |coord|max) × 1e-12` 下限防零；
  4. 清空旧目录后创建内存 `RV_RSTAR`（`fillFactor=0.7`、`indexCapacity=16`、`leafCapacity=16`、`dimension=2`），以 `(origin_x, origin_y) = (min_x, min_y)` 为原点，按 `floor((x-origin_x)/cell)`、`floor((y-origin_y)/cell)` 归桶；
  5. 每个非空桶作为 R*-tree 一个 `Region` 目录项（payload 为桶下标 `uint32_t`），桶内点为连续 `StoredPoint`；
  6. 若构造中途抛异常，释放树/桶并保持 `dirty_=true`，下次查询/显式 `build()` 重试；
- 查询：`within_radius`/`within_bbox`/`nearest` 入口先判空点集；`range_scan` 与 `nearest` 通过 `ensure_built()` 惰性触发 `build()`，之后沿用 S15 精确闭区间过滤与 nearest `最近桶上界 D + ±D 桶精化`；
- 变更语义：`build()` 后继续 `insert` 标 `dirty_=true`，下次查询自动重建；`clear()` 重置点集、目录、origin/cell 与 dirty；`size()` 返回 `points_.size()`；
- 分桶参数调整：初始目标 8 点/桶实测构建 30.72 ms（degree）/ 33.65 ms（metric），已满足 ≤50 ms；调至 16 点/桶测得 18.65/20.07 ms，但宿主机负载波动时仍出现 233.96 ms 的离群点；最终调至 32 点/桶，静默权威轮总构建降至 **16.41 / 11.64 ms**（连续三次 12.54–13.95 / 12.23–13.31 ms），查询加速仍保持 10–16×，为 CI 机器波动留出余量，预登记判据未改动。

### 3.3 缺陷修复：`Flat::nearest` 负 id 距离写回

新增测试包含合法负 id（`-20..43`、重复 id 7、负 id -2）。测试发现：

- `SpatialIndex::nearest` 用 `best >= 0` 判断是否写回距离，当最近条目 id 为负数时返回了 id 却没有写入 `*distance`；
- 原测试断言 `nearest >= 0` 与 `ISpatialIndex` 契约“负 id 合法保留”矛盾。

修复：`Flat::nearest` 改为 `bool found` 判定，找到即写回距离；测试改为比较两后端 nearest id 与距离（不再假设 id 非负）。新增用例 `rstar_adaptive_metric_parity` 同时钉住该行为。

### 3.4 公开基准扩展

`bench_spatial_index_dataset`：

- 读取固定 SHA-256 的 GeoNames cities1000（135,233 城市，commit `f116e72`）；
- degree 套件：`(lon,lat)` 平面点、100 查询（80 真实城市 + 20 全球均匀）、1° 半径、2° bbox（边界 ±180/±90）、nearest；
- metric 套件：同一坐标、查询、半径、半盒与边界整体 ×10,000；
- 每套分别计时 `insert`、`build()`（`finalize_ms`）与总 `build_ms`；Flat 的 `build()` 为空实现；
- 输出保留 S15 关键 token，并新增 `insert_ms`、`finalize_ms`、`rstar_build_ms`、`build_criterion`、`radius1deg_criterion`、`bbox2deg_criterion`，metric 套件以 `metric_` 前缀输出，最终 `criterion=ok/fail` 为两套合取；零依赖两套均 `rstar_available=0 parity=ok criterion=ok`。

## 4. 验证结果（最终证据）

> 权威静默轮日志见 `.csiv/s16/evidence/rstar-public.log`；数值随运行有正常波动，预登记判据为硬门。

### 4.1 构建与测试

| 构建 | 配置 | 结果 |
|---|---|---|
| `build/s16-rstar` | Ceres+GTSAM+libspatialindex，`/WX`，bench | 137/137 通过 |
| `build/s16-gtsam` | GTSAM-only，`/WX`，bench | 137/137 通过 |
| `build/s16-zero-bench` | 零依赖 + bench | 126/126 通过 |
| `build/s16-clang` | Clang 18 零依赖 + bench | 126/126 通过 |
| `build/asan` | Debug ASan/UBSan（零依赖） | 126/126 通过，无 ASan/UBSan 报错 |

新增测试：`rstar_adaptive_metric_parity`（条件体：libspatialindex 可用时跑经纬度+米制点集与 Flat parity、`build()` 幂等、build 后插入、clear；不可用时检查显式后端返回 `nullptr` 且 `Auto` 回退 `flat`）；`spatial_index_contract_all_backends` 增加 `build()` 调用；测试总数 125→126（零依赖/Clang/ASan）、136→137（双后端/GTSAM-only）。

### 4.2 公开索引基准（权威运行）

`dataset=benchmarks/data/cities1000.txt cities=135233 accepted=135233 skipped=0 queries=100 city_queries=80 uniform_queries=20`，`rstar_available=1 criterion=ok`。

**degree 套件**

| 指标 | Flat P50 / P85 / P95 (ms) | RStarTree P50 / P85 / P95 (ms) | P50 加速 | 命中均值 |
|---|---|---|---|---|
| 构建（insert / finalize / total） | 1.316108 / 0.000245 / **1.316353** | 1.30816 / 15.104112 / **16.412272** | 0.0802×（12.47× 慢） | — |
| 1° 平面半径 | 0.1058615 / 0.12643605 / 0.2343993 | 0.007564 / 0.0153811 / 0.041311 | **13.99543892×** | 252.56 |
| 2°×2° bbox | 0.1177965 / 0.15712795 / 0.20564775 | 0.0072995 / 0.019131 / 0.0270441 | **16.13761217×** | 310.72 |
| nearest | 0.1009275 / 0.1208009 / 0.1446991 | 0.0082755 / 0.0122404 / 0.015455 | **12.19593982×** | — |

**metric ×10,000 套件**

| 指标 | Flat P50 / P85 / P95 (ms) | RStarTree P50 / P85 / P95 (ms) | P50 加速 | 命中均值 |
|---|---|---|---|---|
| 构建（insert / finalize / total） | 1.860096 / 0.000775 / **1.860871** | 1.278725 / 10.362765 / **11.64149** | 0.1598×（6.26× 慢） | — |
| 1° 平面半径（×10⁴） | 0.1041435 / 0.11691645 / 0.13795055 | 0.00747 / 0.01509715 / 0.0182881 | **13.94156627×** | 252.56 |
| 2°×2° bbox（×10⁴） | 0.1191215 / 0.15688135 / 0.1883096 | 0.01124 / 0.0184513 / 0.02681765 | **10.59799822×** | 310.72 |
| nearest（×10⁴） | 0.1030245 / 0.12976885 / 0.1759383 | 0.0102995 / 0.0143095 / 0.02295215 | **10.00286422×** | — |

结论：两套均 `parity=ok`，半径加速 13.94–14.00×（≥2×）、bbox 10.60–16.14×（≥5×），总构建 11.64–16.41 ms（≤50.0 ms）；metric 与 degree 的命中均值一致（252.56 / 310.72），证明分桶对平移/尺度缩放保持一致几何语义。重复运行（含宿主机负载波动）中两套 `criterion` 均为 `ok`，预登记阈值未下调。

零依赖构建（`.csiv/s16/evidence/zero-rstar-public.log`）：`rstar_available=0 parity=ok criterion=ok`（metric 套件同），rc=0；旧合成基准 `bench_spatial_index`（`.csiv/s16/evidence/legacy-bench.log`）：`parity=ok`，`Auto`/`RTree` 仍输出 `backend=rtree`。

### 4.3 价值看板与文档

- `ISpatialIndex` 维持 **L2**（自适应 R*-tree 后端，L2 证据增强）；
- 看板指标保持 `seams=5 l1_plus=3 l2_plus=2 seam_coverage=0.60 value_realization_rate=0.60 criterion_registration_rate=1.00`；
- 新增 D18、environment-matrix §20、本报告与 `docs/design-development-process-overview.md`；README、README.zh-CN、roadmap、sprints、testing-system、CHANGELOG、value-ledger、value-dashboard 同步；
- `verify.sh` 全链 rc=0，`value_dashboard.py --check` rc=0，全仓 clang-format 0 违规。

## 5. 等级结论与限制

`ISpatialIndex` 维持 **L2**；S16 关闭 S15 的两个实现 gap（固定 1 单位分桶与 70.99 ms 构建），但如实保留：

1. **PostGIS 客户端未接**；
2. **公开平面基准仅 GeoNames cities1000 一个数据集**（metric 套件是同一数据的 ×10,000 缩放，不是第二真实数据集）；
3. **`Auto`/`RTree` 不自动切换到 `RStarTree`**，保持 D5 兼容语义；
4. **未引入 libspatialindex `createAndBulkLoadNewRTree` 外部流式 bulk-load**（当前为应用侧延迟收集 + 桶目录批量构建）；
5. **最近邻并列**允许返回任意等距条目（契约如此，基准按最小距离 parity）；
6. 构建虽降至约 11.6–16.4 ms，仍高于 Flat 约 1.3–1.9 ms（约 6–12×），这是 R*-tree 目录构建的固定成本，已如实披露且满足预登记 ≤50 ms 判据。

## 6. 复现命令

```bash
# 数据校验
bash scripts/fetch_geonames_global.sh --verify-only

# 双后端构建与测试
cmake -S . -B build/s16-rstar -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON -DSPATIALAI_BUILD_BENCHMARKS=ON \
  -DSPATIALAI_BUILD_APPS=OFF -DSPATIALAI_BUILD_EXAMPLES=OFF \
  -DSPATIALAI_WITH_SPATIALINDEX=ON -DSPATIALAI_WITH_CERES=ON -DSPATIALAI_WITH_GTSAM=ON \
  -DSPATIALAI_WITH_H3=OFF -DSPATIALAI_WITH_OPENCV=OFF -DSPATIALAI_WITH_OPEN3D=OFF
cmake --build build/s16-rstar -j
./build/s16-rstar/tests/spatialai_tests

# 公开基准（degree + metric ×10000）
./build/s16-rstar/benchmarks/bench_spatial_index_dataset benchmarks/data/cities1000.txt 100
./build/s16-rstar/benchmarks/bench_spatial_index

# 零依赖回退
./build/s16-zero-bench/benchmarks/bench_spatial_index_dataset benchmarks/data/cities1000.txt 100
```

## 7. CI 与收口证据

- 本地证据目录：`.csiv/s16/evidence/`（RED 编译失败、五套构建/测试、公开基准、零依赖基准、legacy 合成基准、verify-summary、doc-audit、value-dashboard、format-check、ci-run 日志）；
- CI 推送后要求连续两次 11/11 jobs success，公开基准日志出现 `rstar_available=1 parity=ok criterion=ok` 与 `metric_parity=ok metric_criterion=ok`，`rstar_build_ms` ≤50.0 ms；
- 复盘/度量/问题关闭记录：`.csiv/issues.json`、`.csiv/复盘报告.md`、`.csiv/state.json`、`.csiv/s16/执行报告.md`。