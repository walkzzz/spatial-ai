#!/usr/bin/env bash
set -euo pipefail
cd /home/dev/spatial-ai
EV=/mnt/d/forWorkbuddy/spatial-ai/.csiv/rerun-S0-S3-v140/evidence

rm -rf /tmp/sai-install-rerun-140 /tmp/sai-consumer-140
cmake --install build/recheck-all --prefix /tmp/sai-install-rerun-140 > "$EV/consumer-install.log" 2>&1
mkdir -p /tmp/sai-consumer-140
cp /mnt/d/forWorkbuddy/spatial-ai/.csiv/rerun-S0-S3-v140/consumer/CMakeLists.txt \
   /mnt/d/forWorkbuddy/spatial-ai/.csiv/rerun-S0-S3-v140/consumer/main.cpp /tmp/sai-consumer-140/
cmake -S /tmp/sai-consumer-140 -B /tmp/sai-consumer-140/build -G Ninja \
  -DCMAKE_PREFIX_PATH=/tmp/sai-install-rerun-140 > "$EV/consumer-configure.log" 2>&1
cmake --build /tmp/sai-consumer-140/build -j > "$EV/consumer-build.log" 2>&1
/tmp/sai-consumer-140/build/consumer > "$EV/consumer-run.log" 2>&1
cat "$EV/consumer-run.log"
