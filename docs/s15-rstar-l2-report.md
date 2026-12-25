# S15 执行报告：显式 R*-tree 后端与公开全球城市平面基准（`ISpatialIndex` L1 → L2）

- 日期：2026-12-25；Sprint：`S15-RSTAR-L2-PUBLIC`；基线：`8daf2e3`（S14 收口）；CSIV 1.27.0。
- 变更范围：`modules/gis/include/spatialai/gis/index.hpp`、`modules/gis/src/spatial_index_backends.cpp`、`tests/test_gis.cpp`、`benchmarks/bench_spatial_index_dataset.cpp`、`benchmarks/CMakeLists.txt`、`.github/workflows/ci.yml`、文档与台账。

## 1. 背景与目标

`docs/value-ledger.json` 中 `ISpatialIndex` 在 S14 后仍为 **L1**，gap 写明「平面接缝未达 L2（缺 R*-tree/PostGIS 真实后端）」，next_action 要求「评估 `ISpatialIndex` L2（R*-tree/PostGIS 平面索引后端）；扩展公开真实数据集对照」。S3 的 `RTree` 虽已使用 `RV_RSTAR` 配置，但只有合成 10⁵ 点基准，且没有显式 R*-tree 生产后端标识与公开真实数据平面基准。

S15 目标：

1. 新增显式 `SpatialIndexBackend::RStarTree`（名称 `rstar`），保留 `Auto`/`RTree`（名称 `rtree`）兼容语义；
2. 新增公开 GeoNames cities1000 平面索引基准 `bench_spatial_index_dataset`，以预登记判据验证收益；
3. 以真实后端 `/WX`、公开数据基准、零依赖回退与文档证据支撑 `ISpatialIndex` L1 → **L2**。

## 2. 预登记判据与首轮失败处置

规格卡（`.csiv/s15/规格卡.md`）在实现前预登记：

- `parity=ok`；
- 1° 平面欧氏半径 P50 加速 ≥ **2×**；
- 2°×2° bbox P50 加速 ≥ **5×**；
- nearest 仅报告 P50/P85/P95 与加速比（不设阈值）；构建耗时如实报告；
- 零依赖构建 `rstar_available=0 parity=ok` 且退出 0；测试零依赖 123→125、双后端 134→136。

首轮点级 R*-tree 实现实测：`parity=ok`，半径 2.58×、bbox **2.49×**、nearest 2.42×，`criterion=fail`。按 CSIV 立即记录为 major 问题（`.csiv/issues.jsonl`），**未下调阈值**。随后两步定位：

1. 在访问器内直接做精确闭区间过滤，消除候选向量二次扫描；实测 bbox 仍约 2.09×（点级访问器每次命中约 190 ns，310 次命中即约 58 µs）；
2. 改为 **R*-tree 目录 + 1 坐标单位点桶**：`RV_RSTAR` 索引 1×1 单元区域，桶内连续扫描做精确过滤；公开基准 bbox 提升到 **17.17×**，半径 **13.33×**，nearest **10.87×**，构建从约 5.4 s 降到 **70.99 ms**，`criterion=ok`。

最终判据全部满足，预登记阈值保持不变。过程问题 3 条（major 1 / minor 2，另 1 条为 WSL 后台任务配额耗尽）已记录并在收口时关闭。

## 3. 实现要点

### 3.1 公开 API

- `SpatialIndexBackend` 新增 `RStarTree`；
- `make_spatial_index(SpatialIndexBackend::RStarTree)`：libspatialindex 可用时返回 `RStarTreeSpatialIndex`（`name()=="rstar"`），零依赖构建返回 `nullptr`；
- `Auto` 与显式 `RTree` 保持历史行为：可用时均为点级 `RTreeSpatialIndex`（`name()=="rtree"`），零依赖时 `Auto` 回退 `flat`、显式 `RTree` 返回 `nullptr`；
- `ISpatialIndex` 虚接口、`Flat` 语义与全部旧调用点不变。

### 3.2 显式 R*-tree 分桶目录（`RStarTreeSpatialIndex`）

- libspatialindex `RTree::createNewRTree(..., fillFactor=0.7, indexCapacity=16, leafCapacity=16, dimension=2, RV_RSTAR, ...)`，内存存储；
- 点按 `floor(x)`、`floor(y)` 归入 1×1 坐标单元；每个非空单元对应 `R*-tree` 一个 `Region` 目录项，payload 为桶下标（`uint32_t`）；
- 同桶后续插入只追加到连续 `std::vector<StoredPoint>`，不再触发树插入；重复/负 id、空索引、`clear` 与闭区间契约与 `Flat` 一致；
- 半径/bbox 查询：将查询范围按 1 ULP 扩张后查询 R*-tree 取桶下标，再在桶内做精确闭区间过滤（圆用 `dx²+dy²<=r²`，盒用四边界闭区间）；
- 最近邻查询：先用 `nearestNeighborQuery(1)` 取最近单元并扫描桶内点得到上界 D；若 D>0，再以查询点为中心 ±D 查询 R*-tree 取出所有可能与半径 D 相交的桶并精确比较，得到全局最近点（距离相同允许任意并列）；
- 非有限坐标插入忽略、异常保持 `noexcept` 语义；`Flat` / 旧 `RTree` 路径不回退。
- 设计取舍：1 坐标单位分桶适配平面经纬度（度制）等大跨度坐标；对于米制坐标（如 S3 合成 1 km×1 km 点集）会退化到接近点级目录，构建与查询收益有限——该限制如实写入台账 gap 与 D17。

### 3.3 公开平面基准

`benchmarks/bench_spatial_index_dataset.cpp`：

- 读取固定 SHA-256 的 `benchmarks/data/cities1000.txt`（135,233 城市，GeoNames commit `f116e72`）；
- 以 `(lon, lat)` 为平面 `Vec2`，固定种子 `20261225` 生成 100 查询（80 个真实城市采样 + 20 个全球均匀点）；
- 每个查询执行：1° 平面欧氏半径、2°×2° 经纬度闭区间包围盒、最近邻；输出命中均值、P50/P85/P95、构建耗时；
- 逐项 parity：半径/bbox 聚合排序 ID 校验和一致，nearest 比较最小距离（容差 1e-9，允许并列 id 不同）；
- 预登记 criterion：`parity=ok && radius P50 加速>=2x && bbox P50 加速>=5x`；未编译 libspatialindex 时输出 `rstar_available=0 parity=ok` 并退出 0；不满足 criterion 非零退出。

### 3.4 CI

`.github/workflows/ci.yml` 的 `spatialindex-backend` 作业保持可选 warn 模式，新增 GeoNames 取数步骤并同时运行 `bench_spatial_index` 与 `bench_spatial_index_dataset`，产物体增加 `spatial-index-dataset-benchmark.txt`；配置显式关闭 H3/OpenCV/Open3D 以固定依赖面。

## 4. 验证结果（最终证据）

### 4.1 构建与测试

| 构建 | 配置 | 结果 |
|---|---|---|
| `build/s15-rstar` | Ceres+GTSAM+libspatialindex，`/WX`，bench | 136/136 通过；`SpatialIndex=ON` |
| `build/s15-gtsam` | GTSAM-only，`/WX`，bench | 136/136 通过 |
| `build/s15-zero-bench` | 零依赖 + bench | 125/125 通过 |
| `build/s15-clang` | Clang 18 零依赖 + bench | 125/125 通过 |
| `build/asan` | Debug ASan/UBSan（零依赖） | 125/125 通过，无 ASan/UBSan 报错 |

新增 2 项测试：`spatial_index_rstar_backend_selection`（显式 `rstar` 名称/缺少 libspatialindex 时 nullptr 与 Auto 回退）、`rstar_tree_matches_reference`（与 `Flat` 的半径/bbox/nearest/clear/空索引 parity）；`spatial_index_contract_all_backends` 循环加入 `RStarTree`。证据：`.csiv/s15/evidence/s15-*-tests.log`、`s15-*-build.log`、`s15-*-configure.log`。

### 4.2 公开平面基准（`build/s15-rstar`，权威日志 `.csiv/s15/evidence/rstar-public.log`）

`dataset=benchmarks/data/cities1000.txt cities=135233 accepted=135233 skipped=0 queries=100 city_queries=80 uniform_queries=20`，`rstar_available=1 parity=ok criterion=ok`，rc=0。

| 指标 | Flat P50 / P85 / P95 (ms) | RStarTree P50 / P85 / P95 (ms) | P50 加速 | 命中均值 |
|---|---|---|---|---|
| 基准构建 | 1.580137 | 70.988445 | 0.0223×（44.93× 慢） | — |
| 1° 平面半径 | 0.1038695 / 0.12239375 / 0.1789229 | 0.0077935 / 0.0115389 / 0.0157692 | **13.32770899×** | 252.56 |
| 2°×2° bbox | 0.118874 / 0.15186035 / 0.16633735 | 0.006923 / 0.0111137 / 0.01316925 | **17.17087968×** | 310.72 |
| nearest | 0.098233 / 0.1106495 / 0.12745615 | 0.0090405 / 0.0133952 / 0.02121155 | **10.86588131×** | — |

零依赖构建（`.csiv/s15/evidence/zero-rstar-public.log`）：`cities=135233 accepted=135233 skipped=0 queries=100`，`rstar_available=0 parity=ok criterion=ok`，rc=0；flat build 1.817301 ms。

独立 `verify.sh` 复跑（`.csiv/s15/evidence/verify-rstar-public.log`）在同一数据集上仍 `parity=ok criterion=ok`，但宿主机负载下绝对耗时更高：Flat 构建 1.893 ms / RStarTree 154.464 ms（81.59×），1° 半径 0.104121→0.0164035 ms（**6.35×**），2° bbox 0.1197265→0.0161705 ms（**7.40×**），nearest 0.097633→0.0148195 ms（**6.59×**）；预登记判据（半径 ≥2×、bbox ≥5×）仍满足，阈值未下调。性能数值存在运行间波动，权威静默轮为 `.csiv/s15/evidence/rstar-public.log`。

兼容合成基准（`.csiv/s15/evidence/legacy-bench.log`）：`points=100000 queries=200`，`parity=ok`，rc=0；点级 RTree/Auto 路径语义不回退。

### 4.3 价值看板与文档

- `ISpatialIndex`：**L1 → L2**（R*-tree 生产后端）；
- 看板：`l1_plus=3`、`l2_plus=2`、`seam_coverage=0.60`、`value_realization_rate=0.60`、`criterion_registration_rate=1.00`；
- 新报告、D17、roadmap/sprints/testing-system/environment-matrix/README/CHANGELOG 同步；旧测试计数 123/134 残留 0；
- 独立核验：`docs/audit` 类脚本与 `verify.sh` 全链 rc 见 `.csiv/s15/evidence/verify-summary.txt`。

## 5. 等级结论与限制

按 roadmap §3 的 L2「生产后端：面向生产形态的真实后端」定义：`RStarTree` 是显式可选的 libspatialindex `RV_RSTAR` 后端，`/WX` 全绿、公开真实数据集上预登记判据通过、零依赖构建不受影响、三级中英注释齐备；故 `ISpatialIndex` 升 **L2**。

如实保留的 gap：

1. **PostGIS 客户端未接**（L2 目标中的「R*-tree / PostGIS」仅完成 R*-tree 分支）；
2. **分桶粒度固定 1 坐标单位**：适配经纬度度制；米制坐标下收益有限；
3. **构建耗时 70.99 ms**，高于 Flat 1.58 ms（约 44.9×），未做 bulk-load；
4. **公开平面基准仅 GeoNames cities1000 一个数据集**，OSM POI 等第二数据集留待后续；
5. `Auto` 不自动切换到 `RStarTree`，旧 `RTree` 仍为点级实现（保持 D5 兼容性）；
6. 最近邻并列时允许返回任意等距条目（与 `ISpatialIndex` 契约一致），基准按最小距离做 parity。

## 6. 复现命令

```bash
# 构建（Ceres+GTSAM+libspatialindex，/WX，bench）
cmake -S . -B build/s15-rstar -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON -DSPATIALAI_BUILD_BENCHMARKS=ON \
  -DSPATIALAI_BUILD_APPS=OFF -DSPATIALAI_BUILD_EXAMPLES=OFF \
  -DSPATIALAI_WITH_SPATIALINDEX=ON -DSPATIALAI_WITH_CERES=ON -DSPATIALAI_WITH_GTSAM=ON \
  -DSPATIALAI_WITH_H3=OFF -DSPATIALAI_WITH_OPENCV=OFF -DSPATIALAI_WITH_OPEN3D=OFF
cmake --build build/s15-rstar -j
./build/s15-rstar/tests/spatialai_tests

# 公开数据校验与基准
bash scripts/fetch_geonames_global.sh --verify-only
./build/s15-rstar/benchmarks/bench_spatial_index_dataset benchmarks/data/cities1000.txt 100

# 零依赖回退
./build/s15-zero-bench/benchmarks/bench_spatial_index_dataset benchmarks/data/cities1000.txt 100
```

## 7. CI 与收口证据

- 本地证据目录：`.csiv/s15/evidence/`（red-build、五套构建/测试、公开基准、零依赖基准、legacy 基准、verify-summary、doc-audit、value-dashboard、format-check、ci-run 日志）；
- CI 推送后运行：run `51796889332`（`7cf65ba`）与 run `51797347190`（`089e7b1`）连续两次 11/11 jobs success；两次 `R*-tree spatial index` 作业均 `100% tests passed out of 1`，公开基准 `rstar_available=1 parity=ok criterion=ok`，半径/bbox/nearest P50 加速分别 `18.07×/17.90×/18.97×` 与 `22.46×/26.86×/20.66×`，构建分别 45.00× 与 35.20× 慢；
- 关键日志见 `.csiv/s15/evidence/ci-run-51796889332.log`、`ci-run-51797347190.log` 及对应 `ci-jobs-*.json`；
- 复盘/度量/问题关闭记录：`.csiv/issues.json`、`.csiv/复盘报告.md`、`.csiv/s15/执行报告.md`。