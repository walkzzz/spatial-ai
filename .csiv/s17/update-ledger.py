import json
from pathlib import Path

p = Path("docs/value-ledger.json")
data = json.loads(p.read_text(encoding="utf-8"))
data["updated"] = "2026-12-26"
data["sprint"] = "S17-POSTGIS-BACKEND"

seam = next(s for s in data["seams"] if s["seam"] == "ISpatialIndex")
seam["target"] = "L2（R*-tree / PostGIS 客户端）✅ S15 R*-tree；S16 自适应分桶 + 延迟 build()；S17 PostGIS 客户端 ✅"

if "S17" not in seam["level_rationale"]:
    seam["level_rationale"] += (
        " S17 补齐 PostGIS 客户端分支：WSL 真库 PostgreSQL 16.16 + PostGIS 3.4.2（postgis_version()=3.4 USE_GEOS=1 USE_PROJ=1 USE_STATS=1）"
        "与 libpq-dev 16.16 安装就绪；新增 SPATIALAI_WITH_POSTGIS 探测与显式 SpatialIndexBackend::PostGIS / make_postgis_spatial_index(dsn)"
        "（独立 libpq 连接 + 会话临时表 spatialai_points + COPY FROM STDIN + GiST 索引，radius 用 ST_DWithin、bbox 用 && + ST_MakeEnvelope 取候选后"
        " C++ 闭区间精确过滤，nearest 用 <-> KNN 回写精确距离）；公开 GeoNames cities1000 135,233 城市、100 查询上 postgis_available=1 parity=ok criterion=ok；"
        "零依赖/无 DSN 返回 nullptr、Auto 不自动选 PostGIS，与既有 RTree/Auto/RStarTree/Flat 契约一致；至此 L2 定义中的「R*-tree / PostGIS 客户端」两支均落地。"
    )

# Dedupe the duplicated S16 criterion tail and append the S17 criterion.
crit = seam["criterion"]
s16_block = (
    "S16 附加（预登记未下调）：同一公开 GeoNames cities1000 的 degree 与整体 ×10,000 metric 两套坐标/查询上，显式 RStarTree 与 Flat 逐项 parity=ok"
    "（半径/bbox 排序 ID 校验和，nearest 最小距离容差 1e-9 允许并列），两套半径 P50 加速 ≥2×、bbox P50 加速 ≥5×，RStarTree 总构建（insert+build()）≤50.0 ms；"
    "零依赖 rstar_available=0 parity=ok criterion=ok 退出 0；旧合成 bench_spatial_index 保持 parity=ok 且 Auto/RTree 仍为 rtree"
)
if crit.count(s16_block) > 1:
    # keep the first occurrence, drop the trailing duplicate
    first_end = crit.find(s16_block) + len(s16_block)
    crit = crit[:first_end] + crit[first_end:].replace("; " + s16_block, "")
if "S17 附加" not in crit:
    crit += (
        "; S17 附加（预登记未下调）：WSL 安装 PostgreSQL 16 + PostGIS 3 + libpq-dev，SELECT postgis_version() 返回 3.4 USE_GEOS=1 USE_PROJ=1 USE_STATS=1；"
        "有效 DSN 时 make_spatial_index(PostGIS) 非空且 name()==postgis，与 Flat 在 radius/bbox 闭边界、nearest（距离容差 1e-9 允许并列）、重复/负 id、空索引、"
        "build() 幂等、build 后插入、clear() 上 parity；缺/非法 DSN 返回 nullptr；Auto 仍为 rtree 或 flat 且不自动选 PostGIS；"
        "公开 GeoNames cities1000（135,233 城市、100 查询）上 postgis_available=1 parity=ok criterion=ok 退出 0，成对报告构建/查询分位数，不设快于进程内 Flat 的速度阈值；"
        "零依赖/无 DSN 构建允许 postgis_available=0 parity=ok criterion=ok 退出 0；零依赖 130/130、PostGIS+既有后端 /WX 141/141、Clang 18 130/130、ASan 130/130；"
        "全仓 clang-format 0；S16 双尺度公开基准与旧合成 bench_spatial_index 不回退"
    )
seam["criterion"] = crit

# Dedupe the earlier S16 measured block, keep the latest S16 run, then append S17.
meas = seam["measured"]
marker = "; S16 RStarTree 自适应分桶"
i1 = meas.find(marker)
i2 = meas.find(marker, i1 + 1) if i1 != -1 else -1
if i1 != -1 and i2 != -1:
    meas = meas[:i1] + meas[i2:]
if "S17 PostGIS" not in meas:
    meas += (
        "; S17 PostGIS 客户端（libpq + 会话临时表 + COPY + GiST；radius/bbox 候选 + C++ 闭区间精确过滤；nearest <-> KNN）"
        "公开 GeoNames 基准（build/s17-postgis，DSN 已设，cities=135233 accepted=135233 skipped=0 queries=100 city_queries=80 uniform_queries=20）："
        "postgis_dsn=configured postgis_available=1 postgis_expected=1 parity=ok criterion=ok，退出 0；"
        "构建 Flat 1.735277 ms / PostGIS insert 0.95933 + finalize 746.032458 = 746.991788 ms；"
        "1° 平面半径 P50 Flat 0.104451 ms / PostGIS 0.495086 ms（PostGIS P85 1.1074592 / P95 1.4799668；hits 252.56）；"
        "2° bbox P50 Flat 0.1184255 ms / PostGIS 0.406184 ms（PostGIS P85 0.76770075 / P95 0.95090355；hits 310.72）；"
        "nearest P50 Flat 0.110231 ms / PostGIS 0.23071 ms（PostGIS P85 0.2708496 / P95 0.33244945）；"
        "如实披露本机 TCP 查询慢于进程内 Flat 约 2.1–4.7×，构建约 747 ms，不宣称速度收益；"
        "零依赖/无 DSN 基准 postgis_dsn=none postgis_available=0 postgis_expected=0 parity=ok criterion=ok 退出 0；"
        "四套构建：零依赖 130/130、PostGIS+Ceres+GTSAM+libspatialindex /WX 141/141、Clang 18+PostGIS 130/130、ASan/UBSan+PostGIS 130/130；"
        "S16 公开基准回归（SpatialIndex=ON）degree/metric ×10,000 均 parity=ok criterion=ok（degree 半径 18.00×/bbox 12.04×/nearest 12.60×，metric 16.12×/15.84×/13.07×），"
        "zero-dependency rstar_available=0 parity=ok criterion=ok；旧合成 bench_spatial_index points=100000 queries=200 parity=ok，Auto/RTree 仍 rtree"
    )
seam["measured"] = meas

seam["gap"] = (
    "PostGIS 后端仅临时表 + 单连接，无持久化业务表/连接池/事务 API；仅平面 SRID 0，未接 SRID 4326 geography 测地距离；"
    "本机 TCP 查询 P50 约 0.23–0.50 ms，慢于进程内 Flat 约 2.1–4.7×，构建约 747 ms（如实披露，不设速度阈值）；"
    "公开平面基准仍仅 GeoNames cities1000 一个真实数据集（metric ×10,000 套件是同一数据缩放，不冒充第二数据集）；"
    "兼容 RTree/Auto 仍为点级 R*-tree（不自动切换 RStarTree 或 PostGIS）；未引入 libspatialindex createAndBulkLoadNewRTree 外部流式 bulk-load"
    "（当前为应用侧延迟收集 + 桶目录批量构建）；RStarTree 构建约 11.64–16.41 ms 仍高于 Flat 约 1.32–1.86 ms（约 6–12×）"
)
seam["next_action"] = (
    "Phase 4：在 PostGIS 后端评估 SRID 4326 geography 测地距离与持久化/连接池扩展选项，或扩展第二公开真实数据集（如 OSM POI）对照；"
    "评估 libspatialindex 外部 bulk-load 接口；若分桶目标/容量或公开平面基准变更，复跑 bench_spatial_index_dataset（D17/D18 revisit trigger）；"
    "若 PostGIS 方案或 libpq/PostGIS 主版本变更，复跑 bench_spatial_index_postgis 与 scripts/setup_postgis_test_db.sh（D19 revisit trigger）；"
    "若 H3 版本/档位或 pitch 系数变更，复跑环形几何探针与公开基准（D16 revisit trigger）"
)

for ev in [
    "docs/s17-postgis-backend-report.md",
    "benchmarks/bench_spatial_index_postgis.cpp",
    "scripts/setup_postgis_test_db.sh",
]:
    if ev not in seam["evidence"]:
        seam["evidence"].append(ev)

p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("updated ledger:", data["sprint"], seam["seam"], "level", seam["level"])
print("criterion len", len(seam["criterion"]), "measured len", len(seam["measured"]))
print("s16 occurrences in criterion:", seam["criterion"].count(s16_block))
print("s16 measured marker occurrences:", seam["measured"].count(marker))