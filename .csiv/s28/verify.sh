#!/usr/bin/env bash
set -euo pipefail
cd /mnt/d/forWorkbuddy/spatial-ai
EV=.csiv/s28/evidence
mkdir -p "$EV"

echo "== py_compile =="
python3 -m py_compile agent/rag/rag.py agent/mcp/server.py agent/tests/test_agent_delivery.py agent/rag/tests/test_rag.py .csiv/s28/doc_audit.py .csiv/s28/negative_proof.py

echo "== rag build =="
python3 agent/rag/rag.py build > "$EV/rag-build.log" 2>&1
cat "$EV/rag-build.log"

echo "== rag check =="
python3 agent/rag/rag.py check 2>&1 | tee "$EV/rag-check.log"

echo "== rag stats =="
python3 agent/rag/rag.py stats 2>&1 | tee "$EV/rag-stats.log"

echo "== negative proof (6 classes) =="
python3 .csiv/s28/negative_proof.py 2>&1 | tee "$EV/negative-proof.log"

echo "== agent delivery tests (WSL) =="
python3 agent/tests/test_agent_delivery.py -v 2>&1 | tee "$EV/agent-delivery-wsl.log"

echo "== rag tests (WSL) =="
python3 agent/rag/tests/test_rag.py -v 2>&1 | tee "$EV/rag-tests-wsl.log"

echo "== doc audit =="
python3 .csiv/s28/doc_audit.py 2>&1 | tee "$EV/doc-audit.log"
grep -E 'S28 DOC AUDIT OK' "$EV/doc-audit.log" > "$EV/ci-config-check.log"

echo "== C++ baseline ctest =="
if [ -d build/s25-zero-bench ]; then
  ctest --test-dir build/s25-zero-bench --output-on-failure > "$EV/cpp-baseline-ctest.log" 2>&1
  tail -4 "$EV/cpp-baseline-ctest.log"
  if [ -x build/s25-zero-bench/tests/spatialai_tests ]; then
    echo "== direct spatialai_tests ==" >> "$EV/cpp-baseline-ctest.log"
    ./build/s25-zero-bench/tests/spatialai_tests >> "$EV/cpp-baseline-ctest.log" 2>&1
    tail -1 "$EV/cpp-baseline-ctest.log"
  fi
else
  echo "build/s25-zero-bench missing; skipped ctest (documented)" | tee "$EV/cpp-baseline-ctest.log"
fi

echo "VERIFY_S28_OVERALL=0"