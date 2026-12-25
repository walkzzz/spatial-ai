import json
from pathlib import Path


def patch(path, pairs):
    p = Path(path)
    text = p.read_text(encoding="utf-8")
    for old, new in pairs:
        c = text.count(old)
        if c != 1:
            raise SystemExit(f"{path}: expected 1 match, got {c}: {old[:90]!r}")
        text = text.replace(old, new, 1)
    p.write_text(text, encoding="utf-8")
    print("patched", path)


patch(
    "docs/s14-h3-fastpath-report.md",
    [
        (
            "| 10 km 半径（6.54） | 5.4318 / 6.0110 / 6.2644 | 0.01425 / 0.02032 / 0.02800 | **0.00917 / 0.01169 / 0.01590** | **592.1×** |\n"
            "| 100 km 半径（264.52） | 5.4168 / 6.0399 / 6.6430 | 0.06455 / 0.16037 / 0.22149 | **0.17488 / 0.24606 / 0.28504** | **31.0×** |\n"
            "| 1000 km 半径（11053.18） | 5.6162 / 6.3041 / 7.1567 | 0.9830 / 4.6800 / 5.6715 | **0.42989 / 1.24078 / 1.71299** | **13.1×** |\n"
            "| 2° 包围盒（305.47） | 0.1215 / 0.1696 / 0.1908 | 0.04746 / 0.12839 / 0.15769 | **0.02024 / 0.04291 / 0.04779** | **6.0×** |\n"
            "| nearest（1） | 5.5006 / 6.0624 / 6.3881 | 4.7719 / 5.3841 / 6.0008 | **0.03386 / 0.06228 / 0.15689** | **162.4×** |\n"
            "| 构建 135,233 点 | 0.62 ms | 47.88 ms | **215.49 ms** | —（≤500.6 ms 判据通过） |",
            "| 10 km 半径（6.54） | 5.4792 / 5.9864 / 6.4761 | 0.01362 / 0.01956 / 0.02514 | **0.00942 / 0.01237 / 0.01636** | **581.8×** |\n"
            "| 100 km 半径（264.52） | 5.4691 / 5.9761 / 6.2668 | 0.05974 / 0.15781 / 0.19862 | **0.19498 / 0.28096 / 0.36657** | **28.0×** |\n"
            "| 1000 km 半径（11053.18） | 5.5368 / 6.0505 / 6.3751 | 0.92265 / 4.9239 / 6.3726 | **0.50127 / 1.71253 / 2.05038** | **11.0×** |\n"
            "| 2° 包围盒（305.47） | 0.12753 / 0.17993 / 0.19766 | 0.05303 / 0.13931 / 0.18244 | **0.03018 / 0.06140 / 0.08179** | **4.2×** |\n"
            "| nearest（1） | 5.6393 / 6.1707 / 6.7486 | 4.5835 / 5.2053 / 5.4482 | **0.04112 / 0.09353 / 0.17457** | **137.2×** |\n"
            "| 构建 135,233 点 | 1.06 ms | 47.03 ms | **238.11 ms** | —（≤500.6 ms 判据通过） |",
        ),
        (
            "- `h3_available=1 parity=ok criterion=ok`，H3 构建 `215.49 ms`（S12 基线 `166.86 ms` 的 1.29×，\n"
            "  低于 3× 上限 `500.6 ms`）。\n"
            "- 与 S12 基线对比：H3 半径 10/100/1000 km P50 从约 16.6–18.1 ms 降到 0.009/0.175/0.430 ms；\n"
            "  bbox 从 163 µs 降到 20.2 µs；nearest 从 5.85 ms 降到 0.034 ms。geohash 路径未被修改，\n"
            "  仍保持与暴力参考逐项 parity，作为参照留在表中。",
            "- `h3_available=1 parity=ok criterion=ok`，H3 构建 `238.11 ms`（S12 基线 `166.86 ms` 的 1.43×，\n"
            "  低于 3× 上限 `500.6 ms`）。\n"
            "- 与 S12 基线对比：H3 半径 10/100/1000 km P50 从约 16.6–18.1 ms 降到 0.009/0.195/0.501 ms；\n"
            "  bbox 从 163 µs 降到 30.2 µs；nearest 从 5.85 ms 降到 0.041 ms。geohash 路径未被修改，\n"
            "  仍保持与暴力参考逐项 parity，作为参照留在表中。",
        ),
        (
            "- 开发期 H3-only 迭代（`.csiv/s14/evidence/global-index-bench-h3.log`）在 1.3 倍 pitch 系数下\n"
            "  重复得到 1000 km 加速 `11.81×`，与双后端构建 `13.06×` 方向一致；最终以双后端日志为准。",
            "- 开发期 H3-only 迭代（`.csiv/s14/evidence/global-index-bench-h3.log`）与双后端重复运行显示\n"
            "  1000 km 加速 `11.0–13.1×`、2° bbox `4.2–6.0×`、H3 构建 `215–270 ms`，方向一致且均满足预登记判据；\n"
            "  正式数字以最终双后端日志 `dual-global-index.log` 为准。",
        ),
    ],
)

patch(
    "docs/environment-matrix.md",
    [
        (
            "| 公开基准（`build/s14`，H3=ON） | `cities=135233 accepted=135233 skipped=0 queries=100`；`h3_available=1 parity=ok criterion=ok`；H3 构建 **215.49 ms**（geohash 47.88 ms）；10 km H3 P50 **9.17 µs**（P85 11.69 / P95 15.90；暴力 5.4318 ms，**592.1×**）；100 km **174.88 µs**（P85 246.06 / P95 285.04；暴力 5.4168 ms，**31.0×**）；1000 km **429.89 µs**（P85 1240.78 / P95 1712.99；暴力 5.6162 ms，**13.1×**）；2° bbox **20.24 µs**（暴力 0.1215 ms，**6.0×**）；nearest **33.86 µs**（暴力 5.5006 ms，**162.4×**）；geohash 10 km 14.25 µs / 100 km 64.55 µs / 1000 km 983.0 µs / bbox 47.46 µs / nearest 4.77 ms |",
            "| 公开基准（`build/s14`，H3=ON） | `cities=135233 accepted=135233 skipped=0 queries=100`；`h3_available=1 parity=ok criterion=ok`；H3 构建 **238.11 ms**（geohash 47.03 ms）；10 km H3 P50 **9.42 µs**（P85 12.37 / P95 16.36；暴力 5.4792 ms，**581.8×**）；100 km **194.98 µs**（P85 280.96 / P95 366.57；暴力 5.4691 ms，**28.0×**）；1000 km **501.27 µs**（P85 1712.53 / P95 2050.38；暴力 5.5368 ms，**11.0×**）；2° bbox **30.18 µs**（暴力 0.12753 ms，**4.2×**）；nearest **41.12 µs**（暴力 5.6393 ms，**137.2×**）；geohash 10 km 13.62 µs / 100 km 59.74 µs / 1000 km 922.65 µs / bbox 53.03 µs / nearest 4.58 ms |",
        ),
    ],
)

patch(
    "docs/decisions.md",
    [
        (
            "- **Consequences**: 公开基准 `cities=135233 queries=100 parity=ok criterion=ok`：H3 构建 **215.49 ms**\n"
            "  （1.29× S12 基线，满足 ≤3×）；10 km P50 **9.2 µs**（592.1× 暴力）、100 km **174.9 µs**（31.0×）、\n"
            "  1000 km **429.9 µs**（13.1×）、2° bbox **20.2 µs**（6.0×）、nearest **33.9 µs**（162.4×）；",
            "- **Consequences**: 公开基准 `cities=135233 queries=100 parity=ok criterion=ok`：H3 构建 **238.11 ms**\n"
            "  （1.43× S12 基线，满足 ≤3×）；10 km P50 **9.4 µs**（581.8× 暴力）、100 km **195.0 µs**（28.0×）、\n"
            "  1000 km **501.3 µs**（11.0×）、2° bbox **30.2 µs**（4.2×）、nearest **41.1 µs**（137.2×）；",
        ),
    ],
)

patch(
    "docs/sprints.md",
    [
        (
            "  H3 构建 215.49 ms（≤500.6 ms）、10/100/1000 km P50 9.17/174.88/429.89 µs（加速 592.1×/31.0×/13.1×）、\n"
            "  2° bbox 20.24 µs（6.0×）、nearest 33.86 µs（162.4×）✅；零依赖 H3=OFF `h3_available=0 parity=ok criterion=ok` ✅；",
            "  H3 构建 238.11 ms（≤500.6 ms）、10/100/1000 km P50 9.42/194.98/501.27 µs（加速 581.8×/28.0×/11.0×）、\n"
            "  2° bbox 30.18 µs（4.2×）、nearest 41.12 µs（137.2×）✅；零依赖 H3=OFF `h3_available=0 parity=ok criterion=ok` ✅；",
        ),
        (
            "- **结果摘要**：公开 GeoNames cities1000 100 查询下 H3 半径 10/100/1000 km P50 从 S12 的约 16.6–18.1 ms\n"
            "  降至 9.17 µs / 174.88 µs / 429.89 µs；bbox 从 163 µs 降至 20.24 µs；nearest 从 5.85 ms 降至 33.86 µs；\n"
            "  geohash 路径不改且逐项 parity；H3 构建 215.49 ms（S12 基线 166.86 ms 的 1.29×）。",
            "- **结果摘要**：公开 GeoNames cities1000 100 查询下 H3 半径 10/100/1000 km P50 从 S12 的约 16.6–18.1 ms\n"
            "  降至 9.42 µs / 194.98 µs / 501.27 µs；bbox 从 163 µs 降至 30.18 µs；nearest 从 5.85 ms 降至 41.12 µs；\n"
            "  geohash 路径不改且逐项 parity；H3 构建 238.11 ms（S12 基线 166.86 ms 的 1.43×）。",
        ),
    ],
)

patch(
    "docs/roadmap.md",
    [
        (
            "H3 构建 215.49 ms（S12 基线 1.29×），10/100/1000 km 半径 P50 9.17/174.88/429.89 µs（对暴力 592.1×/31.0×/13.1×）、2° bbox 20.24 µs（6.0×）、nearest 33.86 µs（162.4×）",
            "H3 构建 238.11 ms（S12 基线 1.43×），10/100/1000 km 半径 P50 9.42/194.98/501.27 µs（对暴力 581.8×/28.0×/11.0×）、2° bbox 30.18 µs（4.2×）、nearest 41.12 µs（137.2×）",
        ),
        (
            "D16：公开全球基准 H3 加速 6–592×、构建 215.49 ms；`ISpatialIndex` 仍 L1",
            "D16：公开全球基准 H3 加速 4.2–582×、构建 238.11 ms；`ISpatialIndex` 仍 L1",
        ),
    ],
)

patch(
    "docs/README.zh-CN.md",
    [
        (
            "10/100/1000 km P50 加速 592×/31×/13×、bbox 6.0×、nearest 162×，H3 构建 215 ms",
            "10/100/1000 km P50 加速 582×/28×/11×、bbox 4.2×、nearest 137×，H3 构建 238 ms",
        ),
        (
            "S14 H3 多分辨率半径 + 纬度带剪枝快速路径公开基准加速 6–592×、parity=ok",
            "S14 H3 多分辨率半径 + 纬度带剪枝快速路径公开基准加速 4.2–582×、parity=ok",
        ),
    ],
)

patch(
    "README.md",
    [
        (
            "P50 speedups 592x/31x/13x for 10/100/1000 km, bbox 6.0x, nearest 162x; H3 build 215 ms",
            "P50 speedups 582x/28x/11x for 10/100/1000 km, bbox 4.2x, nearest 137x; H3 build 238 ms",
        ),
    ],
)

patch(
    "CHANGELOG.md",
    [
        (
            "  H3 build 215.49 ms, P50 9.17/174.88/429.89 us for 10/100/1000 km (592.1x/31.0x/13.1x vs brute),\n"
            "  bbox 20.24 us (6.0x), nearest 33.86 us (162.4x); geohash unchanged and parity=ok; zero-dependency",
            "  H3 build 238.11 ms, P50 9.42/194.98/501.27 us for 10/100/1000 km (581.8x/28.0x/11.0x vs brute),\n"
            "  bbox 30.18 us (4.2x), nearest 41.12 us (137.2x); geohash unchanged and parity=ok; zero-dependency",
        ),
    ],
)

# Value ledger: rewrite S14 measured suffix and gap.
p = Path("docs/value-ledger.json")
d = json.loads(p.read_text(encoding="utf-8"))
for s in d["seams"]:
    if s["seam"] != "ISpatialIndex":
        continue
    base = s["measured"].split("；S14 H3 多分辨率")[0]
    s["measured"] = (
        base
        + "；S14 H3 多分辨率 + 0.25° 纬度带快速路径公开全球基准（build/s14，cities=135233 queries=100，"
        "parity=ok criterion=ok）：H3 构建 238.11 ms（S12 166.86 ms 的 1.43×，≤3× 判据）；10 km P50 "
        "9.42 µs（P85 12.37 / P95 16.36，暴力 5.4792 ms，581.8×）；100 km P50 194.98 µs（P85 280.96 / "
        "P95 366.57，暴力 5.4691 ms，28.0×）；1000 km P50 501.27 µs（P85 1712.53 / P95 2050.38，"
        "暴力 5.5368 ms，11.0×）；2° bbox P50 30.18 µs（暴力 0.12753 ms，4.2×）；nearest P50 41.12 µs "
        "（暴力 5.6393 ms，137.2×）；geohash 路径不改（10 km 13.6 µs、100 km 59.7 µs、1000 km 922.7 µs、"
        "bbox 53.0 µs、nearest 4.58 ms）且与暴力参考逐项 parity；零依赖 H3=OFF h3_available=0 "
        "parity=ok criterion=ok"
    )
    s["gap"] = (
        "平面接缝未达 L2（缺 R*-tree/PostGIS 真实后端）；H3 加速依赖 libh3 与 {9,6,3,0} 四档多分辨率"
        "（1.3× 平均边长 +2 环，k≤40），构建 238.11 ms 高于 geohash 47.03 ms（约 5.1×）；"
        "H3 未编译时退回 geohash/flat 参考；公开基准仍仅 GeoNames cities1000 一个数据集"
    )
p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("patched docs/value-ledger.json")