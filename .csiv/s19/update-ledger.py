#!/usr/bin/env python3
"""Idempotently update docs/value-ledger.json for S19."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LEDGER = ROOT / "docs" / "value-ledger.json"

data = json.loads(LEDGER.read_text(encoding="utf-8"))
data["updated"] = "2026-12-26"
data["sprint"] = "S19-POSTGIS-GEOGRAPHY-SPHEROID"

seam = next(s for s in data["seams"] if s["seam"] == "ISpatialIndex")

if "S19" not in seam["target"]:
    seam["target"] += "；S19 PostGISGeographySpheroid WGS84 椭球 use_spheroid=true 距离口径 ✅"

if "S19 新增显式 SpatialIndexBackend::PostGISGeographySpheroid" not in seam["level_rationale"]:
    seam["level_rationale"] += (
        " S19 新增显式 SpatialIndexBackend::PostGISGeographySpheroid / "
        "make_postgis_geography_spheroid_spatial_index(dsn)（名称 postgis_geography_spheroid；"
        "复用 spatialai_geo_points 双 GiST 临时表；radius 以 ST_DWithin(geog, query, expanded, true) "
        "取候选 + C++ WGS84 Vincenty 闭区间精过滤，bbox 沿用 geom && ST_MakeEnvelope 路径，"
        "nearest 以 geography <-> 球面最近点及 ST_Distance(..., true) 作 seed 上界，再以 "
        "ST_DWithin(..., true) 收集候选并由 C++ Vincenty 取最小，非收敛回退 SQL ST_Distance(..., true)）；"
        "公开 GeoNames cities1000（135,233 城市、100 查询）上 postgis_geography_spheroid_available=1 "
        "parity=ok criterion=ok；零依赖/无 DSN 返回 nullptr、Auto 不自动选 PostGISGeographySpheroid、"
        "S17/S18 语义不变；ISpatialIndex 维持 L2。"
    )

if "S19 附加（预登记未下调）" not in seam["criterion"]:
    seam["criterion"] += (
        "; S19 附加（预登记未下调）：有效 DSN 时 make_spatial_index(PostGISGeographySpheroid) 非空且 "
        "name()==postgis_geography_spheroid，坐标约定 lon/lat 度（lon∈[-180,180]、lat∈[-90,90]），"
        "radius 单位为米并采用 WGS84 椭球（use_spheroid=true）闭区间，bbox 保持经纬度度闭区间，"
        "nearest 回写米制 WGS84 椭球距离；与独立 Vincenty 参考在 radius/bbox 排序 ID 集合、nearest 距离容差 "
        "1e-6 m 上 parity，覆盖赤道经纬各向异性、60°N 经度收敛、精确闭边界、日界线、高纬、重复与负 id、"
        "空索引、build() 幂等、build 后插入、clear()、越界与非有限输入；缺或非法 DSN 返回 nullptr；"
        "Auto 与 S17/S18 行为不变；公开 GeoNames cities1000（135,233 城市、100 查询）上 "
        "postgis_geography_spheroid_available=1 postgis_geography_spheroid_expected=1 "
        "availability_criterion=ok parity=ok criterion=ok 退出 0，如实报告构建与查询分位数，不设速度阈值；"
        "零依赖/无 DSN 构建允许 postgis_geography_spheroid_available=0 postgis_geography_spheroid_expected=0 "
        "parity=ok criterion=ok 退出 0；零依赖 138/138、全后端 /WX 149/149、Clang 18 138/138、ASan 138/138；"
        "全仓 clang-format 0；S18 球面 geography、S17 平面 PostGIS、S16 RStarTree 双尺度公开基准与旧合成 "
        "bench_spatial_index（Auto/RTree 仍 rtree）不回退"
    )

if "S19 PostGISGeographySpheroid" not in seam["measured"]:
    seam["measured"] += (
        "; S19 PostGISGeographySpheroid（复用 spatialai_geo_points 双 GiST 临时表；radius 用 "
        "ST_DWithin(..., true) 候选 + C++ WGS84 Vincenty 闭区间，bbox 沿用 geom 路径，nearest 用 <-> 球面上界 + "
        "ST_DWithin(..., true) 候选 + C++ Vincenty 取最小）公开 GeoNames 椭球基准（build/s19-postgis，DSN 已设，"
        "cities=135233 accepted=135233 skipped=0 queries=100 city_queries=80 uniform_queries=20）："
        "postgis_geography_spheroid_available=1 postgis_geography_spheroid_expected=1 parity=ok "
        "availability_criterion=ok criterion=ok，退出 0；构建 1819.110208 ms（insert 0.870426 + finalize "
        "1818.239782），独立 Vincenty 暴力参考 100 查询总扫描 4322.317405 ms；100 km 半径 P50 0.8939335 ms"
        "（P85 3.0809197 / P95 4.6237458；命中均值 247.01）；500 km 半径 P50 4.5668565 ms（P85 41.84411875 / "
        "P95 60.19897615；命中均值 4086.15）；2° bbox P50 0.4094255 ms（P85 0.8537636 / P95 1.09345905；"
        "命中均值 263.82）；nearest P50 0.6595785 ms（P85 0.8426502 / P95 1.07513095）；不设速度阈值、"
        "不宣称速度优势；零依赖/无 DSN 基准 postgis_geography_spheroid_available=0 "
        "postgis_geography_spheroid_expected=0 parity=ok availability_criterion=ok criterion=ok 退出 0；"
        "四套构建：零依赖 138/138、PostGIS+Ceres+GTSAM+libspatialindex /WX 149/149、Clang 18+PostGIS 138/138、"
        "ASan/UBSan+PostGIS 138/138；S18 球面 geography 回归 postgis_geography_available=1 "
        "postgis_geography_expected=1 parity=ok criterion=ok（构建 1578.701629 ms，100 km P50 0.607056 ms、"
        "500 km 2.361223 ms、bbox 0.38036 ms、nearest 0.337551 ms）；S17 平面 PostGIS 回归 "
        "postgis_available=1 postgis_expected=1 parity=ok criterion=ok（构建 966.731174 ms，半径 P50 "
        "0.477395 ms、bbox 0.517072 ms、nearest 0.2871365 ms）；S16 公开基准回归 degree 半径 13.3864259×/"
        "bbox 12.12228739×/nearest 8.178414437×、metric 14.57528399×/18.18590506×/13.05897958×，均 parity=ok "
        "criterion=ok；旧合成 bench_spatial_index points=100000 queries=200 parity=ok，Auto/RTree 仍 rtree"
    )

seam["gap"] = (
    "PostGIS/PostGISGeography/PostGISGeographySpheroid 后端仍仅临时表 + 单连接，无持久化业务表/连接池/事务 API；"
    "geography 未实现完整 PostGIS 函数面（椭球模式覆盖 within_radius 与 nearest 的 use_spheroid=true 距离口径）；"
    "PostGIS 平面查询 P50 约 0.22–0.56 ms、慢于进程内 Flat 约 2.2–5.4×、构建约 0.73–0.97 s；"
    "geography 球面构建约 1.58–1.63 s、椭球约 1.82 s、查询走本机 TCP，均如实披露、不设速度阈值；"
    "公开真实数据集仍仅 GeoNames cities1000 一个（metric ×10,000 套件为同一数据缩放，不冒充第二数据集）；"
    "兼容 RTree/Auto 仍为点级 R*-tree（不自动切换 RStarTree/PostGIS/PostGISGeography/PostGISGeographySpheroid）；"
    "未引入 libspatialindex createAndBulkLoadNewRTree 外部流式 bulk-load；"
    "RStarTree 构建约 11.3–13.5 ms 仍高于 Flat 约 1.3–1.9 ms"
)
seam["next_action"] = (
    "Phase 4：在 PostGIS/PostGISGeography 后端评估持久化业务表/连接池/事务 API，或扩展第二公开真实数据集"
    "（如 OSM POI）对照、完整 geography 函数面；评估 libspatialindex 外部 bulk-load 接口；"
    "若分桶目标/容量或公开平面基准变更，复跑 bench_spatial_index_dataset（D17/D18 revisit trigger）；"
    "若 PostGIS 方案或 libpq/PostGIS 主版本变更，复跑 bench_spatial_index_postgis、"
    "bench_spatial_index_postgis_geography、bench_spatial_index_postgis_spheroid 与 scripts/setup_postgis_test_db.sh"
    "（D19/D20/D21 revisit trigger）；若 H3 版本/档位或 pitch 系数变更，复跑环形几何探针与公开基准（D16 revisit trigger）"
)

for item in ("docs/s19-postgis-geography-spheroid-report.md", "benchmarks/bench_spatial_index_postgis_spheroid.cpp"):
    if item not in seam["evidence"]:
        seam["evidence"].append(item)

LEDGER.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("updated", LEDGER)