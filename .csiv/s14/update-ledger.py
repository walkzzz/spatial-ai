import json
from pathlib import Path

p = Path("docs/value-ledger.json")
d = json.loads(p.read_text(encoding="utf-8"))
for s in d["seams"]:
    if s["seam"] != "ISpatialIndex":
        continue
    s["criterion"] = (
        "固定 10⁵ 点固定种子索引基准：至少两档选择率 + 最近邻 + 插入构建耗时成对报告，"
        "且先校验与 flat 后端 parity; S12/G5 附加：公开 GeoNames cities1000（135,233 城市、"
        "固定 commit+SHA-256）上 geohash/H3/暴力参考逐项 parity=ok，并成对报告构建与查询延迟 "
        "P50/P85/P95; S14 附加（预登记未下调）：H3 可用时同一公开数据上 parity=ok，且 10/100/1000 km "
        "半径 P50 加速各 ≥5×、2° bbox P50 加速 ≥3×、nearest P50 加速 ≥5×，H3 构建耗时 ≤3× S12 "
        "基线（≤500.6 ms），任一不满足 criterion=fail 非零退出；H3 未编译时只要求 geohash parity=ok"
    )
    s["measured"] = (
        s["measured"].rstrip("。")
        + "；S14 H3 多分辨率 + 0.25° 纬度带快速路径公开全球基准（build/s14，cities=135233 queries=100，"
        "parity=ok criterion=ok）：H3 构建 215.49 ms（S12 166.86 ms 的 1.29×，≤3× 判据）；10 km P50 "
        "9.17 µs（P85 11.69 / P95 15.90，暴力 5.4318 ms，592.1×）；100 km P50 174.88 µs（P85 246.06 / "
        "P95 285.04，暴力 5.4168 ms，31.0×）；1000 km P50 429.89 µs（P85 1240.78 / P95 1712.99，"
        "暴力 5.6162 ms，13.1×）；2° bbox P50 20.24 µs（暴力 0.1215 ms，6.0×）；nearest P50 33.86 µs "
        "（暴力 5.5006 ms，162.4×）；geohash 路径不改（10 km 14.2 µs、100 km 64.5 µs、1000 km 983.0 µs、"
        "bbox 47.5 µs、nearest 4.77 ms）且与暴力参考逐项 parity；零依赖 H3=OFF h3_available=0 "
        "parity=ok criterion=ok"
    )
    s["gap"] = (
        "平面接缝未达 L2（缺 R*-tree/PostGIS 真实后端）；H3 加速依赖 libh3 与 {9,6,3,0} 四档多分辨率"
        "（1.3× 平均边长 +2 环，k≤40），构建 215.49 ms 高于 geohash 47.88 ms（约 4.5×）；"
        "H3 未编译时退回 geohash/flat 参考；公开基准仍仅 GeoNames cities1000 一个数据集"
    )
    s["next_action"] = (
        "Phase 4：评估 ISpatialIndex L2（R*-tree/PostGIS 平面索引后端）；扩展公开真实数据集（如 OSM POI）"
        "对照；若 H3 版本/档位或 pitch 系数变更，复跑环形几何探针与公开基准（D16 revisit trigger）"
    )
    for ev in [
        "docs/s14-h3-fastpath-report.md",
        "modules/gis/src/spherical_index_h3.cpp",
        "tests/test_gis.cpp",
    ]:
        if ev not in s["evidence"]:
            s["evidence"].append(ev)
p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("updated ISpatialIndex")