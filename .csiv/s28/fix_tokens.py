from pathlib import Path

root = Path('/mnt/d/forWorkbuddy/spatial-ai')

p = root / 'docs/design-development-process-overview.md'
t = p.read_text(encoding='utf-8')
old = '### 4.30 S28 — Agent CI 独立作业与 RAG 新鲜度加固（2026-12-27）'
new = '### 4.30 S28 — Agent CI 独立作业与 RAG 新鲜度加固（2026-12-27，S28-AGENT-CI-AND-RAG-HARDENING）'
assert old in t, 'overview heading missing'
t = t.replace(old, new, 1)
p.write_text(t, encoding='utf-8')

p = root / '.cursor/rules/spatial-ai.mdc'
t = p.read_text(encoding='utf-8')
old = 'python agent/rag/rag.py check`, and run `python .csiv/s28/doc_audit.py`.'
new = 'python agent/rag/rag.py check` (S28 freshness gate), and run `python .csiv/s28/doc_audit.py` (S28 doc audit).'
assert old in t, 'cursor sentence missing'
t = t.replace(old, new, 1)
p.write_text(t, encoding='utf-8')

p = root / '.csiv/s28/doc_audit.py'
t = p.read_text(encoding='utf-8')
old = '"RAG index not found", "invalid RAG index JSON", "chunks[",'
new = '"RAG index not found", "invalid RAG index JSON", "[{i}]",'
assert old in t, 'doc_audit token line missing'
t = t.replace(old, new, 1)
p.write_text(t, encoding='utf-8')

print('tokens fixed')