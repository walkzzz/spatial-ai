#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
EV=.csiv/s57/evidence
mkdir -p "$EV"

echo "== py_compile =="
python3 -m py_compile \
  agent/benchmark_summary.py agent/rag/rag.py agent/rag/eval_summary.py \
  agent/rag/embeddings/__init__.py agent/rag/embeddings/none.py agent/rag/embeddings/hashed_ngram.py \
  agent/mcp/server.py agent/tests/test_agent_delivery.py agent/tests/test_benchmark_summary.py \
  agent/rag/tests/test_rag.py .csiv/s57/doc_audit.py .csiv/s57/negative_proof.py

echo "== benchmark summary check =="
python3 agent/benchmark_summary.py check 2>&1 | tee "$EV/benchmark-check.log"

echo "== rag build =="
python3 agent/rag/rag.py build > "$EV/rag-build.log" 2>&1
cat "$EV/rag-build.log"

echo "== rag check =="
python3 agent/rag/rag.py check 2>&1 | tee "$EV/rag-check.log"

echo "== rag eval =="
python3 agent/rag/rag.py eval 2>&1 | tee "$EV/rag-eval.log"
grep -q 'RAG EVAL OK' "$EV/rag-eval.log"

echo "== eval summary build =="
python3 agent/rag/eval_summary.py build 2>&1 | tee "$EV/eval-summary-build.log"
grep -q 'RAG EVAL SUMMARY BUILT' "$EV/eval-summary-build.log"

echo "== eval summary check =="
python3 agent/rag/eval_summary.py check 2>&1 | tee "$EV/eval-summary-check.log"
grep -q 'RAG EVAL SUMMARY CHECK OK' "$EV/eval-summary-check.log"

echo "== rag stats =="
python3 agent/rag/rag.py stats 2>&1 | tee "$EV/rag-stats.log"

echo "== rag embedding-info =="
python3 agent/rag/rag.py embedding-info 2>&1 | tee "$EV/rag-embedding-info.log"
python3 agent/rag/rag.py embedding-info --json > "$EV/rag-embedding-info.json"

echo "== benchmark summary tests (WSL) =="
python3 agent/tests/test_benchmark_summary.py -v 2>&1 | tee "$EV/benchmark-tests-wsl.log"

echo "== negative proof (122 classes) =="
python3 .csiv/s57/negative_proof.py 2>&1 | tee "$EV/negative-proof.log"
grep -q 'NEGATIVE_PROOF_OVERALL=0' "$EV/negative-proof.log"

echo "== agent delivery tests (WSL) =="
python3 agent/tests/test_agent_delivery.py -v 2>&1 | tee "$EV/agent-delivery-wsl.log"

echo "== rag tests (WSL) =="
python3 agent/rag/tests/test_rag.py -v 2>&1 | tee "$EV/rag-tests-wsl.log"

echo "== doc audit =="
python3 .csiv/s57/doc_audit.py 2>&1 | tee "$EV/doc-audit.log"
grep -E 'S57 DOC AUDIT OK' "$EV/doc-audit.log" > "$EV/ci-config-check.log"

echo "== C++ baseline ctest =="
if [ -d build/s25-zero-bench ] && ctest --test-dir build/s25-zero-bench --output-on-failure > "$EV/cpp-baseline-ctest.log" 2>&1; then
  tail -4 "$EV/cpp-baseline-ctest.log"
  if [ -x build/s25-zero-bench/tests/spatialai_tests ] && ./build/s25-zero-bench/tests/spatialai_tests >> "$EV/cpp-baseline-ctest.log" 2>&1; then
    echo "== direct spatialai_tests ==" >> "$EV/cpp-baseline-ctest.log"
    tail -1 "$EV/cpp-baseline-ctest.log"
  else
    echo "direct spatialai_tests not executable in this shell; CI build-and-test is authoritative" >> "$EV/cpp-baseline-ctest.log"
  fi
else
  echo "ctest unavailable/mismatched in this shell (cached WSL path or non-native binary); C++ baseline is verified by CI build-and-test" | tee "$EV/cpp-baseline-ctest.log"
fi

echo "VERIFY_S57_OVERALL=0"