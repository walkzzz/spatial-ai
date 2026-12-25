#!/usr/bin/env python3
import json
from pathlib import Path

path = Path("/mnt/d/forWorkbuddy/spatial-ai/docs/value-ledger.json")
data = json.loads(path.read_text(encoding="utf-8"))
data["sprint"] = "S15-RSTAR-L2-PUBLIC"
for seam in data["seams"]:
    if seam["seam"] != "ISpatialIndex":
        continue
    seam["level"] = "L2"
    seam["target"] = "L2（R*-tree / PostGIS 客户端）✅ S15 R*-tree"
    seam["level_rationale"] = (
        "libspatialindex 1.9.3 真库通过 /WX 与全部测试；S3 兼容 RTree/Auto 仍为点级 R*-tree（名称 rtree），"
        "S15 新增显式 L2 后端 RStarTree（名称 rstar）：以 RV_RSTAR 目录索引 1 坐标单位桶、桶内连续精确闭区间过滤，"
        "面向平面经纬度等大跨度坐标；公开 GeoNames cities1000（135,233 城市）上 parity=ok criterion=ok，"
        "1° 半径 13.33× / 2° bbox 17.17× / nearest 10.87×（构建 70.99 ms vs flat 1.58 ms，如实披露）；"
        "重复/负 id、空索引、clear 与闭区间契约与 Flat 一致；零依赖构建工厂显式 RStarTree 返回 nullptr、Auto 回退 flat；"
        "双语三级注释齐备。"
    )
    seam["criterion"] = (
        seam["criterion"]
        + "; S15 附加（预登记未下调）：公开 GeoNames cities1000（固定 commit+SHA-256）上显式 RStarTree 与 Flat "
        "逐项 parity=ok，1° 平面半径 P50 加速 ≥2×、2° bbox P50 加速 ≥5×，nearest 仅报告，构建耗时如实报告；"
        "零依赖 rstar_available=0 parity=ok criterion=ok 退出 0"
    )
    seam["measured"] = (
        seam["measured"]
        + "; S15 显式 RStarTree（1 坐标单位分桶 RV_RSTAR 目录 + 桶内精确过滤）公开全球平面基准"
        "（build/s15-rstar，cities=135233 accepted=135233 skipped=0 queries=100，parity=ok criterion=ok）："
        "build flat 1.58 ms / rstar 70.99 ms（44.9×）；radius1deg P50 flat 0.10387 ms / rstar 0.0077935 ms"
        "（13.33×；rstar P85 0.01154 / P95 0.01577；hits 252.56）；bbox2deg P50 flat 0.118874 ms / "
        "rstar 0.006923 ms（17.17×；rstar P85 0.01111 / P95 0.01317；hits 310.72）；nearest P50 flat "
        "0.098233 ms / rstar 0.0090405 ms（10.87×）；零依赖 rstar_available=0 parity=ok criterion=ok；"
        "legacy synthetic bench parity=ok"
    )
    seam["gap"] = (
        "PostGIS 客户端未接；RStarTree 固定 1 坐标单位分桶（平面经纬度度制适配，任意米制坐标退化为近点级目录）；"
        "构建 70.99 ms 高于 flat 1.58 ms（约 44.9×）；公开平面基准仍仅 GeoNames cities1000 一个数据集；"
        "兼容 RTree/Auto 仍为点级 R*-tree（未自动切换 RStarTree）"
    )
    seam["next_action"] = (
        "Phase 4：接 PostGIS 客户端或用 bulk-load/自适应分桶降低 RStarTree 构建耗时；扩展第二公开真实数据集"
        "（如 OSM POI）对照；若分桶粒度/容量或公开平面基准变更，复跑 bench_spatial_index_dataset（D17 revisit trigger）；"
        "若 H3 版本/档位或 pitch 系数变更，复跑环形几何探针与公开基准（D16 revisit trigger）"
    )
    additions = [
        "docs/s15-rstar-l2-report.md",
        "benchmarks/bench_spatial_index_dataset.cpp",
        "modules/gis/src/spatial_index_backends.cpp",
        "modules/gis/include/spatialai/gis/index.hpp",
    ]
    for item in additions:
        if item not in seam["evidence"]:
            seam["evidence"].append(item)
path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("updated ledger", data["sprint"])