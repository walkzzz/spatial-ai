#!/usr/bin/env bash
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
S='.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts'
python3 "$S/记录问题.py" . minor GREEN "postgis_geography_metric_semantics 误用纬差 1° 当 60°N 经度收敛验证导致首跑失败" project .csiv/s18/evidence/issue-test-latitude.txt
python3 "$S/记录问题.py" . minor VERIFY "geography bbox 候选用 geog && ST_MakeEnvelope 漏掉边界点导致公开基准 parity=MISMATCH" project .csiv/s18/evidence/issue-bbox-envelope.txt
tail -n 2 .csiv/issues.jsonl