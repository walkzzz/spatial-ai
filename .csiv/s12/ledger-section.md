## S12 增补 — `S12-G5-GLOBAL-INDEX-BENCH`（2026-12-25，CSIV 1.8.0 私有副本）

| 编号 | 严重度 | 问题 | 处置 | 状态 |
|---|---|---|---|---|
| ISS-issuesjsonl-2ba62958 | minor | S12 边界测试误把非空畸形缓冲当 `InvalidArgument`，首轮 `geonames_parser_handles_empty_and_null_buffers` 失败 1 项 | 测试改为 `nullptr,1` 断言 `InvalidArgument`，并新增非空单字节缓冲返回空且 `skipped=1` 断言；GeoNames 解析 4 项用例锁定边界，零依赖 122/122 回归通过 | **已修复并关闭** |
| ISS-issuesjsonl-86a1b9ce | minor | `bench_spherical_index_dataset` 把 `BruteForceIndex` 传给 `const ISphericalIndex&` 导致首轮 build/s12 编译失败 | `run_radius`/`run_bbox` 模板化为 `template<typename IndexT>`，暴力参考与索引共用同一查询路径；双后端 `/WX` 127/127 回归通过 | **已修复并关闭** |
| ISS-issuesjsonl-f61e4b7f | nit | PowerShell 双引号内联 `wsl bash -lc` 时 `rc=\$?` 被提前展开，构建脚本条件判断失效 | S12 构建/验证脚本固化落盘 `.csiv/s12/*.sh` 经 `wsl bash` 执行（检查器口径：不经 PowerShell 内联传 rc），`verify.sh` 规则一条命令复跑全绿 | **已修复并关闭** |

- 新增过程问题 3 条（minor 2 / nit 1）；jsonl 累计 **65 条**，经 `关闭问题.py --strict` 全部关闭（major 17 / minor 34 / nit 14），
  复跑 `事后复盘.py` 得 `issues: 0 / closed: 65 / blocking: false`（rc=0）；`自我迭代.py` 生成 23 条提案（仅提案未应用）。
  证据：`.csiv/s12/`（规格卡/任务卡/验证矩阵/evidence/retro/执行报告）。
- **Θ 修订生效（D14）**：GeoNames `cities1000.txt` 固定 commit + SHA-256 + 不 vendor；零依赖解析器前 15 列与跳过计数口径；
  全球基准 100 查询（80 真实城市 + 20 均匀）、半径 10/100/1000 km + 2° 跨日界线 bbox + nearest、逐项 parity 与
  H3 限制披露；`ISpatialIndex` 维持 L1 不虚升。
- **验证 VM-1201..1217 全过**：零依赖 ci `122/122`、ASan `122/122`、双后端+H3 `/WX` `127/127`、GTSAM-only `127/127`、
  Clang 18 `122/122`、格式 0；`H=1.0 verdict=pass`（度量 `p=1.0`，c/d/e/τ/tfb/f 未采集按 `insufficient-data` 如实记录）；
  公开数据校验 `bytes=23121235` SHA-256 一致；H3 基准 `cities=135233 skipped=0 h3_available=1 parity=ok criterion=ok`；
  零依赖基准 `h3_available=0 parity=ok criterion=ok`；价值看板 `l1_plus=3 l2_plus=1 seam_coverage=0.60
  value_realization_rate=0.60 criterion_registration_rate=1.00`。
- **结论**：G5 公开全球城市基准证据闭环（geohash/H3/暴力参考逐项 parity=ok）；geohash 10/100 km P50 15 µs / 67.8 µs
  （暴力 5.50 / 5.51 ms），H3 半径 >40 环（约 6.8 km）回退全表 P50 ≈16.9 ms（慢于暴力参考）、bbox/nearest 全表扫描的
  限制被量化；`ISpatialIndex` 维持 **L1**，限制如实写入 `docs/s12-global-index-benchmark-report.md` §5。