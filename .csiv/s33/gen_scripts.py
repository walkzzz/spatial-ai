from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
src = (ROOT / ".csiv/s32/verify.sh").read_text(encoding="utf-8")
text = src
text = text.replace("S32", "S33").replace("s32", "s33")
text = text.replace("(18 classes)", "(21 classes)")
text = text.replace("agent/tests/test_agent_delivery.py", "agent/tests/test_agent_delivery.py")
# S32 doc audit assertion token list in verify only checks NEGATIVE_PROOF_OVERALL; ensure verification scripts compiled
text = text.replace(
    "agent/rag/tests/test_rag.py .csiv/s33/doc_audit.py .csiv/s33/negative_proof.py",
    "agent/rag/tests/test_rag.py .csiv/s33/doc_audit.py .csiv/s33/negative_proof.py",
)
out = ROOT / ".csiv/s33/verify.sh"
out.write_text(text, encoding="utf-8")

src = (ROOT / ".csiv/s32/retro-metrics.sh").read_text(encoding="utf-8")
text = src.replace("S32-MCP-SCHEMA-CONSTRAINT-EXTENSION", "S33-MCP-SCHEMA-COMBINATOR-VALIDATION")
text = text.replace(".csiv/s32", ".csiv/s33")
out = ROOT / ".csiv/s33/retro-metrics.sh"
out.write_text(text, encoding="utf-8")

src = (ROOT / ".csiv/s32/make_two_green.py").read_text(encoding="utf-8")
text = src.replace(".csiv/s32", ".csiv/s33")
out = ROOT / ".csiv/s33/make_two_green.py"
out.write_text(text, encoding="utf-8")

src = (ROOT / ".csiv/s32/summarize_ci_run.py").read_text(encoding="utf-8")
text = src.replace(".csiv/s32", ".csiv/s33")
text = text.replace("'S32 DOC AUDIT OK', 'Ran 18 tests'", "'S33 DOC AUDIT OK', 'Ran 19 tests'")
out = ROOT / ".csiv/s33/summarize_ci_run.py"
out.write_text(text, encoding="utf-8")

print("generated verify.sh, retro-metrics.sh, make_two_green.py, summarize_ci_run.py")