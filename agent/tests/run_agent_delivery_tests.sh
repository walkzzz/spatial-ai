#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."

PYTHON="${PYTHON:-python3}"
command -v "$PYTHON" >/dev/null 2>&1 || PYTHON=python

echo "== agent delivery tests =="
"$PYTHON" agent/tests/test_agent_delivery.py -v

echo "== rag tests =="
"$PYTHON" agent/rag/tests/test_rag.py -v

echo "== rag stats =="
"$PYTHON" agent/rag/rag.py stats

echo "== rag index freshness =="
"$PYTHON" agent/rag/rag.py build --out agent/rag/index.json

echo "agent delivery checks passed"