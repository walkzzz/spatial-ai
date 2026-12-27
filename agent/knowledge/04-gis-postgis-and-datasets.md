# GIS、PostGIS 与公开数据集

## GIS 模块能力

`modules/gis/` 提供：

- `geo.hpp`：坐标类型、WGS84/ECEF/局部坐标转换与距离工具。
- `geonames.hpp`：GeoNames `cities1000.txt` TSV 加载。
- `index.hpp`：`ISpatialIndex`、`SpatialIndexBackend` 与工厂函数
  `make_spatial_index`；平面/持久化后端与连接池 API。
- `ourairports.hpp`：零依赖 RFC4180 CSV 解析器，解析 OurAirports `airports.csv`。
- `spherical_index.hpp`：球面索引接缝 `ISphericalIndex`、Geohash/H3 球面后端。

能力等级当前为 **L2**（显式后端与公开基准），不要宣称 L3。后端实现变更/新后端应遵循
`docs/decisions.md` 的 ADR 与 `docs/roadmap.md` 的缺口登记。

## 空间索引后端

- `Flat`：零依赖平面暴力扫描，构造快、查询慢，作为零依赖基准。
- `RStarTree`：libspatialindex R-tree；支持自适应分桶（S16）。
- `RStarTreeBulkLoad`：外部 STR 批量装载（S23），复用桶目录与精确过滤。
- `PostGIS`：平面临时空间索引（S17）。
- `PostGISPersistent`：平面业务表持久化，销毁同名重开并保留数据/事务（S20）。
- `PostGISGeography`：SRID 4326 `geography` 球面测地距离（S18）。
- `PostGISGeographySpheroid`：WGS84 椭球 `use_spheroid=true`（S19）。
- `PostGISGeographyPersistent` / `PostGISGeographySpheroidPersistent`：持久化 +
  显式事务（S22）。
- PostGIS 连接池（S21）：`configure_postgis_connection_pool` /
  `reset_postgis_connection_pool`，默认容量 4、checkout 3000 ms、idle 60000 ms、
  max_lifetime 300000 ms；提供复用、临时表隔离、超时/空闲淘汰与失效恢复测试。
- `Auto`：保持既有优先策略（RStarTree 优先，回退 Flat）；新后端均为显式选择。

## PostGIS 本地运行

```bash
# 启动脚本（WSL）
bash .csiv/s18/setup-db.sh
export SPATIALAI_POSTGIS_DSN='host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3'
pg_isready -h 127.0.0.1 -p 5432
psql "$SPATIALAI_POSTGIS_DSN" -c "SELECT postgis_version();"
```

PostgreSQL 16 + PostGIS 3.4 + libpq-dev 是当前环境基线（见
`docs/environment-matrix.md`）。无 DSN 时新后端允许 `available=0 expected=0` 回退。

## 公开数据集

| 数据集 | 文件 | 规模 | 校验/拉取 |
|---|---|---|---|
| GeoNames cities1000 | `benchmarks/data/cities1000.txt` | 135,233 城市 | `scripts/fetch_geonames_global.sh` |
| OurAirports airports.csv | `benchmarks/data/airports.csv` | 86,611 机场 | `scripts/fetch_ourairports_global.sh` |

OurAirports 固定事实：commit `6dfdbfb11daf271248891a6f43faa57bbe4d512d`，blob
`91e2e52af01ed13da78b56d0bc13031e5ce194e6`，12,794,777 bytes，86,612 lines，
SHA-256 `ee6189b7f993f706271d5b12b9b8fd867c5676bb1d9d33b992a04985a71e909a`。
固定数据通过 raw -> codeload tarball -> GitHub API 三级回退拉取并逐步校验，不 vendor。

## 基准与判据

- `bench_spatial_index_airports`：memory 后端（Flat/RStarTree/RStarTreeBulkLoad）+
  可选 PostGIS 平面/持久化、geography 临时/持久化（球面/椭球）、独立参考
  （球面 Haversine 与 WGS84 Vincenty）、连接池隔离/复用探针。
- 输出机器可读 token：`airports=86611 accepted=86611 skipped=0`、
  `postgis_persistent_built_rows=86611`、`overall_criterion=ok` 等。
- 判据强调 parity、重开行数一致、生命周期 dropped、零依赖回退与 availability；
  **不设 PostGIS 速度阈值**，如实披露 PostGIS 构建/查询慢于进程内 Flat/RStarTree。
- 其他基准：`bench_spatial_index_rstar_bulk`、`bench_spatial_index_dataset`、
  `bench_spatial_index_postgis_geography_persistent`、`bench_spatial_index_postgis`、
  `bench_spatial_index`。

## 已知注意事项

- libpq 的 `NOTICE:` 走 stderr，与未 flush 的 stdout 混合会打断日志行；持久化测量前
  需 `std::cout.flush()`，且日志校验要精确逐 token。
- 表名合法白名单 `[a-z_][a-z0-9_]{0,57}`，拒绝 `pg_` 前缀；基准使用
  `spatialai_bench_airport_p_<ticks>`、`_gp_<ticks>`、`_gpe_<ticks>` 并 `drop_table`。
- 公开基准结果不可跨环境直接比较；以固定种子、固定数据、明确判据为准。