#!/usr/bin/env python3
"""Insert S35 RED test snippets into CRLF test files."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def read_crlf(path: Path) -> str:
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def write_crlf(path: Path, text: str) -> None:
    path.write_bytes(text.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8"))


rag_test = ROOT / "agent/rag/tests/test_rag.py"
rag_text = read_crlf(rag_test)
rag_snippet = read_crlf(ROOT / ".csiv/s35/rag_tests_snippet.txt").strip("\n")
marker = '\n\nif __name__ == "__main__":'
if "class TestRagEvalSummary" not in rag_text:
    assert marker in rag_text
    rag_text = rag_text.replace(marker, "\n\n" + rag_snippet + marker, 1)
    write_crlf(rag_test, rag_text)

delivery_test = ROOT / "agent/tests/test_agent_delivery.py"
delivery_text = read_crlf(delivery_test)
delivery_snippet = read_crlf(ROOT / ".csiv/s35/delivery_test_snippet.txt").strip("\n")
if not delivery_snippet.startswith("    "):
    lines = delivery_snippet.splitlines()
    lines[0] = "    " + lines[0]
    delivery_snippet = "\n".join(lines)
marker2 = "    def test_mcp_boundary_validation_hardening(self):"
if "def test_mcp_rag_eval_summary_tool_and_resource" not in delivery_text:
    assert marker2 in delivery_text
    delivery_text = delivery_text.replace(marker2, delivery_snippet + "\n\n" + marker2, 1)
    write_crlf(delivery_test, delivery_text)

print("inserted S35 RED tests")