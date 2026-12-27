#!/usr/bin/env python3
"""S28 documentation / Agent delivery / CI configuration audit.

Deterministic, stdlib-only. Exits 0 and prints `S28 DOC AUDIT OK` when all S28
documentation, Agent manifest, MCP/RAG implementation tokens, Skills/Rules/KB
files and CI job definitions match the S28 specification.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
errors: list[str] = []


def check(cond: bool, msg: str) -> None:
    if not cond:
        errors.append(msg)


def read(rel: str) -> str:
    path = ROOT / rel
    check(path.is_file(), f"missing required file: {rel}")
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def contains(rel: str, tokens: list[str]) -> str:
    text = read(rel)
    for token in tokens:
        check(token in text, f"{rel}: missing token: {token!r}")
    return text


# 1. Required Agent / S28 files
for rel in [
    "agent/README.md",
    "agent/manifest.json",
    "agent/mcp/server.py",
    "agent/rag/rag.py",
    "agent/rag/rag.py",
    "agent/rag/config.json",
    "agent/rag/index.json",
    "agent/rag/tests/test_rag.py",
    "agent/tests/test_agent_delivery.py",
    "agent/tests/run_agent_delivery_tests.sh",
    "agent/skills/spatial-ai/SKILL.md",
    "agent/skills/spatial-ai-gis/SKILL.md",
    "agent/skills/spatial-ai-release/SKILL.md",
    "agent/rules/README.md",
    "agent/rules/rules.json",
    "agent/knowledge/manifest.json",
    "AGENTS.md",
    ".cursor/rules/spatial-ai.mdc",
    ".github/workflows/ci.yml",
    ".csiv/s28/规格卡.md",
    ".csiv/s28/任务卡.md",
    ".csiv/s28/验证矩阵.md",
    ".csiv/s28/doc_audit.py",
    ".csiv/s28/negative_proof.py",
    ".csiv/s28/verify.sh",
    "docs/s28-agent-ci-and-rag-hardening-report.md",
    "docs/design-development-process-overview.md",
    "docs/roadmap.md",
    "docs/sprints.md",
    "docs/README.zh-CN.md",
    "README.md",
    "CHANGELOG.md",
]:
    check((ROOT / rel).is_file(), f"missing required file: {rel}")

# 2. Manifest assertions
try:
    manifest = json.loads((ROOT / "agent/manifest.json").read_text(encoding="utf-8"))
except Exception as exc:  # pragma: no cover - defensive
    manifest = {}
    errors.append(f"agent/manifest.json: invalid JSON: {exc}")

check(manifest.get("task_id") == "S28-AGENT-CI-AND-RAG-HARDENING", "manifest: task_id must be S28-AGENT-CI-AND-RAG-HARDENING")
check(manifest.get("version") == "1.2.0", "manifest: version must be 1.2.0")
mcp = manifest.get("mcp") or {}
check(mcp.get("server_version") == "1.2.0", "manifest: mcp.server_version must be 1.2.0")
tools = mcp.get("tools") or []
check(len(tools) == 11, f"manifest: expected 11 tools, got {len(tools)}")
for tool in [
    "search_knowledge", "get_document", "list_modules", "get_project_status",
    "list_skills", "get_skill", "git_status", "run_project_check",
    "get_value_ledger", "run_doc_audit", "check_rag_index",
]:
    check(tool in tools, f"manifest: missing tool {tool}")
resources = mcp.get("resources") or []
check(len(resources) == 9, f"manifest: expected 9 resource patterns, got {len(resources)}")
for res in [
    "spatialai://knowledge/<file>", "spatialai://knowledge/manifest.json",
    "spatialai://skill/<name>", "spatialai://rules/README.md",
    "spatialai://rules/rules.json", "spatialai://ledger/value-ledger.json",
    "spatialai://agent/manifest.json", "spatialai://agent/README.md",
    "spatialai://rag/config.json",
]:
    check(res in resources, f"manifest: missing resource {res}")
validation = manifest.get("validation") or {}
check(validation.get("rag_check") == "python agent/rag/rag.py check", "manifest: validation.rag_check mismatch")
check(validation.get("doc_audit") == "python .csiv/s28/doc_audit.py", "manifest: validation.doc_audit must point to .csiv/s28/doc_audit.py")
for key, rel in (manifest.get("entrypoints") or {}).items():
    check((ROOT / rel).is_file(), f"manifest entrypoint {key} -> {rel} does not exist")

# 3. Implementation tokens
contains("agent/rag/rag.py", [
    "def compare_payloads", "def check_saved_index", "RAG INDEX CHECK OK",
    "RAG index not found", "invalid RAG index JSON", "[{i}]",
])
contains("agent/mcp/server.py", [
    'SERVER_VERSION = "1.2.0"', "check_rag_index", "spatialai://agent/manifest.json",
    "spatialai://agent/README.md", "spatialai://rag/config.json",
    ".csiv/s28/doc_audit.py", "-32602", "isinstance(uri, str)",
])
contains("agent/tests/test_agent_delivery.py", [
    "def test_negative_rag_index_stale_and_missing",
    "def test_negative_mcp_invalid_params_and_prompts",
    "def test_mcp_agent_rag_resources_and_rag_check",
    "check_rag_index",
])
contains("agent/rag/tests/test_rag.py", [
    "def test_rag_index_check_roundtrip_and_stale_detection",
    "def test_rag_index_check_missing_and_corrupt",
])

# 4. Skills front matter and Rules/KB integrity
for rel in [
    "agent/skills/spatial-ai/SKILL.md",
    "agent/skills/spatial-ai-gis/SKILL.md",
    "agent/skills/spatial-ai-release/SKILL.md",
]:
    text = read(rel)
    check(text.startswith("---\n"), f"{rel}: missing YAML front matter")
    head = text.split("---", 2)[1] if text.count("---") >= 2 else ""
    check("name:" in head and "description:" in head, f"{rel}: front matter missing name/description")

rules_json = read("agent/rules/rules.json")
check("R12" in rules_json and "R12" in read("agent/rules/README.md"), "rules: R12 missing from rules catalog")
try:
    kb = json.loads((ROOT / "agent/knowledge/manifest.json").read_text(encoding="utf-8"))
    docs = kb.get("documents") or []
    check(len(docs) == 6, f"knowledge manifest: expected 6 documents, got {len(docs)}")
    for item in docs:
        rel = "agent/knowledge/" + item.get("file", "")
        check((ROOT / rel).is_file(), f"knowledge manifest references missing file: {rel}")
except Exception as exc:
    errors.append(f"agent/knowledge/manifest.json: invalid JSON: {exc}")

# 5. Docs assertions
contains("docs/s28-agent-ci-and-rag-hardening-report.md", [
    "S28-AGENT-CI-AND-RAG-HARDENING", "check_rag_index", "check_saved_index",
    "12 个 job 定义", "13 个运行 job", "14 项", "11 项", "NEGATIVE_PROOF_OVERALL=0",
    "RAG INDEX CHECK OK", "S28 DOC AUDIT OK",
])
contains("docs/design-development-process-overview.md", [
    "S0–S28", "### 4.30 S28", "13/13", "13 个运行 job",
    "s28-agent-ci-and-rag-hardening-report.md", "S28-AGENT-CI-AND-RAG-HARDENING",
])
overview = read("docs/design-development-process-overview.md")
# §4.30 must actually precede §5, not only be referenced in a TOC.
check(overview.find("### 4.30 S28") < overview.find("## 5. 交付前验证与质量门禁"), "overview: §4.30 S28 must precede §5")
contains("docs/roadmap.md", ["S28-AGENT-CI-AND-RAG-HARDENING", "S1–S28", "agent-delivery"])
contains("docs/sprints.md", ["S28-AGENT-CI-AND-RAG-HARDENING", "### S28（2026-12-27", "agent-delivery", "check_rag_index"])
contains("README.md", ["S28", "s28-agent-ci-and-rag-hardening-report.md", "check_rag_index", "S0–S28"])
contains("docs/README.zh-CN.md", ["s28-agent-ci-and-rag-hardening-report.md", "check_rag_index", "S0–S28"])
contains("CHANGELOG.md", ["S28-AGENT-CI-AND-RAG-HARDENING", "check_rag_index"])
contains("agent/README.md", ["S28", "check_rag_index", "14", "11", "agent-delivery", "rag.py check"])
contains("AGENTS.md", [".csiv/s28/doc_audit.py", "agent/rag/rag.py check"])
contains(".cursor/rules/spatial-ai.mdc", ["S28", ".csiv/s28/doc_audit.py"])

# 6. CI YAML job structure (stdlib-only parser, no PyYAML dependency)
ci = read(".github/workflows/ci.yml")
lines = ci.splitlines()
jobs_start = None
for idx, line in enumerate(lines):
    if line.strip() == "jobs:" and not line.startswith(" "):
        jobs_start = idx
        break
check(jobs_start is not None, "CI: missing top-level jobs:")
jobs: dict[str, list[str]] = {}
current = None
if jobs_start is not None:
    for line in lines[jobs_start + 1:]:
        if line and not line.startswith(" "):
            break
        m = re.match(r"^  ([A-Za-z0-9_-]+):\s*$", line)
        if m:
            current = m.group(1)
            jobs[current] = []
        elif current is not None:
            jobs[current].append(line)
check(len(jobs) == 12, f"CI: expected 12 job definitions, got {len(jobs)}: {sorted(jobs)}")
matrix_includes = len(re.findall(r"^\s+- os:", "\n".join(jobs.get("build-and-test", [])), re.M)) if "build-and-test" in jobs else 0
runtime_jobs = len(jobs) - 1 + max(matrix_includes, 1) if "build-and-test" in jobs else len(jobs)
check(runtime_jobs == 13, f"CI: expected 13 runtime jobs after matrix expansion, got {runtime_jobs}")
ad = "\n".join(jobs.get("agent-delivery", []))
for cmd in [
    "python agent/rag/rag.py build --out /tmp/rag-index.json",
    "python agent/rag/rag.py check",
    "python agent/tests/test_agent_delivery.py -v",
    "python agent/rag/tests/test_rag.py -v",
    "python .csiv/s28/doc_audit.py",
    "actions/setup-python",
]:
    check(cmd in ad, f"CI agent-delivery: missing {cmd!r}")
fmt = "\n".join(jobs.get("format", []))
check("clang-format" in fmt, "CI format: missing clang-format")
for forbidden in ["setup-python", "test_agent_delivery", "rag.py", "doc_audit"]:
    check(forbidden not in fmt, f"CI format: must not run {forbidden!r}")

if errors:
    for err in errors:
        print(f"FAIL: {err}")
    print(f"DOC AUDIT FAILED: {len(errors)} error(s)")
    sys.exit(1)

checks = 31 + 5 + 12 + 6 + 4 + 8 + 12 + 9
print(f"S28 DOC AUDIT OK checks={checks} jobs={len(jobs)} runtime_jobs={runtime_jobs}")