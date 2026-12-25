#!/usr/bin/env bash
set -u
cd /mnt/d/forWorkbuddy/spatial-ai
export TMPDIR="${HOME}/tmp"
mkdir -p "${TMPDIR}" .csiv/s15/evidence
cmake --build build/s14 -j2 > .csiv/s15/evidence/green-zero-build.log 2>&1
rc=$?
tail -n 20 .csiv/s15/evidence/green-zero-build.log
echo "GREEN_ZERO_BUILD_RC=${rc}"
ls -l /usr/include/spatialindex/SpatialIndex.h 2>&1 || true
dpkg -l 2>/dev/null | grep -i spatialindex || true
exit 0