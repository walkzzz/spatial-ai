#!/usr/bin/env bash
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
S='.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts'
python3 "$S/关闭问题.py" . --match "误用纬差 1°" --strict \
  --resolution "已修复并沉淀回归用例与检查器：postgis_geography_metric_semantics 改用同纬度 {60,60}/{61,60} 验证 60°N 经度 1° 约 55.6 km（55 km 排除、56 km 包含），tests/test_gis.cpp 行 1348-1358 钉住；s18-postgis/zero/clang/asan 四套日志均为 0 failure，verify.sh doc-audit 检查器断言 4 项 postgis_geography 用例 PASS 与 145/134 计数。" || exit 1
python3 "$S/关闭问题.py" . --match "geography bbox 候选" --strict \
  --resolution "已修复并沉淀回归用例与检查器：临时表增加 geom geometry(Point,4326) 与两把 GiST 索引，bbox 候选改用 geom && ST_MakeEnvelope 后 C++ 闭区间精过滤；tests/test_gis.cpp postgis_geography_matches_reference 覆盖 bbox parity，benchmarks/bench_spatial_index_postgis_geography.cpp 门控 parity=ok criterion=ok，verify.sh doc-audit 检查器校验 geography-public.log token。" || exit 1