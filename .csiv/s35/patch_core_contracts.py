#!/usr/bin/env python3
"""Patch manifest, delivery test assertions and CI for S35."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def read_norm(path: Path) -> str:
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def write_crlf(path: Path, text: str) -> None:
    path.write_bytes(text.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8"))


# ---- manifest.json ----
manifest_path = ROOT / "agent/manifest.json"
manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
manifest["version"] = "1.9.0"
manifest["task_id"] = "S35-RAG-EVAL-SUMMARY-MCP"
manifest["date"] = "2026-12-28"
manifest["description"] = (
    "SpatialAI 项目 Agent 交付包：MCP 服务、项目 Skills、离线 RAG、Rules 与知识库"
    "（S35 RAG 评测摘要 agent/rag/eval-summary.json、eval_summary.py build/check、"
    "get_rag_eval_summary 只读工具与 spatialai://rag/eval-summary.json 资源、ADR-0002，"
    "负向证明扩展至 28 类）。"
)
ep = manifest["entrypoints"]
ep["rag_eval_summary_cli"] = "agent/rag/eval_summary.py"
ep["rag_eval_summary_json"] = "agent/rag/eval-summary.json"
ep["rag_eval_summary_adr"] = "docs/adr-0002-rag-eval-summary-mcp.md"
mcp = manifest["mcp"]
mcp["server_version"] = "1.8.0"
mcp["tools"].append("get_rag_eval_summary")
mcp["resources"].append("spatialai://rag/eval-summary.json")
manifest["rag"]["eval"]["summary"] = {
    "path": "agent/rag/eval-summary.json",
    "adr": "docs/adr-0002-rag-eval-summary-mcp.md",
    "schema_version": 1,
    "sprint": "S35-RAG-EVAL-SUMMARY-MCP",
    "command": "python agent/rag/eval_summary.py check",
    "builder": "python agent/rag/eval_summary.py build",
}
val = manifest["validation"]
val["rag_eval_summary_build"] = "python agent/rag/eval_summary.py build"
val["rag_eval_summary_check"] = "python agent/rag/eval_summary.py check"
val["doc_audit"] = "python .csiv/s35/doc_audit.py"
write_crlf(manifest_path, json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")

# ---- test_agent_delivery.py ----
test_path = ROOT / "agent/tests/test_agent_delivery.py"
text = read_norm(test_path)


def replace_all(old: str, new: str) -> None:
    global text
    assert old in text, f"missing test anchor: {old!r}"
    text = text.replace(old, new)


replace_all('self.assertEqual(manifest["task_id"], "S34-RAG-RETRIEVAL-EVAL-GATE")', 'self.assertEqual(manifest["task_id"], "S35-RAG-EVAL-SUMMARY-MCP")')
replace_all('self.assertEqual(manifest["version"], "1.8.0")', 'self.assertEqual(manifest["version"], "1.9.0")')
replace_all('self.assertEqual(manifest["mcp"]["server_version"], "1.7.0")', 'self.assertEqual(manifest["mcp"]["server_version"], "1.8.0")')
replace_all('self.assertEqual(agent_manifest["task_id"], "S34-RAG-RETRIEVAL-EVAL-GATE")', 'self.assertEqual(agent_manifest["task_id"], "S35-RAG-EVAL-SUMMARY-MCP")')
replace_all('self.assertEqual(agent_manifest["version"], "1.8.0")', 'self.assertEqual(agent_manifest["version"], "1.9.0")')
replace_all('self.assertEqual(agent_manifest["mcp"]["server_version"], "1.7.0")', 'self.assertEqual(agent_manifest["mcp"]["server_version"], "1.8.0")')
replace_all('self.assertEqual(len(tools), 12)', 'self.assertEqual(len(tools), 13)')
replace_all('self.assertEqual(responses[1]["result"]["serverInfo"]["version"], "1.7.0")', 'self.assertEqual(responses[1]["result"]["serverInfo"]["version"], "1.8.0")')
replace_all('self.assertEqual(len(responses[6]["result"]["resources"]), 17)', 'self.assertEqual(len(responses[6]["result"]["resources"]), 18)')
replace_all('self.assertIn("S34 DOC AUDIT OK", audit_data["output_tail"])', 'self.assertIn("S35 DOC AUDIT OK", audit_data["output_tail"])')
replace_all('self.assertIn(".csiv/s34/doc_audit.py", description)', 'self.assertIn(".csiv/s35/doc_audit.py", description)')
replace_all('''        self.assertIn("get_benchmark_summary", tools)

        ledger_all''', '''        self.assertIn("get_benchmark_summary", tools)
        self.assertIn("get_rag_eval_summary", tools)

        ledger_all''')
replace_all('''            "spatialai://benchmarks/summary.json",
        ]:''', '''            "spatialai://benchmarks/summary.json",
            "spatialai://rag/eval-summary.json",
        ]:''')
replace_all('''            "get_benchmark_summary",
        ]''', '''            "get_benchmark_summary",
            "get_rag_eval_summary",
        ]''')
write_crlf(test_path, text)

# ---- CI ----
ci_path = ROOT / ".github/workflows/ci.yml"
ci = read_norm(ci_path)
old_step = '''      - name: Agent delivery, RAG eval gate and S34 doc audit
        run: |
          python agent/rag/rag.py build --out /tmp/rag-index.json
          python agent/rag/rag.py check
          python agent/rag/rag.py eval
          python agent/rag/rag.py embedding-info
          python agent/benchmark_summary.py check
          python agent/tests/test_agent_delivery.py -v
          python agent/tests/test_benchmark_summary.py -v
          python agent/rag/tests/test_rag.py -v
          python .csiv/s34/doc_audit.py'''
new_step = '''      - name: Agent delivery, RAG eval gate, eval summary and S35 doc audit
        run: |
          python agent/rag/rag.py build --out /tmp/rag-index.json
          python agent/rag/rag.py check
          python agent/rag/rag.py eval
          python agent/rag/eval_summary.py check
          python agent/rag/rag.py embedding-info
          python agent/benchmark_summary.py check
          python agent/tests/test_agent_delivery.py -v
          python agent/tests/test_benchmark_summary.py -v
          python agent/rag/tests/test_rag.py -v
          python .csiv/s35/doc_audit.py'''
assert old_step in ci
ci = ci.replace(old_step, new_step, 1)
write_crlf(ci_path, ci)
print("manifest, delivery tests and CI updated for S35")