#!/usr/bin/env python3
import json
from pathlib import Path

path = Path("/mnt/d/forWorkbuddy/spatial-ai/docs/value-ledger.json")
data = json.loads(path.read_text(encoding="utf-8"))
data["sprint"] = "S16-RSTAR-ADAPTIVE-BUILD"
data["updated"] = "2026-12-26"
for seam in data["seams"]:
    if seam["seam"] != "ISpatialIndex":
        continue
    seam["level"] = "L2"
    seam["target"] = "L2（R*-tree / PostGIS 客户端）✅ S15 R*-tree；S16 自适应分桶 + 延迟 build()"
    seam["level_rationale"] = (
        "libspatialindex 1.9.3 真库通过 /WX 与全部测试；S3 兼容 RTree/Auto 仍为点级 R*-tree（名称 rtree），"
        "S15 新增显式 L2 后端 RStarTree（名称 rstar）：RV_RSTAR 目录索引桶 + 桶内连续精确闭区间过滤；"
        "S16 改为延迟收集点集 + 按包围盒与目标桶数（ceil(n/32)）自适应计算桶边长 + 可选 build() 批式收尾，"
        "同一实现覆盖经纬度与米制/任意尺度坐标；公开 GeoNames cities1000（135,233 城市）degree 与 metric ×10,000 "
        "双套件 parity=ok criterion=ok，总构建 16.41/11.64 ms（≤50 ms），半径 14.00×/13.94×、bbox 16.14×/10.60×、"
        "nearest 12.20×/10.00×；重复/负 id、空索引、clear 与闭区间契约与 Flat 一致（并修复 Flat::nearest 负 id "
        "距离写回）；零依赖构建工厂显式 RStarTree 返回 nullptr、Auto 回退 flat；双语三级注释齐备。"
    )
    seam["criterion"] = (
        seam["criterion"]
        + "; S16 附加（预登记未下调）：同一公开 GeoNames cities1000 的 degree 与整体 ×10,000 metric 两套坐标/查询上，"
        "显式 RStarTree 与 Flat 逐项 parity=ok（半径/bbox 排序 ID 校验和，nearest 最小距离容差 1e-9 允许并列），"
        "两套半径 P50 加速 ≥2×、bbox P50 加速 ≥5×，RStarTree 总构建（insert+build()）≤50.0 ms；"
        "零依赖 rstar_available=0 parity=ok criterion=ok 退出 0；旧合成 bench_spatial_index 保持 parity=ok 且 Auto/RTree 仍为 rtree"
    )
    seam["measured"] = (
        seam["measured"]
        + "; S16 RStarTree 自适应分桶（延迟 points_ + 包围盒自适应 cell + RV_RSTAR 桶目录 + 可选 build()）公开基准"
        "（build/s16-rstar，cities=135233 accepted=135233 skipped=0 queries=100，degree parity=ok criterion=ok）："
        "build flat 1.316 ms / rstar 16.412 ms（insert 1.308 + finalize 15.104，12.47×）；radius1deg P50 "
        "0.1058615→0.007564 ms（14.00×；hits 252.56）；bbox2deg P50 0.1177965→0.0072995 ms（16.14×；hits 310.72）；"
        "nearest P50 0.1009275→0.0082755 ms（12.20×）；metric ×10,000 parity=ok criterion=ok：build rstar 11.641 ms"
        "（insert 1.279 + finalize 10.363）；radius1deg P50 0.1041435→0.00747 ms（13.94×）；bbox2deg P50 "
        "0.1191215→0.01124 ms（10.60×）；nearest P50 0.1030245→0.0102995 ms（10.00×）；两套命中均值一致"
        "（252.56 / 310.72）；零依赖 rstar_available=0 parity=ok criterion=ok；legacy synthetic bench parity=ok"
    )
    seam["gap"] = (
        "PostGIS 客户端未接；公开平面基准仍仅 GeoNames cities1000 一个真实数据集（metric ×10,000 套件是同一数据缩放，"
        "不冒充第二数据集）；兼容 RTree/Auto 仍为点级 R*-tree（不自动切换 RStarTree）；未引入 libspatialindex "
        "createAndBulkLoadNewRTree 外部流式 bulk-load（当前为应用侧延迟收集 + 桶目录批量构建）；"
        "RStarTree 构建约 11.64–16.41 ms 仍高于 Flat 约 1.32–1.86 ms（约 6–12×）"
    )
    seam["next_action"] = (
        "Phase 4：接 PostGIS 客户端或扩展第二公开真实数据集（如 OSM POI）对照；评估 libspatialindex 外部 "
        "bulk-load 接口；若分桶目标/容量或公开平面基准变更，复跑 bench_spatial_index_dataset（D17/D18 revisit trigger）；"
        "若 H3 版本/档位或 pitch 系数变更，复跑环形几何探针与公开基准（D16 revisit trigger）"
    )
    additions = [
        "docs/s16-rstar-adaptive-report.md",
        "docs/design-development-process-overview.md",
        "modules/gis/src/index.cpp",
    ]
    for item in additions:
        if item not in seam["evidence"]:
            seam["evidence"].append(item)
path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("updated ledger", data["sprint"])