# S18 执行报告：PostGIS SRID 4326 geography 测地距离后端

- 日期：2026-12-26；Sprint：`S18-POSTGIS-GEOGRAPHY`；基线：`4cad62a`（S17 收口）；CSIV 1.36.0（`sync_publish --mode auto` 实测 `up-to-date-unverified`，doctor PASS，成熟度 M1 / gate_fit 有效）。

## 1. 上游信号与目标

`docs/value-ledger.json` 中 `ISpatialIndex` L2 的首项 gap 为「仅平面 SRID 0，未接 SRID 4326 geography 测地距离」，`next_action` 为「在 PostGIS 后端评估 SRID 4326 geography 测地距离与持久化/连接池扩展选项」；S17 报告亦将 SRID 4326 测地距离列为后续候选。

本 Sprint 在 S17 真实平面 PostGIS 后端（`PostGIS` / `make_postgis_spatial_index`）之上新增**显式斜交物语义**的 `SpatialIndexBackend::PostGISGeography` 与 `make_postgis_geography_spatial_index(const char* dsn = nullptr)`：坐标约定 `Vec2{x=经度(度), y=纬度(度)}`，合法域 `lon∈[-180,180]`、`lat∈[-90,90]`；`within_radius` 半径单位为**米**（WGS84 球面半径 `6371008.8 m`，PostGIS `use_spheroid=false`，闭区间）；`within_bbox` 仍为经纬度闭区间（度）；`nearest` 回写米制球面距离。`Auto` 行为不变（仍 `rtree`/`flat`，不自动选 PostGIS/PostGISGeography）。

## 2. 规格卡与预登记判据

规格卡 `.csiv/s18/规格卡.md`、任务卡 `.csiv/s18/任务卡.md`、验证矩阵 `.csiv/s18/验证矩阵.md` 于实现前落盘，预登记判据（不可事后下调）：

- **C1 测试与构建**：零依赖（`SPATIALAI_WITH_POSTGIS=OFF`）**134/134**；PostGIS+Ceres+GTSAM+libspatialindex `/WX` **145/145**（DSN 已设，真实连接）；零依赖基准构建 **134/134**；Clang 18+PostGIS **134/134**；ASan/UBSan+PostGIS **134/134**；全仓 `clang-format --dry-run --Werror` 0 违规。
- **C2 语义与契约**：有效 DSN 时 `make_spatial_index(PostGISGeography)` 非空且 `name()=="postgis_geography"`；半径（米，球面 `R=6371008.8` 闭区间）与暴力球面参考 ID 集合完全一致；bbox（度，闭区间）ID 集合完全一致；nearest 距离容差 `1e-6` m（允许并列）；覆盖日界线、高纬、重复/负 id、空索引、`build()` 幂等、build 后插入、`clear()`、越界/非有限输入；缺/非法 DSN 返回 `nullptr`；`Auto` 不变，平面 `PostGIS` 行为不变。
- **C3 公开测地基准**：GeoNames cities1000（135,233 城市、100 查询）上 `postgis_geography_available=1 postgis_geography_expected=1 availability_criterion=ok parity=ok criterion=ok` 且退出 0；如实报告构建耗时与 100 km/500 km 半径、2° bbox、nearest 的命中均值与 P50/P85/P95，不设速度阈值、禁止虚报；零依赖/无 DSN `postgis_geography_available=0 postgis_geography_expected=0 parity=ok criterion=ok` 退出 0。
- **C4 回归**：S17 平面 PostGIS 基准仍 `postgis_available=1 parity=ok criterion=ok`；S16 RStarTree 公开基准 `criterion=ok`/`metric_criterion=ok`；旧合成 `bench_spatial_index` `parity=ok` 且 Auto/RTree 仍 `rtree`。
- **C5 CI**：推送后 `postgis-backend` 作业真实运行 geography 基准并通过，全套作业连续两次全绿（12/12 jobs success），日志含 `postgis_geography_available=1`、`parity=ok`、`criterion=ok`。
- **C6 文档与流程**：S18 报告、D20、environment-matrix §22、roadmap/sprints/testing-system/README/README.zh/CHANGELOG/value-ledger/value-dashboard/design-development-process-overview 更新；`value_dashboard.py --check` 通过；`.csiv/s18/verify.sh` 全链 rc=0；问题关闭、复盘与度量如实记录。

## 3. 实现摘要

### 3.1 公开 API

- `modules/gis/include/spatialai/gis/index.hpp`：`enum class SpatialIndexBackend` 增加 `PostGISGeography`（名称 `"postgis_geography"`，排在 `PostGIS` 后）；声明 `std::unique_ptr<ISpatialIndex> make_postgis_geography_spatial_index(const char* dsn = nullptr);`；三级中英注释同步。
- `modules/gis/src/spatial_index_backends.cpp`：`make_spatial_index(PostGISGeography)` 调用新工厂；空/`nullptr` DSN 读 `SPATIALAI_POSTGIS_DSN`；未编译（零依赖构建）、缺 DSN、连接失败、缺 PostGIS 扩展均返回 `nullptr`；`Auto` 保持 `rtree`/`flat`。

### 3.2 真实 geography 后端

`PostGISGeographySpatialIndex`（`#if defined(SPATIALAI_USE_POSTGIS)` 段）每个实例独立 libpq 连接与会话临时表：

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
- `build()`：单事务 `COPY FROM STDIN` 批量导入（`%d\t%.17g\t%.17g\tSRID=4326;POINT(lon lat)\tSRID=4326;POINT(lon lat)`）并建两把 GiST 索引：`spatialai_geo_points_geom_gist (geom)` 与 `spatialai_geo_points_geog_gist (geog)`；幂等、查询前惰性触发、build 后插入继续 COPY 追加。
- `within_radius(query, radius)`：radius 为米（球面 `R=6371008.8`，`use_spheroid=false` 闭区间）；先用 `ST_DWithin(geog, ST_SetSRID(ST_MakePoint($1,$2),4326)::geography, expanded, false)`（`expanded = r + max(1e-5, r*1e-9)`）取 GiST 候选，再用同半径常数 C++ Haversine 精确闭区间过滤；负半径/非有限/越界查询返回空。
- `within_bbox(min, max)`：经纬度度闭区间；先用 `geom && ST_MakeEnvelope($1,$2,$3,$4,4326)`（envelope 夹到合法域并扩 eps）取 GiST 候选，再用 C++ 经纬度闭区间精过滤；非有限/反向/越界查询返回空。
- `nearest(query, distance)`：`ORDER BY geog <-> ST_SetSRID(ST_MakePoint($1,$2),4326)::geography LIMIT 1` 取 KNN 候选，再回写 C++ Haversine 精确米制距离；空索引/非法查询返回 `-1` 且不改写 `distance`。
- `clear()`：`TRUNCATE TABLE spatialai_geo_points`；连接/查询错误返回空结果/`-1`，不抛异常。

### 3.3 过程中发现并修复的问题

1. **米制语义测试自误**：`postgis_geography_metric_semantics` 初版把 `{60,10}`/`{60,11}`（纬差 1°）当作 60°N 经度 1° 收敛用例，首跑失败；改为同纬度 `{60,60}`/`{61,60}`（60°N 经度 1° ≈ 55.6 km）后通过，钉在 `tests/test_gis.cpp` 行 1348–1358。
2. **bbox 候选漏点**：公开基准首跑 `parity=MISMATCH`（radius 命中 247.57 / 4094.55 一致，bbox 263.82 vs 263.79），根因为 `geog && ST_MakeEnvelope(...)::geography` 漏掉少量 bbox 边界点；修复为增加 `geom geometry(Point,4326)` 列 + geom GiST，并用 `geom && ST_MakeEnvelope(...)` 取候选再 C++ 精过滤（`spatial_index_backends.cpp` 行 1124–1129、1219–1220）。

两项均已记录到 `.csiv/issues.jsonl` 并关闭（minor + minor，证据见 `.csiv/s18/evidence/issue-test-latitude.txt`、`issue-bbox-envelope.txt`）。

## 4. 测试与构建矩阵（C1 / C2）

新增 4 项非条件测试：`postgis_geography_backend_selection`、`postgis_geography_matches_reference`、`postgis_geography_metric_semantics`、`postgis_geography_invalid_inputs`；零依赖构建中真实连接断言跳过、显式后端返回 `nullptr`。测试计数：零依赖/Clang/ASan 130→**134**，全后端 141→**145**。

| 构建 | 配置摘要 | 结果 |
|---|---|---|
| `build/s18-zero-bench`（零依赖 + bench） | `Ceres=OFF GTSAM=OFF SpatialIndex=OFF PostGIS=OFF H3=OFF` | `/WX` 通过；**134/134**；4 项 geography 用例 `[PASS]` |
| `build/s18-postgis`（全后端 + bench，DSN 已设） | `Ceres=ON GTSAM=ON SpatialIndex=ON PostGIS=ON H3=OFF` | `/WX` 通过；**145/145**（134 + 5 IMU + 6 ISAM2）；4 项 geography 用例 `[PASS]` |
| `build/s18-clang`（Clang 18 + PostGIS） | `PostGIS=ON`，其余可选 OFF | `/WX` 通过；**134/134** |
| `build/s18-asan`（Debug ASan/UBSan + PostGIS） | `PostGIS=ON`，`SPATIALAI_ENABLE_SANITIZERS=ON` | **134/134**，无 ASan/泄漏报错 |

证据：`.csiv/s18/evidence/s18-zero-bench-tests.log`、`s18-postgis-tests.log`、`s18-clang-tests.log`、`s18-asan-tests.log` 末尾均为 `134/134` 或 `145/145` 且 `0 failure(s)`；`red-build.log` 记录实现前 RED（`PostGISGeography` 与 `make_postgis_geography_spatial_index` 未声明）编译失败；`format-check.log` 0 行（全仓 clang-format 0 违规）。

`postgis_geography_matches_reference` 覆盖：日界线 `179.9/-179.9`、高纬、重复 id/坐标、负 id、精确边界、空索引、`build()` 幂等、build 后插入 `7777`、`clear()` 后重插 `42`；半径/bbox 排序 ID 集合与暴力球面参考完全一致，nearest 距离容差 `1e-6 m`。`postgis_geography_metric_semantics` 验证赤道 1°≈`111195.08 m`、60°N 经度 1°≈`55597 m`、bbox 度语义、nearest `0.2°`=`22239.0159469 m`。`postgis_geography_invalid_inputs` 验证 NaN/Inf/越界插入忽略与查询安全。

## 5. 公开 GeoNames 测地基准（C3）

`bench_spatial_index_postgis_geography benchmarks/data/cities1000.txt 100`（GeoNames cities1000，135,233 城市，固定 SHA-256，100 查询 = 80 城市 + 20 全球均匀；DSN 已设）；参考后端为单次扫描同时计算四种查询的暴力球面实现（`R=6371008.8 m`）。

```text
dataset=benchmarks/data/cities1000.txt cities=135233 accepted=135233 skipped=0 queries=100 city_queries=80 uniform_queries=20 postgis_dsn=configured
reference_backend=bruteforce_spherical available=1 queries=100 total_ms=575.737349 radius100km_hits_avg=247.57 radius500km_hits_avg=4094.55 bbox2deg_hits_avg=263.82
postgis_geography_backend=postgis_geography available=1 queries=100 insert_ms=0.986131 finalize_ms=1631.323146 build_ms=1632.309277 ... radius100km_ms_p50=0.6204975 ... radius500km_ms_p50=2.4505455 ... bbox2deg_ms_p50=0.4770275 ... nearest_ms_p50=0.3763775 ...
postgis_geography_available=1
postgis_geography_expected=1
parity=ok
availability_criterion=ok
criterion=ok
```

| 指标 | 实测（`.csiv/s18/evidence/geography-public.log`） |
|---|---|
| 构建 | PostGIS geography `build_ms` **1632.309 ms**（insert 0.986 + finalize 1631.323）；暴力参考 100 查询总扫描 575.737 ms |
| 100 km 半径（命中均值 247.57） | P50 **0.6204975 ms**，P85 1.75504195 ms，P95 2.83755795 ms |
| 500 km 半径（命中均值 4094.55） | P50 **2.4505455 ms**，P85 17.4473453 ms，P95 27.61608545 ms |
| 2° 经纬度 bbox（命中均值 263.82） | P50 **0.4770275 ms**，P85 0.99064775 ms，P95 1.37710585 ms |
| nearest | P50 **0.3763775 ms**，P85 0.50117755 ms，P95 0.6159763 ms |

零依赖/无 DSN 构建：`zero-geography-public.log` 输出 `postgis_geography_available=0 postgis_geography_expected=0 parity=ok availability_criterion=ok criterion=ok`，退出 0。

**如实披露**：预登记未设快于暴力参考或进程内 Flat 的速度阈值，也未宣称速度优势；构建约 1.63 s（远高于 S17 平面后端约 0.73 s，因为需写入 `geom` 与 `geog` 两列并建两把 GiST 索引，且 geography 索引构建更重）；查询走本机 TCP 与 PostGIS geography 索引，P50 在亚毫秒至 2.5 ms 区间。与进程内 Flat 的对照不在本基准范围（本基准参考后端为暴力球面实现，非 Flat 平面后端）。

## 6. 回归与 CI（C4 / C5）

- **S17 平面 PostGIS 回归**（`postgis-public.log`）：`postgis_available=1 postgis_expected=1 parity=ok availability_criterion=ok criterion=ok`；构建 Flat 1.490847 ms / PostGIS 734.076039 ms（insert 0.868341 + finalize 733.207698）；1° 半径 P50 Flat 0.1030695 / PostGIS 0.5570845 ms（命中 252.56），2° bbox 0.116101 / 0.415955 ms（310.72），nearest 0.10681 / 0.215625 ms。零依赖平面基准 `zero-postgis-public.log`：`postgis_available=0 postgis_expected=0 parity=ok criterion=ok`。
- **S16 RStarTree 公开回归**（`rstar-public-postgis.log`）：degree `parity=ok criterion=ok`，构建 13.493961 ms，半径 16.64401891× / bbox 17.44997874× / nearest 12.28252057×；metric `metric_parity=ok metric_criterion=ok`，构建 11.319578 ms，半径 19.1205932× / bbox 18.23310926× / nearest 9.019778376×；零依赖 `rstar-regression.log`：`rstar_available=0 parity=ok criterion=ok metric_criterion=ok`。
- **旧合成 `bench_spatial_index`**（`legacy-bench.log`，PostGIS 构建）：`points=100000 queries=200 parity=ok`，`backend=flat` 与 `backend=rtree` 均完成（`Auto`/`RTree` 仍为 `rtree`，R-tree 构建 4175.29 ms vs Flat 3.1745 ms）；零依赖构建 `legacy-zero.log` 记录 `backend=rtree unavailable`。
- **CI（待推送后回填）**：`.github/workflows/ci.yml` 在现有 `postgis-backend` 作业新增 `PostGIS geography spatial-index benchmark` 步骤（运行 `bench_spatial_index_postgis_geography`，grep `postgis_geography_available=1`、`parity=ok`、`criterion=ok`）并上传 `postgis-geography-benchmark.txt`；作业总数维持 12。
- **CI 运行证据**：推送后见 `.csiv/s18/evidence/ci-*.txt`（连续两次 12/12 jobs success，日志含 `postgis_geography_available=1`、`parity=ok`、`criterion=ok`）。

## 7. 环境与复现

- 环境：WSL2 Ubuntu 24.04.1；PostgreSQL 16.16、PostGIS 3.4.2、libpq-dev 16.16（`env-versions.log`：`postgresql_online=1`、`postgis_version=3.4 USE_GEOS=1 USE_PROJ=1 USE_STATS=1`）；`postgis/postgis:16-3.4` CI 服务容器不变。
- 语义探测（`env-probe.log`）：`ST_Distance(..., false)` 赤道 1° = `111195.07973463 m`；`use_spheroid=true` = `111319.49079327 m`；`COPY` 到 `geography(Point,4326)` 成功；`ST_DWithin(...,112000,false)` 含 1° 点、`111000` 不含；geography `<->` 返回 `22239.015946926316 m`。
- 复现命令：
  ```bash
  wsl.exe -u root -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s18/setup-db.sh
  export SPATIALAI_POSTGIS_DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3"
  ./build/s18-postgis/tests/spatialai_tests
  ./build/s18-postgis/benchmarks/bench_spatial_index_postgis_geography benchmarks/data/cities1000.txt 100
  ```
- 全链验证：`bash .csiv/s18/verify.sh`（见 `.csiv/s18/evidence/verify-summary.txt`）。

## 8. 价值台账与判级

`ISpatialIndex` 维持 **L2**（S18 关闭「未接 SRID 4326 geography 测地距离」gap，新增显式 geography 分支，不改 L2 定义）；`value-ledger.json` 的 `sprint` 更新为 `S18-POSTGIS-GEOGRAPHY`，判据追加 `S18 附加`，实测追加 S18 geography 公开基准数据；看板五项指标不变：`seams=5 l1_plus=3 l2_plus=2 seam_coverage=0.60 value_realization_rate=0.60 criterion_registration_rate=1.00`（`value_dashboard.py --check` rc=0）。

**保留限制与下一步**：仍为单连接 + 会话临时表，无持久化业务表/连接池/事务 API；固定球面半径 `6371008.8 m`（`use_spheroid=false`），未实现 WGS84 椭球 `use_spheroid=true` 默认语义或完整 PostGIS `geography` 函数面；公开真实数据集仍只有 GeoNames cities1000 一个（metric ×10,000 为缩放套件）；兼容 `RTree`/`Auto` 仍不自动切换 PostGIS/PostGISGeography；未引入 libspatialindex 外部 bulk-load；geography 构建约 1.63 s 慢于 S17 平面构建约 0.73 s；下一步候选：持久化业务表/连接池扩展、第二公开真实数据集（OSM POI）、椭球距离口径评估。

## 9. 结论

S18 预登记 C1–C4、C6 本地证据齐全，C5 待推送后 CI 连续两绿收口；零依赖 134/134、全后端 145/145、Clang 18 134/134、ASan/UBSan 134/134，全仓格式 0；公开 GeoNames 测地基准 `postgis_geography_available=1 postgis_geography_expected=1 parity=ok availability_criterion=ok criterion=ok`，S17 平面与 S16 RStarTree 回归均 `ok`。`ISpatialIndex` 维持 **L2**，`Auto` 行为与 `PostGISGeography` 显式选择语义清晰。

相关文档：`docs/decisions.md`（D20）、`docs/environment-matrix.md` §22、`docs/build.md`、`docs/design-development-process-overview.md`、`.csiv/s18/规格卡.md`、`.csiv/s18/任务卡.md`、`.csiv/s18/验证矩阵.md`。