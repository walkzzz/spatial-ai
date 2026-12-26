# S19 执行报告：PostGIS SRID 4326 geography WGS84 椭球 `use_spheroid=true` 后端

- 日期：2026-12-26；Sprint：`S19-POSTGIS-GEOGRAPHY-SPHEROID`；基线：`aec665f`（S18 收口）；CSIV 1.36.0（`sync_publish --mode auto` 实测 `up-to-date-unverified`，doctor PASS，成熟度 M1 / gate_fit 有效）。

## 1. 上游信号与目标

`docs/value-ledger.json` 中 `ISpatialIndex` L2 的首项 `next_action` 为「在 PostGIS/PostGISGeography 后端评估 SRID 4326 WGS84 椭球（`use_spheroid=true`）距离口径」；S18 报告把「椭球距离口径评估」列为下一步候选，且 `PostGISGeography` 固定球面 `R=6371008.8 m`（PostGIS `use_spheroid=false`）。

本 Sprint 在 S18 球面 geography 后端之上新增**显式 WGS84 椭球语义**的 `SpatialIndexBackend::PostGISGeographySpheroid` 与 `make_postgis_geography_spheroid_spatial_index(const char* dsn = nullptr)`：坐标约定与 S18 相同（`Vec2{x=经度(度), y=纬度(度)}`，合法域 `lon∈[-180,180]`、`lat∈[-90,90]`）；`within_radius` 半径单位为**米**（WGS84 椭球，PostGIS `use_spheroid=true`，闭区间；C++ Vincenty 反解精过滤）；`within_bbox` 仍为经纬度闭区间（度）；`nearest` 回写米制 WGS84 椭球距离。`Auto` 行为不变（仍 `rtree`/`flat`），S17 平面 `PostGIS` 与 S18 球面 `PostGISGeography` 语义不变。

## 2. 规格卡与预登记判据

规格卡 `.csiv/s19/规格卡.md`、任务卡 `.csiv/s19/任务卡.md`、验证矩阵 `.csiv/s19/验证矩阵.md` 于实现前落盘，预登记判据（不可事后下调）：

- **C1 测试与构建**：零依赖（`SPATIALAI_WITH_POSTGIS=OFF`）**138/138**；PostGIS+Ceres+GTSAM+libspatialindex `/WX` **149/149**（DSN 已设，真实连接）；零依赖基准构建 **138/138**；Clang 18+PostGIS **138/138**；ASan/UBSan+PostGIS **138/138**；全仓 `clang-format --dry-run --Werror` 0 违规。
- **C2 语义与契约**：有效 DSN 时 `make_spatial_index(PostGISGeographySpheroid)` 非空且 `name()=="postgis_geography_spheroid"`；半径（米，WGS84 椭球 `use_spheroid=true` 闭区间）与独立 Vincenty 参考 ID 集合完全一致；bbox（度，闭区间）ID 集合完全一致；nearest 距离容差 `1e-6` m（允许并列）；覆盖赤道经纬各向异性、60°N 经度收敛、精确闭边界、日界线、高纬、重复/负 id、空索引、`build()` 幂等、build 后插入、`clear()`、越界/非有限输入；缺/非法 DSN 返回 `nullptr`；`Auto` 与 S17/S18 行为不变。
- **C3 公开椭球基准**：GeoNames cities1000（135,233 城市、100 查询）上 `postgis_geography_spheroid_available=1 postgis_geography_spheroid_expected=1 availability_criterion=ok parity=ok criterion=ok` 且退出 0，对照独立暴力 WGS84 Vincenty 参考；如实报告构建耗时与 100 km/500 km 半径、2° bbox、nearest 的命中均值与 P50/P85/P95，不设速度阈值、禁止虚报；零依赖/无 DSN `postgis_geography_spheroid_available=0 postgis_geography_spheroid_expected=0 parity=ok criterion=ok` 退出 0。
- **C4 回归**：S18 球面 geography 基准仍 `postgis_geography_available=1 parity=ok criterion=ok`；S17 平面 PostGIS 基准仍 `postgis_available=1 parity=ok criterion=ok`；S16 RStarTree 公开基准 `criterion=ok`/`metric_criterion=ok`；旧合成 `bench_spatial_index` `parity=ok` 且 Auto/RTree 仍 `rtree`。
- **C5 CI**：推送后 `postgis-backend` 作业真实运行椭球基准并通过，全套作业连续两次全绿（12/12 jobs success），日志含 `postgis_geography_spheroid_available=1`、`parity=ok`、`criterion=ok`。
- **C6 文档与流程**：S19 报告、D21、environment-matrix §23、roadmap/sprints/testing-system/README/README.zh/CHANGELOG/value-ledger/value-dashboard/design-development-process-overview 更新；`value_dashboard.py --check` 通过；`.csiv/s19/verify.sh` 全链 rc=0；问题关闭、复盘与度量如实记录。

## 3. 实现摘要

### 3.1 公开 API

- `modules/gis/include/spatialai/gis/index.hpp`：`enum class SpatialIndexBackend` 增加 `PostGISGeographySpheroid`（名称 `"postgis_geography_spheroid"`，排在 `PostGISGeography` 后）；声明 `std::unique_ptr<ISpatialIndex> make_postgis_geography_spheroid_spatial_index(const char* dsn = nullptr);`；三级中英注释同步。
- `modules/gis/src/spatial_index_backends.cpp`：`make_spatial_index(PostGISGeographySpheroid)` 调用新工厂；空/`nullptr` DSN 读 `SPATIALAI_POSTGIS_DSN`；未编译（零依赖构建）、缺 DSN、连接失败、缺 PostGIS 扩展均返回 `nullptr`；`Auto` 保持 `rtree`/`flat`。

### 3.2 真实 WGS84 椭球 geography 后端

复用 `PostGISGeographySpatialIndex`（增加 `bool spheroid_` 构造参数；`name()` 在 spheroid 模式返回 `"postgis_geography_spheroid"`），每个实例独立 libpq 连接与会话临时表：

```sql
CREATE TEMP TABLE IF NOT EXISTS spatialai_geo_points (
  entry_id integer NOT NULL,
  lon double precision NOT NULL,
  lat double precision NOT NULL,
  geom geometry(Point,4326) NOT NULL,
  geog geography(Point,4326) NOT NULL
);
```

- `insert`：校验 `lon∈[-180,180]`、`lat∈[-90,90]` 且有限，越界/非有限忽略；缓冲。
- `build()`：单事务 `COPY FROM STDIN` 批量导入（`SRID=4326;POINT(lon lat)` 同时写入 geom 与 geog）并建两把 GiST 索引；幂等、查询前惰性触发、build 后插入继续 COPY 追加；`clear()` 执行 `TRUNCATE TABLE spatialai_geo_points`。
- `within_radius(query, radius)`（spheroid 模式）：radius 为米（WGS84 椭球，PostGIS `use_spheroid=true`，闭区间）；先用 `ST_DWithin(geog, ST_SetSRID(ST_MakePoint($1,$2),4326)::geography, expanded, true)`（`expanded = r + max(1e-3, r*1e-9)`）取 GiST 候选并同时取 `ST_Distance(geog, query, true)`；再用 C++ Vincenty 反解（WGS84 半长轴 `a=6378137.0 m`、扁率 `f=1/298.257223563`，迭代容差 `1e-12`、上限 100）做闭区间精确过滤；Vincenty 非收敛处回退 SQL `ST_Distance(..., true)` 距离列；负半径/非有限/越界查询返回空。
- `within_bbox(min, max)`：与 S18 共享度制路径——`geom && ST_MakeEnvelope($1,$2,$3,$4,4326)`（envelope 夹到合法域并扩 eps）取 geom GiST 候选，再用 C++ 经纬度闭区间精过滤；非有限/反向/越界查询返回空。
- `nearest(query, distance)`（spheroid 模式）：先把 geography `<->` 仅当作球面距离上界，`ORDER BY geog <-> ST_SetSRID(ST_MakePoint($1,$2),4326)::geography LIMIT 1` 取球面最近点并取其 `ST_Distance(..., true)` 作为 seed 距离；再用 `ST_DWithin(..., true)` 收集 `seed_distance + max(1e-3, seed_distance*1e-9)` 内全部候选（`ORDER BY entry_id`），以 C++ Vincenty 取最小（非收敛处回退 SQL 距离列）；空索引/非法查询返回 `-1` 且不改写 `distance`。
- 连接/查询错误返回空结果/`-1`，不抛异常；球面 `PostGISGeography` 路径保持 S18 原逻辑（Haversine + 球面 `ST_DWithin(..., false)` + `<->` KNN）。

### 3.3 过程中发现并处理的问题

1. `EXPLAIN (ANALYZE BUFFERS)` 探测脚本初版缺少逗号导致报错，改用 `EXPLAIN (ANALYZE, BUFFERS)` 后 `env-explain.log` 证明 `ST_DWithin(..., true)` 仍走 `geog && _st_expand(...)` GiST 索引条件。
2. PowerShell `Set-Content -Encoding UTF8` 给 `.sh` 加 BOM 导致 WSL shebang 报错，改为 Write 写入无 BOM 文件。
3. WSL 长命令自动转后台后若未停止已完成 task，后续会报 `Native execution failed`，需显式 `TaskStop`。

上述过程问题已登记到 `.csiv/issues.jsonl` 并关闭（证据见 `.csiv/s19/evidence/`）。

## 4. 测试与构建矩阵（C1 / C2）

新增 4 项非条件测试：`postgis_geography_spheroid_backend_selection`、`postgis_geography_spheroid_matches_reference`、`postgis_geography_spheroid_metric_semantics`、`postgis_geography_spheroid_invalid_inputs`，测试内新增独立 WGS84 Vincenty 参考 helper（`geo_test_spheroid_distance_m`、`geo_ref_spheroid_radius`、`geo_ref_spheroid_nearest`）；零依赖构建中真实连接断言跳过、显式后端返回 `nullptr`。测试计数：零依赖/Clang/ASan 134→**138**，全后端 145→**149**。

| 构建 | 配置摘要 | 结果 |
|---|---|---|
| `build/s19-zero-bench`（零依赖 + bench） | `Ceres=OFF GTSAM=OFF SpatialIndex=OFF PostGIS=OFF H3=OFF` | `/WX` 通过；**138/138**；4 项 spheroid 用例 `[PASS]` |
| `build/s19-postgis`（全后端 + bench，DSN 已设） | `Ceres=ON GTSAM=ON SpatialIndex=ON PostGIS=ON H3=OFF` | `/WX` 通过；**149/149**（138 + 5 IMU + 6 ISAM2）；4 项 spheroid 用例 `[PASS]` |
| `build/s19-clang`（Clang 18 + PostGIS） | `PostGIS=ON`，其余可选 OFF | `/WX` 通过；**138/138** |
| `build/s19-asan`（Debug ASan/UBSan + PostGIS） | `PostGIS=ON`，`SPATIALAI_ENABLE_SANITIZERS=ON` | **138/138**，无 ASan/泄漏报错 |

证据：`.csiv/s19/evidence/s19-zero-bench-tests.log`、`s19-postgis-tests.log`、`s19-clang-tests.log`、`s19-asan-tests.log` 末尾均为 `138/138` 或 `149/149` 且 `0 failure(s)`；`red-build.log` 记录实现前 RED（`PostGISGeographySpheroid` 与 `make_postgis_geography_spheroid_spatial_index` 未声明）编译失败；`format-check.log` 0 行（全仓 clang-format 0 违规）。

`postgis_geography_spheroid_matches_reference` 覆盖：日界线 `179.9/-179.9`、高纬、重复 id/坐标、负 id、精确闭边界（含 `geo_test_spheroid_distance_m({0,0},{0,1})`）、空索引、`build()` 幂等、build 后插入、`clear()` 后重插；半径/bbox 排序 ID 集合与独立 Vincenty 参考完全一致，nearest 距离容差 `1e-6 m`。`postgis_geography_spheroid_metric_semantics` 验证赤道 1° 纬度/经度各向异性（110000 m 仅 id1；110600/111000 m 含 id1,id3；111320 m 含 1,2,3）与 60°N 经度 1° 收敛（55700 m 仅 id4；55800 m 含 4,5），并验证 nearest `{0.2,0}`→`{0,0}` 为 ~22263.90 m 且显著不同于球面 22239.0159 m。`postgis_geography_spheroid_invalid_inputs` 验证 NaN/Inf/越界插入忽略与查询安全。

## 5. 公开 GeoNames 椭球基准（C3）

`bench_spatial_index_postgis_spheroid benchmarks/data/cities1000.txt 100`（GeoNames cities1000，135,233 城市，固定 SHA-256，100 查询 = 80 城市 + 20 全球均匀；DSN 已设）；参考后端为独立 WGS84 Vincenty 反解的单次扫描暴力实现（`a=6378137 m`、`f=1/298.257223563`）；nearest 容差 `max(1e-2, 1e-9*max)`。

```text
dataset=benchmarks/data/cities1000.txt cities=135233 accepted=135233 skipped=0 queries=100 city_queries=80 uniform_queries=20 postgis_dsn=configured
reference_backend=bruteforce_wgs84_vincenty available=1 queries=100 total_ms=4322.317405 radius100km_hits_avg=247.01 radius500km_hits_avg=4086.15 bbox2deg_hits_avg=263.82
postgis_geography_spheroid_backend=postgis_geography_spheroid available=1 queries=100 insert_ms=0.870426 finalize_ms=1818.239782 build_ms=1819.110208 ... radius100km_ms_p50=0.8939335 ... radius500km_ms_p50=4.5668565 ... bbox2deg_ms_p50=0.4094255 ... nearest_ms_p50=0.6595785 ...
postgis_geography_spheroid_available=1
postgis_geography_spheroid_expected=1
parity=ok
availability_criterion=ok
criterion=ok
```

| 指标 | 实测（`.csiv/s19/evidence/spheroid-public.log`） |
|---|---|
| 构建 | PostGIS geography spheroid `build_ms` **1819.110 ms**（insert 0.870 + finalize 1818.240）；独立 Vincenty 参考 100 查询总扫描 4322.317 ms |
| 100 km 半径（命中均值 247.01） | P50 **0.8939335 ms**，P85 3.0809197 ms，P95 4.6237458 ms |
| 500 km 半径（命中均值 4086.15） | P50 **4.5668565 ms**，P85 41.84411875 ms，P95 60.19897615 ms |
| 2° 经纬度 bbox（命中均值 263.82） | P50 **0.4094255 ms**，P85 0.8537636 ms，P95 1.09345905 ms |
| nearest | P50 **0.6595785 ms**，P85 0.8426502 ms，P95 1.07513095 ms |

零依赖/无 DSN 构建：`zero-spheroid-public.log` 输出 `postgis_geography_spheroid_available=0 postgis_geography_spheroid_expected=0 parity=ok availability_criterion=ok criterion=ok`，退出 0。

**如实披露**：预登记未设快于暴力参考或进程内 Flat 的速度阈值，也未宣称速度优势；构建约 1.82 s（高于 S18 球面约 1.63 s，因为椭球候选窗口更宽、索引膨胀更大）；查询走本机 TCP 与 PostGIS geography 索引，P50 在 0.41–4.57 ms 区间；与进程内 Flat 的对照不在本基准范围（本基准参考后端为独立 Vincenty 暴力实现，非 Flat 平面后端）。nearest 采用「球面上界 + `ST_DWithin(..., true)` 候选 + C++ Vincenty 精排」，非直接用椭球 `<->`（PostGIS `<->` 仍为球面距离，实测 `env-versions.log` 记录 `<->` 27798.703777411058 m）。

## 6. 回归与 CI（C4 / C5）

- **S18 球面 geography 回归**（`geography-public.log`）：`postgis_geography_available=1 postgis_geography_expected=1 parity=ok availability_criterion=ok criterion=ok`；构建 1578.701629 ms（insert 0.958572 + finalize 1577.743057）；100 km P50 0.607056 ms（命中 247.57）、500 km P50 2.361223 ms（命中 4094.55）、2° bbox 0.38036 ms（263.82）、nearest 0.337551 ms；零依赖 `zero-geography-public.log`：`postgis_geography_available=0 postgis_geography_expected=0 parity=ok criterion=ok`。
- **S17 平面 PostGIS 回归**（`postgis-public.log`）：`postgis_available=1 postgis_expected=1 parity=ok availability_criterion=ok criterion=ok`；构建 Flat 1.639882 ms / PostGIS 966.731174 ms（insert 1.261957 + finalize 965.469217）；1° 半径 P50 Flat 0.1058345 / PostGIS 0.477395 ms（命中 252.56），2° bbox 0.1313095 / 0.517072 ms（310.72），nearest 0.113575 / 0.2871365 ms。零依赖平面基准 `zero-postgis-public.log`：`postgis_available=0 postgis_expected=0 parity=ok criterion=ok`。
- **S16 RStarTree 公开回归**（`rstar-public-postgis.log`）：degree `parity=ok criterion=ok`，构建 12.556692 ms，半径 13.3864259× / bbox 12.12228739× / nearest 8.178414437×；metric `metric_parity=ok metric_criterion=ok`，构建 12.334242 ms，半径 14.57528399× / bbox 18.18590506× / nearest 13.05897958×；零依赖 `rstar-regression.log`：`rstar_available=0 parity=ok criterion=ok metric_criterion=ok`。
- **旧合成 `bench_spatial_index`**（`legacy-bench.log`，PostGIS 构建）：`points=100000 queries=200 parity=ok`，`backend=flat` 与 `backend=rtree` 均完成（`Auto`/`RTree` 仍为 `rtree`，R-tree 构建 4166.73 ms vs Flat 2.36848 ms）；零依赖构建 `legacy-zero.log` 记录 `backend=rtree unavailable`。
- **CI 接入**：`.github/workflows/ci.yml` 在现有 `postgis-backend` 作业新增 `PostGIS geography WGS84 spheroid spatial-index benchmark` 步骤（运行 `bench_spatial_index_postgis_spheroid`，grep `postgis_geography_spheroid_available=1`、`parity=ok`、`criterion=ok`）并上传 `postgis-spheroid-benchmark.txt`；作业总数维持 12。
- **CI 运行证据（连续两绿）**：run `51931253670`（head `0d05df5`）success，12/12 jobs success；`postgis-backend` 作业 id `160560564403` 的椭球基准输出 `postgis_geography_spheroid_available=1 postgis_geography_spheroid_expected=1 parity=ok availability_criterion=ok criterion=ok`，`cities=135233 accepted=135233 skipped=0 queries=100`，构建 981.481742 ms（insert 1.46115 + finalize 980.020592），100 km P50 0.592466 / 500 km P50 3.9850955 / 2° bbox P50 0.2838295 / nearest P50 0.472278 ms，独立 Vincenty 参考总扫描 4025.446246 ms；artifact `postgis-spheroid-benchmark.txt` 已上传。run `51931586567`（head `16dbf61`）success，12/12 jobs success；`postgis-backend` 作业 id `160561644781` 椭球基准同五项 token 全 `ok`，构建 765.865115 ms（insert 1.07169 + finalize 764.793425），100 km P50 0.646495 / 500 km P50 3.2495445 / 2° bbox P50 0.2023345 / nearest P50 0.315596 ms，参考总扫描 3516.547775 ms；artifact 已上传。证据 `.csiv/s19/evidence/ci-jobs-summary.txt`、`ci-spheroid-benchmark-extract.txt`、`ci-jobs-summary-2.txt`、`ci-spheroid-benchmark-extract-2.txt`。

## 7. 环境与复现

- 环境：WSL2 Ubuntu 24.04.1；PostgreSQL 16.16、PostGIS 3.4.2、libpq-dev 16.16（`env-versions.log`：`127.0.0.1:5432 - accepting connections`、`postgis_version=3.4 USE_GEOS=1 USE_PROJ=1 USE_STATS=1`）；`postgis/postgis:16-3.4` CI 服务容器不变。
- 语义探测（`env-versions.log`、`env-probe.log`、`env-explain.log`）：`ST_Distance(..., false)` 赤道 1° = `111195.07973463 m`；`use_spheroid=true` = `111319.49079327 m`；赤道 1° 纬度椭球 = `110574.3885578 m`；60°N 经度 1° 椭球 = `55799.47039326 m`；geography `<->` = `27798.703777411058 m`；`ST_DWithin(..., true)` EXPLAIN 显示 `geog && _st_expand(...)` GiST 索引条件。
- 复现命令：
  ```bash
  wsl.exe -u root -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s18/setup-db.sh
  export SPATIALAI_POSTGIS_DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3"
  ./build/s19-postgis/tests/spatialai_tests
  ./build/s19-postgis/benchmarks/bench_spatial_index_postgis_spheroid benchmarks/data/cities1000.txt 100
  ```
- 全链验证：`bash .csiv/s19/verify.sh`（见 `.csiv/s19/evidence/verify-summary.txt`）。

## 8. 价值台账与判级

`ISpatialIndex` 维持 **L2**（S19 关闭「WGS84 椭球 `use_spheroid=true` 距离口径」gap，新增显式椭球分支，不改 L2 定义）；`value-ledger.json` 的 `sprint` 更新为 `S19-POSTGIS-GEOGRAPHY-SPHEROID`，判据追加 `S19 附加`，实测追加 S19 spheroid 公开基准数据；看板五项指标不变：`seams=5 l1_plus=3 l2_plus=2 seam_coverage=0.60 value_realization_rate=0.60 criterion_registration_rate=1.00`（`value_dashboard.py --check` rc=0）。

**保留限制与下一步**：仍为单连接 + 会话临时表，无持久化业务表/连接池/事务 API；仅 `use_spheroid=true` 半径/nearest 距离口径，未实现完整 PostGIS `geography` 函数面；公开真实数据集仍只有 GeoNames cities1000 一个（metric ×10,000 为缩放套件）；兼容 `RTree`/`Auto` 仍不自动切换 PostGIS/PostGISGeography/PostGISGeographySpheroid；未引入 libspatialindex 外部 bulk-load；spheroid 构建约 1.82 s 慢于 S18 球面约 1.63 s；下一步候选：持久化业务表/连接池扩展、第二公开真实数据集（OSM POI）、geography 完整函数面评估。

## 9. 结论

S19 预登记 C1–C6 全部满足：零依赖 138/138、全后端 149/149、Clang 18 138/138、ASan/UBSan 138/138，全仓格式 0；公开 GeoNames 椭球基准 `postgis_geography_spheroid_available=1 postgis_geography_spheroid_expected=1 parity=ok availability_criterion=ok criterion=ok`，S18 球面、S17 平面与 S16 RStarTree 回归均 `ok`；CI 连续两绿（run 51931253670、51931586567，均 12/12 jobs success，椭球基准 `criterion=ok`）。`ISpatialIndex` 维持 **L2**，`Auto` 行为与三个显式 PostGIS 后端选择语义清晰。

相关文档：`docs/decisions.md`（D21）、`docs/environment-matrix.md` §23、`docs/build.md`、`docs/design-development-process-overview.md`、`.csiv/s19/规格卡.md`、`.csiv/s19/任务卡.md`、`.csiv/s19/验证矩阵.md`。