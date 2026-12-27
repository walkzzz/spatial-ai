from pathlib import Path

p = Path('/mnt/d/forWorkbuddy/spatial-ai/.csiv/复盘报告-S24-OURAIRPORTS-SECOND-DATASET-598988aa.md')
t = p.read_text(encoding='utf-8')
marker = '## 人工复盘结论（S24，2026-12-27）'
body = '''

---

## 人工复盘结论（S24，2026-12-27）

- **交付结果**：S24 完成 OurAirports 第二公开真实数据集零依赖 RFC4180 CSV 解析器、固定 commit/SHA-256/bytes/lines 多端点回退拉取脚本、86,611 机场公开基准（Flat/RStarTree/RStarTreeBulkLoad + 可选平面 PostGIS parity）、3 项测试（零依赖/Clang/ASan 159、全后端 /WX 170）、CI 两作业接入与全套文档/台账/看板更新；本地 `verify.sh` 全链 `VERIFY_OVERALL=0`，首绿 CI run 52070512821（head 36c5a75）12/12 作业成功。既有后端实现与 `Auto` 未改，数据未 vendor，未做版本 bump，`ISpatialIndex` 维持 L2。
- **踩坑与固化**：（1）矩阵复跑必须清理旧 `build/s24-*` 缓存或显式复用经校验的构建目录，避免 CMake 缓存/编译器切换导致配置漂移（`matrix-builds.sh` 非复用路径 `rm -rf`）；（2）token 校验要区分整行与带前缀子串，dataset 行用 `grep -q`，否则假红（`matrix-builds.sh`/`verify.sh`）；（3）台账 JSON 更新后必须实际运行 `python3 scripts/value_dashboard.py` 重生成 `value-dashboard.md` 再 `--check`，只跑 `--check` 会留下旧 sprint 看板（已纳入 doc_audit 校验）；（4）新 C++ 文件必须纳入 `clang-format` 并作为 verify 门禁；doc_audit 探针要与真实证据格式对齐（RED 日志按 `tests/test_gis.cpp` + `ourairports.hpp: No such file or directory`），避免检查器过宽或过窄；（5）数据拉取脚本不得依赖单一共享网络端点：首轮 CI 因只走未认证 GitHub API blob 在共享 runner IP 命中 403 限流导致 postgis-backend 失败，后改为 raw 直链 -> codeload tarball -> API blob 三级回退且每步 SHA-256 校验后落盘，新 run 两后端 OurAirports 拉取/基准/artifact 全部通过（沉淀为脚本端点回退规则与 doc_audit 三端点用例检查）。
- **证据纪律**：数值以权威 `ourairports-public.log` 为准并同步报告/台账/看板/执行报告；verify 自己的基准写入 `verify-*.log`，不覆盖权威日志。`度量.py` 维持 `insufficient-data`（不填 0），`自我迭代.py` 仅提案不 `--apply`，避免未走共享 Skill 全套回归就改共享资产。CI 证据保存 run JSON、jobs 摘要、失败摘录与两作业 `ourairports-benchmark.txt` 抽取文本。
- **后续触发**：若扩展到 OurAirports 的 geography/spheroid/persistent/pool 对照、更新固定 commit/SHA-256、修改查询生成/阈值、GitHub 固定端点策略变化或接入 cΔ/e 自动采集，按 D26 revisit trigger 另开 Sprint 并复跑四套矩阵与全部回归。
'''
if marker not in t:
    t = t.rstrip() + body
    p.write_text(t, encoding='utf-8')
    print('appended manual retro v2')
else:
    print('manual retro already present')