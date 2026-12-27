#!/usr/bin/env python3
"""S29 documentation / Agent benchmark summary / CI configuration audit.

Deterministic, stdlib-only. Exits 0 and prints `S29 DOC AUDIT OK` when all S29
documentation, Agent manifest, MCP/benchmark implementation tokens, Skills/Rules/KB
files and CI job definitions match the S29 specification.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
errors: list[str] = []
check_count = 0


def check(cond: bool, msg: str) -> None:
    global check_count
    check_count += 1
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


# 1. Required Agent / S29 files
for rel in [
    "agent/README.md",
    "agent/manifest.json",
    "agent/benchmark_summary.py",
    "agent/benchmark-summary.json",
    "agent/mcp/server.py",
    "agent/rag/rag.py",
    "agent/rag/config.json",
    "agent/rag/index.json",
    "agent/rag/tests/test_rag.py",
    "agent/tests/test_agent_delivery.py",
    "agent/tests/test_benchmark_summary.py",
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
    ".csiv/s29/规格卡.md",
    ".csiv/s29/任务卡.md",
    ".csiv/s29/验证矩阵.md",
    ".csiv/s29/doc_audit.py",
    ".csiv/s29/negative_proof.py",
    ".csiv/s29/verify.sh",
    "docs/s29-agent-benchmark-summary-report.md",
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

check(manifest.get("task_id") == "S29-AGENT-BENCHMARK-SUMMARY", "manifest: task_id must be S29-AGENT-BENCHMARK-SUMMARY")
check(manifest.get("version") == "1.3.0", "manifest: version must be 1.3.0")
mcp = manifest.get("mcp") or {}
check(mcp.get("server_version") == "1.3.0", "manifest: mcp.server_version must be 1.3.0")
tools = mcp.get("tools") or []
check(len(tools) == 12, f"manifest: expected 12 tools, got {len(tools)}")
for tool in [
    "search_knowledge", "get_document", "list_modules", "get_project_status",
    "list_skills", "get_skill", "git_status", "run_project_check",
    "get_value_ledger", "run_doc_audit", "check_rag_index", "get_benchmark_summary",
]:
    check(tool in tools, f"manifest: missing tool {tool}")
resources = mcp.get("resources") or []
check(len(resources) == 10, f"manifest: expected 10 resource patterns, got {len(resources)}")
for res in [
    "spatialai://knowledge/<file>", "spatialai://knowledge/manifest.json",
    "spatialai://skill/<name>", "spatialai://rules/README.md",
    "spatialai://rules/rules.json", "spatialai://ledger/value-ledger.json",
    "spatialai://agent/manifest.json", "spatialai://agent/README.md",
    "spatialai://rag/config.json", "spatialai://benchmarks/summary.json",
]:
    check(res in resources, f"manifest: missing resource {res}")
validation = manifest.get("validation") or {}
check(validation.get("benchmark_summary_check") == "python agent/benchmark_summary.py check", "manifest: validation.benchmark_summary_check mismatch")
check(validation.get("rag_check") == "python agent/rag/rag.py check", "manifest: validation.rag_check mismatch")
check(validation.get("doc_audit") == "python .csiv/s29/doc_audit.py", "manifest: validation.doc_audit must point to .csiv/s29/doc_audit.py")
for key, rel in (manifest.get("entrypoints") or {}).items():
    check((ROOT / rel).is_file(), f"manifest entrypoint {key} -> {rel} does not exist")

# 3. Benchmark payload assertions
try:
    summary = json.loads((ROOT / "agent/benchmark-summary.json").read_text(encoding="utf-8"))
except Exception as exc:
    summary = {}
    errors.append(f"agent/benchmark-summary.json: invalid JSON: {exc}")
check(summary.get("schema_version") == 1, "benchmark summary: schema_version must be 1")
check(summary.get("sprint") == "S29-AGENT-BENCHMARK-SUMMARY", "benchmark summary: sprint mismatch")
suites = summary.get("suites") or []
sources = summary.get("sources") or []
check(len(suites) == 4, f"benchmark summary: expected 4 suites, got {len(suites)}")
check(len(sources) == 4, f"benchmark summary: expected 4 sources, got {len(sources)}")
check(
    {s.get("suite") for s in suites}
    == {
        "geonames-geodesic-h3-s14",
        "geonames-flat-vs-rstar-s15",
        "ourairports-rstar-bulk-s25",
        "ourairports-postgis-s25",
    },
    "benchmark summary: suite ids mismatch",
)

# 4. Implementation tokens
contains("agent/benchmark_summary.py", [
    "SCHEMA_VERSION = 1", "def build_summary", "def check_saved_summary",
    "BENCHMARK SUMMARY CHECK OK", "benchmark summary not found",
    "invalid benchmark summary JSON", "expected JSON object", "compare_payloads",
    "geonames-geodesic-h3-s14", "ourairports-postgis-s25",
])
contains("agent/mcp/server.py", [
    'SERVER_VERSION = "1.3.0"', "get_benchmark_summary",
    "spatialai://benchmarks/summary.json", '.csiv" / "s29" / "doc_audit.py"',
    "suite not found", "benchmark summary not found",
])
contains("agent/tests/test_benchmark_summary.py", [
    "def test_build_extracts_expected_suites_and_values",
    "def test_check_saved_summary_is_current",
    "def test_check_detects_stale_field_and_missing_corrupt",
    "def test_cli_build_and_check_roundtrip",
    "def test_sources_are_committed_and_sha256_stable",
    "suites[0].dataset.records",
])
contains("agent/tests/test_agent_delivery.py", [
    "def test_mcp_benchmark_summary_tool_and_resource",
    "S29-AGENT-BENCHMARK-SUMMARY",
    "get_benchmark_summary",
])
contains("agent/rag/rag.py", ["def compare_payloads", "RAG INDEX CHECK OK"])

# 5. Skills front matter and Rules/KB integrity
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
for rel in [
    "agent/knowledge/03-build-test-and-ci.md",
    "agent/knowledge/05-csiv-workflow-and-gates.md",
    "agent/knowledge/06-agent-tooling-and-mcp.md",
]:
    contains(rel, ["S29", "get_benchmark_summary"])
for rel in ["agent/skills/spatial-ai/SKILL.md", "agent/skills/spatial-ai-release/SKILL.md"]:
    contains(rel, ["S29", "get_benchmark_summary"])

# 6. Docs assertions
contains("docs/s29-agent-benchmark-summary-report.md", [
    "S29-AGENT-BENCHMARK-SUMMARY", "benchmark-summary.json", "get_benchmark_summary",
    "spatialai://benchmarks/summary.json", "12 个 job 定义", "13 个运行 job",
    "5 项", "15 项", "NEGATIVE_PROOF_OVERALL=0", "BENCHMARK SUMMARY CHECK OK",
    "S29 DOC AUDIT OK",
])
contains("docs/design-development-process-overview.md", [
    "S0–S29", "### 4.31 S29", "13/13", "13 个运行 job",
    "s29-agent-benchmark-summary-report.md", "S29-AGENT-BENCHMARK-SUMMARY",
])
overview = read("docs/design-development-process-overview.md")
check(overview.find("### 4.31 S29") < overview.find("## 5. 交付前验证与质量门禁"), "overview: §4.31 S29 must precede §5")
contains("docs/roadmap.md", ["S29-AGENT-BENCHMARK-SUMMARY", "S1–S29", "benchmark-summary.json"])
contains("docs/sprints.md", ["S29-AGENT-BENCHMARK-SUMMARY", "### S29（2026-12-27", "benchmark-summary.json", "get_benchmark_summary"])
contains("README.md", ["S29", "s29-agent-benchmark-summary-report.md", "get_benchmark_summary", "S0–S29"])
contains("docs/README.zh-CN.md", ["s29-agent-benchmark-summary-report.md", "get_benchmark_summary", "S0–S29"])
contains("CHANGELOG.md", ["S29-AGENT-BENCHMARK-SUMMARY", "benchmark-summary.json"])
contains("agent/README.md", ["S29", "get_benchmark_summary", "15", "5", "benchmark_summary.py check", "benchmarks/summary.json"])
contains("AGENTS.md", [".csiv/s29/doc_audit.py", "agent/benchmark_summary.py check"])
contains(".cursor/rules/spatial-ai.mdc", ["S29", ".csiv/s29/doc_audit.py"])

# 7. CI YAML job structure (stdlib-only parser, no PyYAML dependency)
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
    "python agent/benchmark_summary.py check",
    "python agent/tests/test_agent_delivery.py -v",
    "python agent/tests/test_benchmark_summary.py -v",
    "python agent/rag/tests/test_rag.py -v",
    "python .csiv/s29/doc_audit.py",
    "actions/setup-python",
]:
    check(cmd in ad, f"CI agent-delivery: missing {cmd!r}")
fmt = "\n".join(jobs.get("format", []))
check("clang-format" in fmt, "CI format: missing clang-format")
for forbidden in ["setup-python", "test_agent_delivery", "rag.py", "doc_audit", "benchmark_summary"]:
    check(forbidden not in fmt, f"CI format: must not run {forbidden!r}")

if errors:
    for err in errors:
        print(f"FAIL: {err}")
    print(f"DOC AUDIT FAILED: {len(errors)} error(s)")
    sys.exit(1)

print(f"S29 DOC AUDIT OK checks={check_count} jobs={len(jobs)} runtime_jobs={runtime_jobs}")