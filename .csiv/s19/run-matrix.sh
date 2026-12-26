#!/usr/bin/env bash
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
bash .csiv/s19/matrix-builds.sh > .csiv/s19/evidence/matrix.log 2>&1
rc=$?
tail -80 .csiv/s19/evidence/matrix.log
echo "matrix_script_rc=$rc"
exit 0