from pathlib import Path


def patch(path, pairs):
    p = Path(path)
    text = p.read_text(encoding="utf-8")
    for old, new in pairs:
        count = text.count(old)
        if count != 1:
            raise SystemExit(f"{path}: expected 1 match, got {count}: {old[:80]!r}")
        text = text.replace(old, new, 1)
    p.write_text(text, encoding="utf-8")
    print("patched", path)


patch(
    "docs/roadmap.md",
    [
        (
            "## 1. 现状基线（Baseline，2026-12-25 S13 复核）",
            "## 1. 现状基线（Baseline，2026-12-25 S14 复核）",
        ),
        (
            "| 测试 | **133 项**用例全绿（双后端 133 = 零依赖 122 + 5 项 GTSAM IMU 守卫 + 6 项 S13 ISAM2 条件用例；零依赖构建 122 项 = 118 既有 + 4 项 S12 GeoNames 解析/加载用例），`/WX` 通过；全仓 clang-format 零违规；主 CI 稳定全绿（S8 审计时最近 15 次成功 run P50 75 s / P85 89 s / P95 93 s；S13 收口见 `.csiv/s13/evidence/`） | `tests/`，CI，`.csiv/s13/evidence/dual-tests.log` |",
            "| 测试 | **134 项**用例全绿（双后端 134 = 零依赖 123 + 5 项 GTSAM IMU 守卫 + 6 项 S13 ISAM2 条件用例；零依赖构建 123 项 = 118 既有 + 4 项 S12 GeoNames 解析/加载用例 + 1 项 S14 H3 条件用例），`/WX` 通过；全仓 clang-format 零违规；主 CI 稳定全绿（S8 审计时最近 15 次成功 run P50 75 s / P85 89 s / P95 93 s；S14 收口见 `.csiv/s14/evidence/`） | `tests/`，CI，`.csiv/s14/evidence/dual-tests.log` |",
        ),
        (
            "| 依赖接线 | Ceres/GTSAM/libspatialindex/H3 真库均在 WSL 跑通；S1–S13 见 sprints 记录；GTSAM IMU 因子图后端与 ISAM2 增量后端（`SPATIALAI_USE_GTSAM`）已接入；S12 公开 GeoNames 全球基准与 S13 ISAM2 流式基准默认零依赖、H3 可选 | `docs/environment-matrix.md` §8–§17、`docs/sprints.md` S1–S13 |",
            "| 依赖接线 | Ceres/GTSAM/libspatialindex/H3 真库均在 WSL 跑通；S1–S14 见 sprints 记录；GTSAM IMU 因子图后端与 ISAM2 增量后端（`SPATIALAI_USE_GTSAM`）已接入；S12 公开 GeoNames 全球基准、S13 ISAM2 流式基准与 S14 H3 快速路径默认零依赖、H3 可选 | `docs/environment-matrix.md` §8–§18、`docs/sprints.md` S1–S14 |",
        ),
        (
            "| 慢环 | 价值判据 D4–D9 逐接缝登记（登记率 5/5）；**价值兑现率 60%（3/5）、接缝覆盖率 60%（3/5）、达 L2+ 为 1/5**（`NavigationPolicy` 于 S11 升 L1，`PoseGraphSolver` 于 S10 升 L2、S13 升 **L3**；S12 补 G5 公开全球基准证据，`ISpatialIndex` 维持 L1，见 [value-dashboard.md](value-dashboard.md)） | `docs/value-ledger.json`、`docs/s13-isam2-incremental-report.md` |",
            "| 慢环 | 价值判据 D4–D9 逐接缝登记（登记率 5/5）；**价值兑现率 60%（3/5）、接缝覆盖率 60%（3/5）、达 L2+ 为 1/5**（`NavigationPolicy` 于 S11 升 L1，`PoseGraphSolver` 于 S10 升 L2、S13 升 **L3**；S12 补 G5 公开全球基准证据，S14 落地 H3 快速路径但 `ISpatialIndex` 维持 L1，见 [value-dashboard.md](value-dashboard.md)） | `docs/value-ledger.json`、`docs/s14-h3-fastpath-report.md` |",
        ),
        (
            "`PoseGraphSolver` 升 **L3**（保留 D4 L1/L2 判据），接缝等级 **3/5 ≥L1、1/5 ≥L2/L3**；Phase 3 仍因 G1/G2/G3 后半未满足而保留。\n\n## 5. 慢环门禁",
            "`PoseGraphSolver` 升 **L3**（保留 D4 L1/L2 判据），接缝等级 **3/5 ≥L1、1/5 ≥L2/L3**；Phase 3 仍因 G1/G2/G3 后半未满足而保留。\n"
            "- **S14 进度（2026-12-25，[s14-h3-fastpath-report.md](s14-h3-fastpath-report.md)）**：D9/D14 revisit trigger 兑现——H3 后端加入 `{9,6,3,0}` 多分辨率半径（`gridDisk` 候选 + 向量点积预筛 + 大圆精确过滤）与 0.25° 纬度带剪枝（bbox/nearest）；公开 GeoNames cities1000（135,233 城市、100 查询）上 `parity=ok criterion=ok`，H3 构建 215.49 ms（S12 基线 1.29×），10/100/1000 km 半径 P50 9.17/174.88/429.89 µs（对暴力 592.1×/31.0×/13.1×）、2° bbox 20.24 µs（6.0×）、nearest 33.86 µs（162.4×）；`ISpatialIndex` 维持 **L1**（无 R*-tree/PostGIS 真后端），Phase 3 仍因 G1/G2/G3 后半未满足而保留。\n\n## 5. 慢环门禁",
        ),
        (
            "| `ISpatialIndex` | 暴力遍历 | R-tree | R*-tree / PostGIS 客户端 | H3 球面索引 |",
            "| `ISpatialIndex` | 暴力遍历 | R-tree（S3；H3 球面后端 S7，S14 快速路径） | R*-tree / PostGIS 客户端 | H3 球面索引 |",
        ),
        (
            "**当前判级（S13）：双环成熟度 L3；接缝能力 3/5 ≥L1、1/5 ≥L2/L3（`NavigationPolicy` L1、`PoseGraphSolver` L3、`ISpatialIndex` L1；Phase 3 未退出；G5 公开全球基准已闭环，ISAM2 增量平滑已由 S13 闭环）。**",
            "**当前判级（S14）：双环成熟度 L3；接缝能力 3/5 ≥L1、1/5 ≥L2/L3（`NavigationPolicy` L1、`PoseGraphSolver` L3、`ISpatialIndex` L1；Phase 3 未退出；G5 公开全球基准已由 S12 闭环，ISAM2 增量平滑由 S13 闭环，H3 多分辨率/纬度带快速路径由 S14 落地但 `ISpatialIndex` 仍为 L1）。**",
        ),
        (
            "| 能力补齐缺口 G1–G5 | 保留活跃（Phase 4） | 2026-12-25 | Phase 3 未退出：G1 `RadianceField` 真实后端、G2 `Generator` 后端、G3 后半真实 VLA 策略（S11 已闭环语言 token 规则策略 L1）；**G5 全球索引基准已由 S12 闭环**（GeoNames cities1000 135,233 城市公开基准，parity=ok，2026-12-25）；G4 GTSAM IMU 已由 S10 闭环（公开数据集对照 S9 + IMU 因子图 S10，2026-12-25）；**PoseGraphSolver L3 增量平滑 ISAM2 已由 S13 闭环**（parking-garage.g2o 流式基准累计加速 7.50×，parity=ok，2026-12-25） |",
            "| 能力补齐缺口 G1–G5 | 保留活跃（Phase 4） | 2026-12-25 | Phase 3 未退出：G1 `RadianceField` 真实后端、G2 `Generator` 后端、G3 后半真实 VLA 策略（S11 已闭环语言 token 规则策略 L1）；**G5 全球索引基准已由 S12 闭环**（GeoNames cities1000 135,233 城市公开基准，parity=ok，2026-12-25）；G4 GTSAM IMU 已由 S10 闭环（公开数据集对照 S9 + IMU 因子图 S10，2026-12-25）；**PoseGraphSolver L3 增量平滑 ISAM2 已由 S13 闭环**（parking-garage.g2o 流式基准累计加速 7.50×，parity=ok，2026-12-25）；**H3 多分辨率/纬度带快速路径已由 S14 落地**（D16：公开全球基准 H3 加速 6–592×、构建 215.49 ms；`ISpatialIndex` 仍 L1） |",
        ),
    ],
)

patch(
    "docs/testing-system.md",
    [
        (
            "| 单元层 | 每个模块的纯逻辑与错误分支 | `tests/test_*.cpp`（133 项；零依赖构建 122 项，11 项为 GTSAM 条件用例 = 5 IMU + 6 ISAM2） | 全部通过，新增公开 API 必须有对应用例 |",
            "| 单元层 | 每个模块的纯逻辑与错误分支 | `tests/test_*.cpp`（134 项；零依赖构建 123 项，12 项为条件用例 = 5 GTSAM IMU + 6 GTSAM ISAM2 + 1 H3 多分辨率用例，H3 用例在零依赖构建条件体为空但计数保留） | 全部通过，新增公开 API 必须有对应用例 |",
        ),
        (
            "| 2 分层经济 | 133 项单测（零依赖 122）构成塔基，`demo` 只做单一端到端主链路；避免倒金字塔 |",
            "| 2 分层经济 | 134 项单测（零依赖 123）构成塔基，`demo` 只做单一端到端主链路；避免倒金字塔 |",
        ),
        (
            "| 结构倒挂 | E2E 脆弱、单测稀少 | 维持 133 项单测（零依赖 122）塔基，`demo` 只保留主链路 |",
            "| 结构倒挂 | E2E 脆弱、单测稀少 | 维持 134 项单测（零依赖 123）塔基，`demo` 只保留主链路 |",
        ),
        (
            "| M3+ | 阻断态门禁启用（p/H 两门），豁免台账可审计 | **当前位置（S13，2026-12-25）**：133 项测试（双后端；零依赖 122 项 = 118 既有 + 4 项 S12 GeoNames 解析/加载用例，GTSAM 条件用例 +11 = 5 IMU + 6 ISAM2）、`enforce=true` 分级阻断、`gate_exemptions.json` |",
            "| M3+ | 阻断态门禁启用（p/H 两门），豁免台账可审计 | **当前位置（S14，2026-12-25）**：134 项测试（双后端；零依赖 123 项 = 118 既有 + 4 项 S12 GeoNames 用例 + 1 项 S14 H3 条件用例，GTSAM 条件用例 +11 = 5 IMU + 6 ISAM2）、`enforce=true` 分级阻断、`gate_exemptions.json` |",
        ),
    ],
)

patch(
    "docs/sprints.md",
    [
        (
            "## 5. 回溯案例对照（来自理论第 12 章）",
            "### S14 — H3 球面索引多分辨率快速路径与公开全球基准升级（`ISpatialIndex` 维持 L1）✅ 收口\n"
            "- **目标**：兑现 D9/D14 revisit trigger——优化 H3 后端大半径查询/bbox/最近邻，并在公开 GeoNames\n"
            "  cities1000 上以预登记加速判据证明收益；不改公开 API、不新增依赖、不虚升 `ISpatialIndex` L2。\n"
            "- **DoR**：S13 收口（基线 `4c448c4`，零依赖 122/122、双后端 133/133、CI 连续全绿）；CSIV 1.26.1\n"
            "  私有副本同步（`status=upgraded`）+ doctor PASS + 成熟度 M1/gate_fit=有效；H3 4.1.0 本地前缀\n"
            "  `/home/dev/h3-local/usr` 与公开数据 SHA-256 校验通过。\n"
            "- **任务**：T1 RED（扩展基准判据，`.csiv/s14/red.sh` 恢复 HEAD 旧 H3 源码重跑：旧加速比 0.337/0.335/0.335、\n"
            "  bbox 0.944、nearest 1.022，`criterion=fail` 退出 1）✅；H3 实现多分辨率 `{9,6,3,0}` 半径 +\n"
            "  `gridDisk` 候选排序去重 + 向量点积预筛 + 大圆精确过滤，k=`ceil(radius/(1.3·edge))+2`（环形几何探针\n"
            "  验证安全余量）✅；bbox/nearest 0.25°（720 带）纬度带剪枝 + 精确谓词/大圆下界与最小 id tie-break ✅；\n"
            "  新增 `h3_multilevel_large_radius_and_nearest_parity`（1200 Fibonacci 全球点 + 12 边界点，10/100/1000/3000 km\n"
            "  与跨日界线/极区/并列）✅；`bench_spherical_index_dataset` 输出五个 H3 加速比与预登记 criterion ✅；\n"
            "  报告 [s14-h3-fastpath-report.md](s14-h3-fastpath-report.md) + D16 ✅。\n"
            "- **DoD**：零依赖 123/123 ✅、双后端 + H3 134/134 ✅、GTSAM-only 134/134 ✅、ASan 123/123 ✅、\n"
            "  Clang 18 123/123 ✅、`/WX` 零告警 ✅；公开基准 `cities=135233 queries=100 parity=ok criterion=ok`：\n"
            "  H3 构建 215.49 ms（≤500.6 ms）、10/100/1000 km P50 9.17/174.88/429.89 µs（加速 592.1×/31.0×/13.1×）、\n"
            "  2° bbox 20.24 µs（6.0×）、nearest 33.86 µs（162.4×）✅；零依赖 H3=OFF `h3_available=0 parity=ok criterion=ok` ✅；\n"
            "  全仓格式 0、`H=1.0 verdict=pass`、价值看板 `ISpatialIndex=L1`、`l1_plus=3 l2_plus=1`、\n"
            "  `value_realization_rate=0.60` ✅。\n"
            "- **结果摘要**：公开 GeoNames cities1000 100 查询下 H3 半径 10/100/1000 km P50 从 S12 的约 16.6–18.1 ms\n"
            "  降至 9.17 µs / 174.88 µs / 429.89 µs；bbox 从 163 µs 降至 20.24 µs；nearest 从 5.85 ms 降至 33.86 µs；\n"
            "  geohash 路径不改且逐项 parity；H3 构建 215.49 ms（S12 基线 166.86 ms 的 1.29×）。\n"
            "- **Θ 修订**：确立 H3 四档多分辨率 + 0.25° 纬度带剪枝、1.3× pitch +2 环安全口径、预登记加速判据与\n"
            "  `ISpatialIndex` 维持 L1 约束（[decisions.md](decisions.md) D16）；记录 7 项过程问题（2 major + 5 minor）\n"
            "  并全部关闭。\n\n"
            "## 5. 回溯案例对照（来自理论第 12 章）",
        ),
    ],
)

patch(
    "docs/environment-matrix.md",
    [
        (
            "> 注：S13 结束后双后端测试总数为 133 项、默认零依赖构建为 122 项（S12 的 127/122 及更早计数为当时历史记录）。",
            "> 注：S13 结束后双后端测试总数为 133 项、默认零依赖构建为 122 项（S12 的 127/122 及更早计数为当时历史记录）。\n\n"
            "## 18. S14 实测结果：H3 多分辨率与纬度带剪枝公开全球基准（2026-12-25）\n"
            "- 环境：WSL2 Ubuntu 24.04（g++ 13.3.0、CMake 3.28.3、Ninja）；Ceres 2.2.0、GTSAM 4.2.0、Eigen 3.4.0；Clang 18.1.3；H3 `/home/dev/h3-local/usr`。\n"
            "- 构建配置：`build/s14`（Ceres+GTSAM+H3+bench，`/WX`）；`build/s14-gtsam`（GTSAM-only，BENCHMARKS=ON）；`build/s14-zero-bench`（零依赖+BENCHMARKS=ON）；`build/s14-clang`（Clang 18，零依赖+BENCHMARKS=ON）；`asan` preset；`build/s14-h3`（H3-only 开发迭代）。\n"
            "- 公开数据：`scripts/fetch_geonames_global.sh --verify-only`（cities1000.txt 135,233 城市，固定 SHA-256 `2da58594…`，不入库）。\n"
            "- 基准口径：`bench_spherical_index_dataset benchmarks/data/cities1000.txt 100`；H3 可用时预登记判据为 `parity=ok` 且 10/100/1000 km 半径 P50 加速各 ≥5×、2° bbox ≥3×、nearest ≥5×，H3 构建 ≤500.6 ms（3× S12 基线）。\n\n"
            "| 检查 | 实测 |\n"
            "|---|---|\n"
            "| 零依赖构建（`ci` preset） | `/WX` 通过；**123/123**（122 既有 + 1 项 S14 H3 条件用例计数）；`H=1.0`、`mode=enforce`、`verdict=pass`；全仓格式 0 |\n"
            "| 零依赖 ASan（`asan` preset） | 通过；**123/123**，无 ASan/泄漏报错 |\n"
            "| 双后端 + H3 构建（`build/s14`） | 通过；**134/134**（123 零依赖 + 5 S10 IMU + 6 S13 ISAM2）；`SPATIALAI_HAS_H3=ON` |\n"
            "| GTSAM-only（`build/s14-gtsam`） | 通过；**134/134** |\n"
            "| Clang 18 零依赖（`build/s14-clang`） | 通过；**123/123** |\n"
            "| 零依赖基准（`build/s14-zero-bench`） | `cities=135233 queries=100 h3_available=0 parity=ok criterion=ok`，退出 0 |\n"
            "| 公开基准（`build/s14`，H3=ON） | `cities=135233 accepted=135233 skipped=0 queries=100`；`h3_available=1 parity=ok criterion=ok`；H3 构建 **215.49 ms**（geohash 47.88 ms）；10 km H3 P50 **9.17 µs**（P85 11.69 / P95 15.90；暴力 5.4318 ms，**592.1×**）；100 km **174.88 µs**（P85 246.06 / P95 285.04；暴力 5.4168 ms，**31.0×**）；1000 km **429.89 µs**（P85 1240.78 / P95 1712.99；暴力 5.6162 ms，**13.1×**）；2° bbox **20.24 µs**（暴力 0.1215 ms，**6.0×**）；nearest **33.86 µs**（暴力 5.5006 ms，**162.4×**）；geohash 10 km 14.25 µs / 100 km 64.55 µs / 1000 km 983.0 µs / bbox 47.46 µs / nearest 4.77 ms |\n"
            "| 价值看板 | `ISpatialIndex=L1`；`seams=5 l1_plus=3 l2_plus=1 seam_coverage=0.60 value_realization_rate=0.60 criterion_registration_rate=1.00`，`--check` rc=0 |\n"
            "| 复现命令 | `bash scripts/fetch_geonames_global.sh --verify-only && ./build/s14/benchmarks/bench_spherical_index_dataset benchmarks/data/cities1000.txt 100` |\n\n"
            "**结论与边界**：S14 将 H3 后端从固定 res 9（>40 环回退全表）升级为 `{9,6,3,0}` 多分辨率半径 + 0.25° 纬度带剪枝（D16），公开全球基准 `parity=ok criterion=ok`，五档查询均显著快于暴力参考且 H3 构建满足 ≤3× 基线；`ISpatialIndex` 维持 **L1**（L2 仍要求 R*-tree/PostGIS），限制为四档格网/1.3× pitch 经验安全系数与单一公开数据集（见 [s14-h3-fastpath-report.md](s14-h3-fastpath-report.md)）。\n\n"
            "> 注：S14 结束后双后端测试总数为 134 项、默认零依赖构建为 123 项（S12 的 127/122、S13 的 133/122 及更早计数为当时历史记录）。",
        ),
    ],
)

patch(
    "README.md",
    [
        (
            "- [S13 ISAM2 incremental report](docs/s13-isam2-incremental-report.md) — explicit GTSAM ISAM2 incremental smoothing backend and public g2o streaming benchmark (parking-garage: final relative error 3.04e-9, P50 speedup 15.39x, cumulative 7.50x; `PoseGraphSolver` L3)\n",
            "- [S13 ISAM2 incremental report](docs/s13-isam2-incremental-report.md) — explicit GTSAM ISAM2 incremental smoothing backend and public g2o streaming benchmark (parking-garage: final relative error 3.04e-9, P50 speedup 15.39x, cumulative 7.50x; `PoseGraphSolver` L3)\n"
            "- [S14 H3 fast-path report](docs/s14-h3-fastpath-report.md) — H3 multi-resolution radius (`{9,6,3,0}`) and 0.25-degree latitude-band pruning for radius/bbox/nearest on the 135,233-city GeoNames benchmark (parity=ok criterion=ok; P50 speedups 592x/31x/13x for 10/100/1000 km, bbox 6.0x, nearest 162x; H3 build 215 ms; `ISpatialIndex` L1)\n",
        ),
    ],
)

patch(
    "docs/README.zh-CN.md",
    [
        (
            "ctest --test-dir build --output-on-failure   # 默认零依赖构建 122 个单元测试",
            "ctest --test-dir build --output-on-failure   # 默认零依赖构建 123 个单元测试",
        ),
        (
            "[s13-isam2-incremental-report.md](s13-isam2-incremental-report.md)（S13：GTSAM ISAM2 增量平滑后端、流式公开 g2o 基准；parking-garage.g2o 上终值相对差 3.04×10⁻⁹、P50 加速 15.39×、累计加速 7.50×，`PoseGraphSolver` 升 L3）。",
            "[s13-isam2-incremental-report.md](s13-isam2-incremental-report.md)（S13：GTSAM ISAM2 增量平滑后端、流式公开 g2o 基准；parking-garage.g2o 上终值相对差 3.04×10⁻⁹、P50 加速 15.39×、累计加速 7.50×，`PoseGraphSolver` 升 L3）、\n"
            "[s14-h3-fastpath-report.md](s14-h3-fastpath-report.md)（S14：H3 多分辨率 `{9,6,3,0}` 半径与 0.25° 纬度带剪枝；GeoNames 135,233 城市公开基准 parity=ok criterion=ok，10/100/1000 km P50 加速 592×/31×/13×、bbox 6.0×、nearest 162×，H3 构建 215 ms；`ISpatialIndex` 维持 L1）。",
        ),
        (
            "S12 公开 GeoNames 135,233 城市基准 parity=ok（见 [s12-global-index-benchmark-report.md](s12-global-index-benchmark-report.md)） |",
            "S12 公开 GeoNames 135,233 城市基准 parity=ok（见 [s12-global-index-benchmark-report.md](s12-global-index-benchmark-report.md)）；S14 H3 多分辨率半径 + 纬度带剪枝快速路径公开基准加速 6–592×、parity=ok（见 [s14-h3-fastpath-report.md](s14-h3-fastpath-report.md)，`ISpatialIndex` 维持 L1） |",
        ),
    ],
)

patch(
    "CHANGELOG.md",
    [
        (
            "  evidence in `.csiv/s13/`.\n\n### Fixed",
            "  evidence in `.csiv/s13/`.\n\n"
            "- S14: H3 spherical-index fast path (`ISpatialIndex` stays L1) — the H3 backend now indexes each\n"
            "  point at resolutions `{9, 6, 3, 0}` and selects the finest level with `k <= 40` for radius queries,\n"
            "  using `k = ceil(radius / (1.3 * edge)) + 2`, `gridDisk` candidate cells (sorted/deduplicated),\n"
            "  unit-vector dot pre-filter and exact great-circle closed-interval filtering; bbox and nearest\n"
            "  use 720 0.25-degree latitude bands (bbox scans covered bands; nearest expands north/south bands\n"
            "  by great-circle lower bounds and keeps the smallest-id tie-break); anti-meridian, polar, inverted\n"
            "  and full-sphere semantics are unchanged. `bench_spherical_index_dataset` now emits H3 speedups\n"
            "  and enforces pre-registered criteria (parity=ok; 10/100/1000 km P50 speedups >=5x, 2-degree bbox\n"
            "  >=3x, nearest >=5x; H3 build <=3x the 166.86 ms S12 baseline; non-zero exit on failure). Public\n"
            "  GeoNames cities1000 benchmark (`build/s14`, 135,233 cities, 100 queries): parity=ok criterion=ok,\n"
            "  H3 build 215.49 ms, P50 9.17/174.88/429.89 us for 10/100/1000 km (592.1x/31.0x/13.1x vs brute),\n"
            "  bbox 20.24 us (6.0x), nearest 33.86 us (162.4x); geohash unchanged and parity=ok; zero-dependency\n"
            "  H3=OFF prints `h3_available=0 parity=ok criterion=ok`. 1 new conditional test (134 dual/GTSAM,\n"
            "  123 zero/Clang/ASan); ASan clean; `ISpatialIndex` remains **L1**; report\n"
            "  `docs/s14-h3-fastpath-report.md`, ADR D16, environment-matrix section 18; evidence in `.csiv/s14/`.\n\n### Fixed",
        ),
    ],
)

patch(
    ".github/workflows/ci.yml",
    [
        (
            "      - name: Global spherical-index benchmark (S12 / G5)",
            "      - name: Global spherical-index benchmark (S14 / H3 fast path)",
        ),
        (
            '            echo "### Global spherical-index benchmark (S12 / G5)"',
            '            echo "### Global spherical-index benchmark (S14 / H3 fast path)"',
        ),
    ],
)