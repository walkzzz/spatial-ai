import json
from pathlib import Path

p = Path("docs/value-ledger.json")
data = json.loads(p.read_text(encoding="utf-8"))
data["updated"] = "2026-12-26"
data["sprint"] = "S18-POSTGIS-GEOGRAPHY"

seam = next(s for s in data["seams"] if s["seam"] == "ISpatialIndex")
seam["target"] = (
    "L2（R*-tree / PostGIS 客户端）✅ S15 R*-tree；S16 自适应分桶 + 延迟 build()；"
    "S17 PostGIS 客户端；S18 PostGISGeography SRID 4326 测地距离 ✅"
)

if "S18 新增显式" not in seam["level_rationale"]:
    seam["level_rationale"] += (
        " S18 新增显式 SpatialIndexBackend::PostGISGeography / make_postgis_geography_spatial_index(dsn)"
        "（名称 postgis_geography；独立 libpq 连接 + 会话临时表 spatialai_geo_points，"
        "geom geometry(Point,4326) 与 geog geography(Point,4326) 两把 GiST 索引；radius 米制球面半径"
        "6371008.8 m 用 ST_DWithin(geog, query, expanded, false) 取候选 + C++ Haversine 闭区间精过滤，"
        "bbox 度制用 geom && ST_MakeEnvelope 取候选 + C++ 闭区间，nearest 用 geography <-> KNN + C++ Haversine 距离）；"
        "公开 GeoNames cities1000（135,233 城市、100 查询）上 postgis_geography_available=1 parity=ok criterion=ok；"
        "零依赖/无 DSN 返回 nullptr、Auto 不自动选 PostGISGeography；ISpatialIndex 维持 L2。"
    )

crit = seam["criterion"]
if "S18 附加" not in crit:
    crit += (
        "; S18 附加（预登记未下调）：有效 DSN 时 make_spatial_index(PostGISGeography) 非空且 name()==postgis_geography，"
        "坐标约定 lon/lat 度（lon∈[-180,180]、lat∈[-90,90]），radius 单位为米并采用固定球面半径 6371008.8 m（use_spheroid=false）闭区间，"
        "bbox 保持经纬度度闭区间，nearest 回写米制球面距离；与暴力球面参考在 radius/bbox 排序 ID 集合、nearest 距离容差 1e-6 m 上 parity，"
        "覆盖日界线/高纬/重复与负 id/空索引/build() 幂等/build 后插入/clear()/越界与非有限输入；缺或非法 DSN 返回 nullptr；"
        "Auto 与平面 PostGIS 行为不变；公开 GeoNames cities1000（135,233 城市、100 查询）上 "
        "postgis_geography_available=1 postgis_geography_expected=1 availability_criterion=ok parity=ok criterion=ok 退出 0，"
        "如实报告构建与查询分位数，不设速度阈值；零依赖/无 DSN 构建允许 postgis_geography_available=0 postgis_geography_expected=0 "
        "parity=ok criterion=ok 退出 0；零依赖 134/134、全后端 /WX 145/145、Clang 18 134/134、ASan 134/134；全仓 clang-format 0；"
        "S17 平面 PostGIS、S16 RStarTree 双尺度公开基准与旧合成 bench_spatial_index（Auto/RTree 仍 rtree）不回退"
    )
seam["criterion"] = crit

meas = seam["measured"]
if "S18 PostGISGeography" not in meas:
    meas += (
        "; S18 PostGISGeography（libpq + 临时表 spatialai_geo_points + geom/geog 双 GiST；radius 米制球面 R=6371008.8 m，"
        "bbox geom && ST_MakeEnvelope，nearest geography <-> + Haversine）公开 GeoNames 测地基准"
        "（build/s18-postgis，DSN 已设，cities=135233 accepted=135233 skipped=0 queries=100 city_queries=80 uniform_queries=20）："
        "postgis_geography_available=1 postgis_geography_expected=1 parity=ok availability_criterion=ok criterion=ok，退出 0；"
        "构建 1632.309277 ms（insert 0.986131 + finalize 1631.323146），暴力球面参考 100 查询总扫描 575.737349 ms；"
        "100 km 半径 P50 0.6204975 ms（P85 1.75504195 / P95 2.83755795；命中均值 247.57）；"
        "500 km 半径 P50 2.4505455 ms（P85 17.4473453 / P95 27.61608545；命中均值 4094.55）；"
        "2° bbox P50 0.4770275 ms（P85 0.99064775 / P95 1.37710585；命中均值 263.82）；"
        "nearest P50 0.3763775 ms（P85 0.50117755 / P95 0.6159763）；不设速度阈值、不宣称速度优势；"
        "零依赖/无 DSN 基准 postgis_geography_available=0 postgis_geography_expected=0 parity=ok availability_criterion=ok criterion=ok 退出 0；"
        "四套构建：零依赖 134/134、PostGIS+Ceres+GTSAM+libspatialindex /WX 145/145、Clang 18+PostGIS 134/134、ASan/UBSan+PostGIS 134/134；"
        "S17 平面 PostGIS 回归 postgis_available=1 postgis_expected=1 parity=ok criterion=ok（构建 734.076039 ms，半径 P50 0.5570845 ms、bbox 0.415955 ms、nearest 0.215625 ms）；"
        "S16 公开基准回归（SpatialIndex=ON）degree 半径 16.64401891×/bbox 17.44997874×/nearest 12.28252057×，metric 19.1205932×/18.23310926×/9.019778376×，均 parity=ok criterion=ok；"
        "旧合成 bench_spatial_index points=100000 queries=200 parity=ok，Auto/RTree 仍 rtree"
    )
seam["measured"] = meas

seam["gap"] = (
    "PostGIS/PostGISGeography 后端仍仅临时表 + 单连接，无持久化业务表/连接池/事务 API；"
    "PostGISGeography 固定球面半径 6371008.8 m（use_spheroid=false），未实现 WGS84 椭球 use_spheroid=true 默认语义或完整 geography 函数面；"
    "PostGIS 平面查询 P50 约 0.22–0.56 ms、慢于进程内 Flat 约 2.2–5.4×、构建约 734 ms；geography 构建约 1632 ms、查询走本机 TCP，均如实披露、不设速度阈值；"
    "公开真实数据集仍仅 GeoNames cities1000 一个（metric ×10,000 套件为同一数据缩放，不冒充第二数据集）；"
    "兼容 RTree/Auto 仍为点级 R*-tree（不自动切换 RStarTree/PostGIS/PostGISGeography）；"
    "未引入 libspatialindex createAndBulkLoadNewRTree 外部流式 bulk-load；RStarTree 构建约 11.32–13.49 ms 仍高于 Flat 约 1.28–1.88 ms"
)
seam["next_action"] = (
    "Phase 4：在 PostGIS/PostGISGeography 后端评估持久化业务表/连接池/事务 API 与 WGS84 椭球 use_spheroid=true 距离口径，"
    "或扩展第二公开真实数据集（如 OSM POI）对照；评估 libspatialindex 外部 bulk-load 接口；"
    "若分桶目标/容量或公开平面基准变更，复跑 bench_spatial_index_dataset（D17/D18 revisit trigger）；"
    "若 PostGIS 方案或 libpq/PostGIS 主版本变更，复跑 bench_spatial_index_postgis、bench_spatial_index_postgis_geography 与 scripts/setup_postgis_test_db.sh（D19/D20 revisit trigger）；"
    "若 H3 版本/档位或 pitch 系数变更，复跑环形几何探针与公开基准（D16 revisit trigger）"
)

for ev in [
    "docs/s18-postgis-geography-report.md",
    "benchmarks/bench_spatial_index_postgis_geography.cpp",
]:
    if ev not in seam["evidence"]:
        seam["evidence"].append(ev)

p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("updated ledger:", data["sprint"], seam["seam"], "level", seam["level"])
print("criterion len", len(seam["criterion"]), "measured len", len(seam["measured"]))
print("canonical dup count:", seam["criterion"].count("S18 附加"))