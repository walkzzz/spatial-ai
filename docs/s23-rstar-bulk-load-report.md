# S23 执行报告 — RStarTree 外部 STR 批量装载后端

- 日期：2026-12-27；任务号：`S23-RSTAR-BULK-LOAD`；tier：M；基线：`a23a212`（S22 收口）；`ISpatialIndex` 维持 **L2**；不做版本 bump。
- 上游信号：`docs/value-ledger.json` 中 `ISpatialIndex.next_action` 的「评估 libspatialindex 外部 bulk-load 接口」；S16 起 `RStarTree` 的自适应点桶仍逐桶 `insertData`，尚未使用 libspatialindex `RTree::createAndBulkLoadNewRTree(..., BLM_STR, ...)`。
- 交付：新增显式后端 `SpatialIndexBackend::RStarTreeBulkLoad`（`name()` 为 `rstar_bulk`，工厂 `make_spatial_index` 对应分支；libspatialindex 可用时返回复用 S16 自适应分桶的 `RStarTreeSpatialIndex(true)`，未编译/零依赖返回 `nullptr`）；`build()` 通过 `sidx::IDataStream` 桶流调用 `RTree::createAndBulkLoadNewRTree(BLM_STR, ..., fillFactor=0.7, indexCapacity=16, leafCapacity=16, dimension=2, RV_RSTAR, root_id)` 批量装载桶目录；既有 `RStarTree` 逐桶插入路径、`Auto`（`rtree`/`flat`）与所有查询/生命周期语义不变。新增 2 项测试（零依赖/Clang/ASan 154→**156**，全后端 165→**167**）；新增公开 GeoNames 基准 `bench_spatial_index_rstar_bulk` 与 CI 步骤/artifact；ASan/UBSan 发现并修复 S15 起 `libspatialindex getData` 载荷未释放及 bulk 流载荷所有权问题；同步报告/ADR D25/环境矩阵/路线图/README/CHANGELOG/价值台账/设计过程概要。
- 不变式：`Auto` 行为不变且不选新后端；`RStarTree`/`RTree`/`Flat`/PostGIS 各后端语义不变；闭区间半径/包围盒、重复/负 id、空/单点/退化、build 幂等、build 后插入、clear 重插、nearest 空索引 `-1` 且不改 distance 与 `Flat`/`RStarTree` 一致；不替换 `RStarTree`、不接入外部文件流式索引或磁盘存储管理器；不做版本 bump；`ISpatialIndex` 维持 L2。

## 1. 规格与预登记判据

- 规格卡：`.csiv/s23/规格卡.md`（S23-R1..R5）；任务卡 `.csiv/s23/任务卡.md`（T1–T2）；验证矩阵 `.csiv/s23/验证矩阵.md`（VM-2301..2309）。
- 预登记测试计数：零依赖/Clang/ASan **156/156**；PostGIS+Ceres+GTSAM+libspatialindex `/WX` **167/167**。
- 预登记 API 行为：新枚举 `SpatialIndexBackend::RStarTreeBulkLoad` 插在 `RStarTree` 之后；`name()=="rstar_bulk"`；有 libspatialindex 时非空，零依赖返回 `nullptr`；`Auto` 仍选 `rtree`（全后端）或 `flat`（零依赖），不选新后端。
- 预登记构建行为：复用 S16 自适应分桶（目标每桶 32 点，`choose_cell_size`，包围盒原点归一，退化 range 用 `expanded_high`），`build()` 惰性/显式/幂等，未调用时查询自动触发；bulk 模式和普通模式共享同一桶/过滤实现，仅目录装载路径不同；`createAndBulkLoadNewRTree` 返回 `nullptr` 时释放并保持 dirty。
- 预登记公开基准判据（事后未下调）：配置 libspatialindex 时两套坐标（degree 与 ×10,000 metric）均 `rstar_available=1`、`rstar_bulk_available=1`、`rstar_bulk_expected=1`、`parity=ok`、`availability_criterion=ok`、`metric_parity=ok`、`metric_availability_criterion=ok`，且两套均 `rstar_bulk_build_ms <= rstar_build_ms`（`build_speedup >= 1.00`，`build_criterion=ok`/`metric_build_criterion=ok`/`criterion=ok`）；零依赖/无 libspatialindex 允许两套 `rstar_available=0`、`rstar_bulk_available=0`、`rstar_bulk_expected=0` 且 `parity=ok`、`availability_criterion=ok`、`criterion=ok`；不设过紧速度阈值，报告 P50/P85/P95 与构建耗时。

## 2. 环境与能力探测

- 环境沿用 S22 实测（`.csiv/s22/evidence/env-versions.log` 与 `docs/environment-matrix.md` §26）：WSL2 Ubuntu 24.04.1 LTS；libspatialindex-dev `1.9.3-3build1`（`libspatialindex6` 同版本）；PostgreSQL 16.16 + PostGIS 3.4.2 + libpq-dev 16.16 在线（S17–S22 回归用）；固定公开数据 `benchmarks/data/cities1000.txt`（GeoNames cities1000，135,233 城市，SHA-256 `2da58594ccb70088a3ecefa18acf50ee129b5e05c3db207e668bfffb27bdf6ae`）。
- 能力确认：`RTree::createAndBulkLoadNewRTree` 的 `BLM_STR` 外部流式装载路径在 ASan/UBSan + libspatialindex（`SPATIALAI_WITH_POSTGIS=OFF`、`SPATIALAI_WITH_SPATIALINDEX=ON`）构建下真实执行；`BulkLoader` 不接管 `IData` 载荷内存，故流内 `BucketBulkStream` 持有 `unique_ptr<uint8_t[]>` 载荷生命周期，读取端对 `getData` 的调用方拥有拷贝执行 `delete[]`。

## 3. TDD RED → GREEN

- **RED**：先在 `tests/test_gis.cpp` 追加 `rstar_bulk_load_backend_selection` 与 `rstar_bulk_load_parity_and_lifecycle` 两个用例；未改生产代码时用旧 `build/s22-postgis` 编译失败，`.csiv/s23/evidence/red-build.log` 显示 `RStarTreeBulkLoad is not a member of spatialai::SpatialIndexBackend`（`test_gis.cpp:445/463`）；红灯期间未改生产代码。
- **公开 API**（`modules/gis/include/spatialai/gis/index.hpp`）：`SpatialIndexBackend` 在 `RStarTree` 后新增 `RStarTreeBulkLoad` 及三级中英注释；更新 `make_spatial_index` 注释说明新后端、有/无 libspatialindex 行为与 `Auto` 不变。
- **实现**（`modules/gis/src/spatial_index_backends.cpp`）：
  - `RStarTreeSpatialIndex` 构造改为 `explicit RStarTreeSpatialIndex(bool bulk_load = false)`；`name()` 返回 `bulk_load_ ? "rstar_bulk" : "rstar"`；成员 `bulk_load_` 与既有自适应分桶共享。
  - `BulkBucket` 记录桶包围盒和 `uint32_t` 桶下标；`BucketBulkStream : public sidx::IDataStream` 实现 `getNext/hasNext/size/rewind`，`getNext()` 返回新建 `sidx::RTree::Data`（载荷所有权由流内 `payloads_` 保存至同步 bulk load 完成）。
  - `build()` 在 bulk 模式不预先 `createNewRTree`，非空桶收集为 `BulkBucket` 列表后调用 `sidx::RTree::createAndBulkLoadNewRTree(sidx::RTree::BLM_STR, stream, *storage_, 0.7, 16, 16, 2, sidx::RTree::RV_RSTAR, root_id_)`；若返回空则 `release_index()` 并保持 `dirty_=true`；非 bulk 路径逐桶 `insertData` 不变。
  - `make_spatial_index(RStarTreeBulkLoad)`：`SPATIALAI_USE_SPATIALINDEX` 时返回 `new RStarTreeSpatialIndex(true)`，否则 `nullptr`；`Auto` 保持 `rtree`/`flat`。
  - **内存安全修复**：`read_payload` 与 `read_cell_payload` 对 `data.getData(len, &bytes)` 返回的调用方拥有拷贝在复制后无条件 `delete[] bytes`（修复 S15 起既有 `RTree`/`RStarTree` 泄漏）；`BucketBulkStream` 以 `std::vector<std::unique_ptr<uint8_t[]>> payloads_` 持有 bulk 载荷，避免 `BulkLoader` 不释放载荷导致泄漏。ASan/UBSan 全量 156/156 无泄漏/内存错误。
- **新增测试**：2 项全 `[PASS]`；`rstar_bulk_load_backend_selection` 覆盖名称/工厂/零依赖/Auto；`rstar_bulk_load_parity_and_lifecycle` 覆盖度制与米制夹具与 `Flat`/`RStarTree` 半径/bbox/nearest parity（距离 ≤1e-9）、闭区间、重复/负 id、空/单点/全同坐标、重复 build 幂等、build 后插入、clear 重插。
- **基准与 CI**：新增 `benchmarks/bench_spatial_index_rstar_bulk.cpp` 与 `benchmarks/CMakeLists.txt` 目标（`SPATIALAI_HAS_SPATIALINDEX` 时定义 `SPATIALAI_BENCH_HAS_SPATIALINDEX=1`）；degree 与 metric 两套坐标、Flat/RStarTree/RStarTreeBulkLoad 三后端，校验 checksum 与最近邻最小距离 parity，输出 `rstar_available/rstar_bulk_available/rstar_bulk_expected/parity/availability_criterion/rstar_build_ms/rstar_bulk_build_ms/build_speedup/build_criterion/criterion` 及 `metric_*` token。`.github/workflows/ci.yml` `spatialindex-backend` 作业新增 S23 benchmark 步骤（`grep -qx` 校验 `rstar_bulk_available=1`、`rstar_bulk_expected=1`、`parity=ok`、`availability_criterion=ok`、`criterion=ok`）与 `rstar-bulk-benchmark.txt` artifact（作业总数维持 12）。

## 4. 验证证据（`.csiv/s23/evidence/`）

| 项 | 结果 | 日志 |
|---|---|---|
| 构建矩阵 | 零依赖+bench（PostGIS=OFF、SpatialIndex=OFF、`/WX`）**156/156**；PostGIS+Ceres+GTSAM+libspatialindex `/WX`+bench（DSN 已设）**167/167**；Clang 18+PostGIS `/WX`（SpatialIndex=OFF）**156/156**；Debug ASan/UBSan + libspatialindex（PostGIS=OFF，覆盖 bulk 路径）**156/156** 无泄漏/内存错误；2 项 `rstar_bulk_load_*` 用例全 `[PASS]`；`matrix_overall=0` | `matrix-summary.txt`、`s23-{zero-bench,postgis,clang,asan}-{configure,build,tests}.log`、`s23-asan-tests-after-leakfix.log` |
| 公开基准（DSN/库可用，权威矩阵日志） | degree：`cities=135233 accepted=135233 skipped=0 queries=100 city_queries=80 uniform_queries=20`；`backend=flat build_ms=1.945446`，`backend=rstar insert_ms=1.337263 finalize_ms=11.541619 build_ms=12.878882`，`backend=rstar_bulk insert_ms=1.229866 finalize_ms=3.090558 build_ms=4.320424`，`build_speedup=2.980930112`；P50（radius1deg/bbox2deg/nearest）：Flat 0.106162/0.1268085/0.112731 ms，RStarTree 0.0069405/0.007085/0.0078555 ms，RStarTreeBulkLoad 0.0097375/0.012367/0.018577 ms（hits 308.87/378.85 三后端一致）；metric：RStarTree build 12.599262 ms、Bulk build 4.490270 ms、`metric_build_speedup=2.805902986`，P50 Flat 0.105947/0.1217025/0.1003915 ms、RStarTree 0.007138/0.007615/0.0080645 ms、Bulk 0.0136405/0.012438/0.011361 ms；两套 `parity=ok`、`metric_parity=ok`、`availability_criterion=ok`、`metric_availability_criterion=ok`、`criterion=ok`、`overall_criterion=ok`，rc=0；**如实披露**：bulk 构建比逐桶 RStarTree 快约 2.8–3.0×，但本次运行查询 P50 慢于 RStarTree（半径约 1.4–1.9×、bbox 约 1.6–1.8×、nearest 约 1.4–2.4×），不宣称查询加速，不设过紧速度阈值 | `rstar-bulk-public.log` |
| 零依赖/无 libspatialindex 基准 | `backend=flat available=1`，`backend=rstar available=0`、`backend=rstar_bulk available=0`；`rstar_available=0 rstar_bulk_available=0 rstar_bulk_expected=0 parity=ok availability_criterion=ok criterion=ok`；metric 同口径 `metric_parity=ok metric_criterion=ok overall_criterion=ok`，rc=0 | `zero-rstar-bulk-public.log` |
| S16 RStarTree 回归 | `build/s23-zero-bench` 与 `build/s23-postgis` 的 `bench_spatial_index_dataset` 均 rc=0（degree/metric `criterion=ok`），`rstar-regression-zero.log`、`rstar-regression-postgis.log`；S16 自身 `build_criterion=ok` 不回退 | `rstar-regression-zero.log`、`rstar-regression-postgis.log` |
| S22 geography 持久化回归 | `bench_spatial_index_postgis_geography_persistent` rc=0，`sphere_parity=ok spheroid_parity=ok reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok` | `s22-geo-persist-regression.log` |
| ASan/UBSan 泄漏修复 | 修复前实测输出 40,412 bytes/1973 allocations（`getData` 未释放）与随后 24 bytes/6 allocations（流载荷所有权）；修复后 `ASAN_OPTIONS=detect_leaks=1` **156/156**、0 leak；原始失败 stdout 已被后续矩阵复跑覆盖，摘要见 `asan-before-summary.txt`，现存 `s23-asan-tests.log`/`s23-asan-tests-after-leakfix.log` 均为修复后 clean | `asan-before-summary.txt`、`s23-asan-tests.log`、`s23-asan-tests-after-leakfix.log` |
| 环境与数据 | 见 §2；`cities1000.txt` 固定 SHA-256；`fetch_geonames_global.sh --verify-only` 通过 | `fetch-geonames-verify.log` |
| 质量门禁与看板 | `verify.sh` 全链见 `.csiv/s23/evidence/verify-summary.txt` 与 `quality-report.json`；`VERIFY_OVERALL=0`（19 项全 0，含 self_test/postgres/configure/build/ctest/tests/postgis_tests/quality_report/gate_summary/value_dashboard/doc_audit/format/fetch/rstar_bulk_bench/zero_rstar_bulk_bench/三项回归）；价值看板 `ISpatialIndex=L2`、`--check` rc=0；`DOC AUDIT OK`；全仓 `clang-format --dry-run --Werror` 0；verify 复跑基准 `build_speedup=2.937652707`（15.502763→5.277262 ms）/`metric_build_speedup=2.615403560`（14.431857→5.518023 ms），两套 `overall_criterion=ok`，复跑 P50 亦略慢于 RStarTree（degree 0.0103975/0.0136615/0.0136335 vs 0.0085045/0.0100575/0.009128 ms；metric 0.009558/0.0109695/0.011819 vs 0.009237/0.0088035/0.0103035 ms） | `verify-summary.txt`、`verify-rstar-bulk-public.log`、`quality-report.json`、`gate-report-summary.txt`、`doc-audit.log`、`value-dashboard-verify.log`、`format-check.log` |

## 5. 问题、复盘与度量

- 问题台账 `.csiv/issues.jsonl`/`.csiv/issues.json` 与 `--strict` 关闭见 `.csiv/s23/执行报告.md`；本轮真实问题 3 项（均关闭）：ASan 暴露 S15 `getData` 载荷泄漏与 bulk 流载荷所有权（major/VERIFY，ISS-issuesjsonl-745dd8ed，已修并由 ASan/UBSan+libspatialindex 156/156 与新增 bulk 用例钉住）；设计过程 SPECIFY 条目首次因 PowerShell 转义漏记（minor/SPECIFY，ISS-issuesjsonl-e6191c21，已补记 SPECIFY 并脚本化）；verify 首跑 `doc_audit` 因 environment-matrix 缺 `createAndBulkLoadNewRTree` 精确 token 失败（nit/VERIFY，ISS-issuesjsonl-91bfb772，已补 token 并复跑 `DOC AUDIT OK` 与全链 `VERIFY_OVERALL=0`）。
- 复盘报告 `.csiv/复盘报告.md` 与指纹存档 `.csiv/复盘报告-S23-RSTAR-BULK-LOAD-a7fe3185.md`（旧存档 `8717ad37` 保留不覆盖）见执行报告；`事后复盘.py` 输出 `closed=105/105 blocking=false`；度量为 `insufficient-data`（`H=null`，仅通过率可采集，不填 0，`loopValue.rate=0.4667`）；自我迭代仅生成提案不 `--apply`。

## 6. 限制与边界

- 不替换现有 `RStarTree`（S16 逐桶 `insertData`）；`Auto` 仍为 `rtree`/`flat`，不自动切换新后端；新后端必须显式请求。
- 未接入外部文件流式索引/磁盘存储管理器；仅内存存储管理器上的 `BLM_STR` 一次性批量装载；`build()` 后插入会把 `dirty_` 置真，下次显式 `build()`/查询按全部点重建桶目录（与既有 `RStarTree` 行为一致，不是增量 bulk 装载）。
- 查询 P50 在本次公开基准中慢于既有 `RStarTree`，如实披露；本轮价值判据为外部 bulk-load 可用性与构建不劣化，不宣称查询加速；不设过紧速度阈值。
- 公开真实数据集仍仅 GeoNames cities1000；未实现第二公开数据集、完整 geography 函数面或外部/跨进程连接池；不做版本 bump；`ISpatialIndex` 维持 **L2**。
- CI：收口后连续两绿证据由 `.csiv/s23/evidence/ci-*` 与 `.csiv/state.json` 记录。