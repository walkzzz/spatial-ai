#!/usr/bin/env python3
"""S32 negative proof: mutate temp copies / fixtures and show validators name failures.

Eighteen classes (S31 fifteen plus three schema string-constraint classes):
1-15. S31 skill/rule/manifest/RAG/benchmark/MCP/RAG payload boundaries
16. MCP schema minLength violation (isError + tool + field + length message)
17. MCP schema maxLength violation (isError + tool + field + length message)
18. MCP schema pattern violation (isError + tool + field + pattern message)
"""
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("agent_tests", ROOT / "agent/tests/test_agent_delivery.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

bs_spec = importlib.util.spec_from_file_location("benchmark_summary", ROOT / "agent/benchmark_summary.py")
bs = importlib.util.module_from_spec(bs_spec)
bs_spec.loader.exec_module(bs)

rag_spec = importlib.util.spec_from_file_location("rag_s32_negative", ROOT / "agent/rag/rag.py")
rag = importlib.util.module_from_spec(rag_spec)
sys.modules[rag_spec.name] = rag
rag_spec.loader.exec_module(rag)


def fresh_copy(tmp: Path) -> Path:
    shutil.copytree(ROOT / "agent", tmp / "agent", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    shutil.copy2(ROOT / "AGENTS.md", tmp / "AGENTS.md")
    shutil.copytree(ROOT / ".cursor", tmp / ".cursor")
    return tmp


def run_mcp(server: Path, messages: list[dict]) -> dict[int, dict]:
    payload = "\n".join(json.dumps(m, ensure_ascii=False) for m in messages) + "\n"
    proc = subprocess.run(
        [sys.executable, str(server)],
        input=payload,
        text=True,
        encoding="utf-8",
        capture_output=True,
        timeout=90,
        cwd=str(server.parents[2]),
    )
    if proc.returncode != 0:
        raise RuntimeError(f"MCP server exited {proc.returncode}: {proc.stderr}")
    responses: dict[int, dict] = {}
    for line in proc.stdout.splitlines():
        if line.strip():
            obj = json.loads(line)
            responses[obj.get("id")] = obj
    return responses


def init_message() -> dict:
    return {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "negative", "version": "1"}},
    }


checks = []
with tempfile.TemporaryDirectory() as td:
    base = Path(td)

    root = fresh_copy(base / "m1")
    skill = root / "agent/skills/spatial-ai/SKILL.md"
    text = skill.read_text(encoding="utf-8")
    skill.write_text(text[3:].lstrip("\n") if text.startswith("---") else text, encoding="utf-8")
    errs = mod.validate_skills(root / "agent")
    checks.append(("missing_skill_frontmatter", any("frontmatter" in e and "SKILL.md" in e for e in errs), errs))

    root = fresh_copy(base / "m2")
    rp = root / "agent/rules/rules.json"
    data = json.loads(rp.read_text(encoding="utf-8"))
    data["rules"] = [r for r in data["rules"] if r["id"] != "R12"]
    rp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    errs = mod.validate_rules(root / "agent", root)
    checks.append(("rules_missing_R12", any("rules ids mismatch" in e and "R12" in e for e in errs), errs))

    root = fresh_copy(base / "m3")
    kp = root / "agent/knowledge/manifest.json"
    data = json.loads(kp.read_text(encoding="utf-8"))
    data["documents"].append({"file": "99-missing.md", "title": "missing", "description": "negative proof"})
    kp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    errs = mod.validate_knowledge(root / "agent")
    checks.append(("knowledge_manifest_missing_file", any("99-missing.md" in e for e in errs), errs))

    root = fresh_copy(base / "m4")
    mp = root / "agent/manifest.json"
    data = json.loads(mp.read_text(encoding="utf-8"))
    data["entrypoints"]["readme"] = "agent/DOES_NOT_EXIST.md"
    mp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    errs = mod.validate_manifest_entrypoints(root / "agent", root)
    checks.append(("manifest_missing_entrypoint", any("missing entrypoint" in e and "readme" in e for e in errs), errs))

    # 5. stale saved RAG index: mutate chunks[0].text on a temp copy
    tmp_index = base / "stale-index.json"
    idx = json.loads((ROOT / "agent/rag/index.json").read_text(encoding="utf-8"))
    idx["chunks"][0]["text"] = idx["chunks"][0]["text"] + "\nS31-NEGATIVE-MUTATION"
    tmp_index.write_text(json.dumps(idx, ensure_ascii=False), encoding="utf-8")
    res = mod.check_saved_index(tmp_index, repo_root=ROOT)
    errs = res.get("mismatches", [])
    checks.append((
        "rag_index_stale_chunk_text",
        (res.get("passed") is False) and any("chunks[0].text" in e for e in errs),
        errs,
    ))

    # 6. stale benchmark summary: mutate suites[0].dataset.records
    tmp_summary = base / "stale-summary.json"
    summary = json.loads((ROOT / "agent/benchmark-summary.json").read_text(encoding="utf-8"))
    summary["suites"][0]["dataset"]["records"] = 1
    tmp_summary.write_text(json.dumps(summary, ensure_ascii=False), encoding="utf-8")
    res = bs.check_saved_summary(tmp_summary, repo_root=ROOT)
    errs = res.get("mismatches", [])
    checks.append((
        "benchmark_summary_stale_records",
        (res.get("passed") is False) and any("suites[0].dataset.records" in e for e in errs),
        errs,
    ))

    # 7. missing benchmark summary: path must be named in error
    missing = base / "missing-summary.json"
    res = bs.check_saved_summary(missing, repo_root=ROOT)
    err = str(res.get("error", ""))
    checks.append((
        "benchmark_summary_missing_path",
        (res.get("passed") is False) and ("benchmark summary not found" in err) and (str(missing) in err or missing.name in err),
        [err],
    ))

    # 8. unknown embedding backend in a temp config copy
    bad_cfg = base / "bad-embedding-config.json"
    cfg = json.loads((ROOT / "agent/rag/config.json").read_text(encoding="utf-8"))
    cfg["embedding"]["enabled"] = True
    cfg["embedding"]["backend"] = "does_not_exist"
    bad_cfg.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    detail = ""
    named_backend = False
    try:
        rag.build_embedding_runtime(rag.load_config(bad_cfg))
    except ValueError as exc:
        detail = str(exc)
        named_backend = "unknown embedding backend: does_not_exist" in detail
    res = rag.check_saved_index(ROOT / "agent/rag/index.json", repo_root=ROOT, config_path=bad_cfg)
    err = str(res.get("error") or "")
    checks.append((
        "embedding_unknown_backend",
        named_backend and (res.get("passed") is False) and ("invalid RAG config" in err) and ("does_not_exist" in err),
        [detail, err],
    ))

    # 9. embedded config drift in saved index copy (field paths must be named)
    drift_index = base / "drift-index.json"
    idx = json.loads((ROOT / "agent/rag/index.json").read_text(encoding="utf-8"))
    idx["config"]["embedding"]["enabled"] = True
    idx["config"]["embedding"]["backend"] = "hashed_ngram"
    drift_index.write_text(json.dumps(idx, ensure_ascii=False), encoding="utf-8")
    res = rag.check_saved_index(drift_index, repo_root=ROOT)
    errs = res.get("mismatches", [])
    checks.append((
        "rag_embedding_config_drift",
        (res.get("passed") is False)
        and any("config.embedding.enabled" in e for e in errs)
        and any("config.embedding.backend" in e for e in errs),
        errs,
    ))

    # 10. MCP prompt unknown argument must be rejected and named
    root = fresh_copy(base / "m10")
    server = root / "agent/mcp/server.py"
    responses = run_mcp(server, [
        init_message(),
        {"jsonrpc": "2.0", "id": 2, "method": "prompts/get", "params": {"name": "project-onboarding", "arguments": {"extra": "x"}}},
        {"jsonrpc": "2.0", "id": 3, "method": "prompts/get", "params": {"name": "gis-change-checklist", "arguments": {"unknown": "x"}}},
    ])
    errs = [responses[i].get("error", {}).get("message", "") for i in (2, 3)]
    checks.append((
        "mcp_prompt_unknown_argument",
        all(responses[i].get("error", {}).get("code") == -32602 for i in (2, 3))
        and "unknown prompt argument: extra" in errs[0]
        and "unknown prompt argument: unknown" in errs[1],
        errs,
    ))

    # 11. MCP prompt non-string goal must be rejected and named
    responses = run_mcp(server, [
        init_message(),
        {"jsonrpc": "2.0", "id": 2, "method": "prompts/get", "params": {"name": "gis-change-checklist", "arguments": {"goal": 123}}},
        {"jsonrpc": "2.0", "id": 3, "method": "prompts/get", "params": {"name": "gis-change-checklist", "arguments": {"goal": None}}},
    ])
    errs = [responses[i].get("error", {}).get("message", "") for i in (2, 3)]
    checks.append((
        "mcp_prompt_goal_type",
        all(responses[i].get("error", {}).get("code") == -32602 for i in (2, 3))
        and all("prompt argument goal must be a string" in e for e in errs),
        errs,
    ))

    # 12. MCP resource URI strictness: query/fragment/params/percent/non-canonical path
    uri_cases = [
        (2, "spatialai://knowledge/manifest.json?x=1", "query, fragment or params"),
        (3, "spatialai://knowledge/manifest.json#frag", "query, fragment or params"),
        (4, "spatialai://knowledge/manifest.json;v=1", "query, fragment or params"),
        (5, "spatialai://knowledge/manifest%2Ejson", "percent escapes"),
        (6, "spatialai://knowledge//manifest.json", "invalid resource URI path"),
        (7, "spatialai://knowledge/manifest.json/", "invalid resource URI path"),
    ]
    responses = run_mcp(server, [init_message()] + [
        {"jsonrpc": "2.0", "id": rid, "method": "resources/read", "params": {"uri": uri}}
        for rid, uri, _ in uri_cases
    ])
    errs = []
    ok = True
    for rid, _uri, token in uri_cases:
        error = responses[rid].get("error") or {}
        errs.append(f"{rid}:{error.get('message', '')}")
        ok = ok and error.get("code") == -32602 and token in error.get("message", "")
    checks.append(("mcp_resource_uri_strictness", ok, errs))

    # 13. MCP tool schema violations must return isError with tool/field name
    tool_cases = [
        (2, "list_modules", {"extra": 1}, "unknown argument: extra"),
        (3, "search_knowledge", {"query": "x", "top_k": True}, "top_k must be integer"),
        (4, "search_knowledge", {}, "missing required argument: query"),
        (5, "run_project_check", {"check": "bogus"}, "check must be one of"),
        (6, "get_value_ledger", {"seam": 123}, "seam must be string"),
    ]
    responses = run_mcp(server, [init_message()] + [
        {"jsonrpc": "2.0", "id": rid, "method": "tools/call", "params": {"name": name, "arguments": args}}
        for rid, name, args, _ in tool_cases
    ])
    errs = []
    ok = True
    for rid, name, _args, token in tool_cases:
        result = responses[rid].get("result") or {}
        text = (result.get("content") or [{}])[0].get("text", "")
        errs.append(f"{rid}:{name}:{text}")
        ok = ok and result.get("isError") is True and token in text
    checks.append(("mcp_tool_schema_violation", ok, errs))

    # 14. RAG invalid top-level config must be named and fail check
    bad_cases = []
    for tag, mutate, token in [
        ("chunk", lambda c: c.update(chunk_chars=0), "chunk_chars"),
        ("sources", lambda c: c.update(sources="docs"), "sources must be a list"),
    ]:
        bad = base / f"bad-top-{tag}.json"
        cfg = json.loads((ROOT / "agent/rag/config.json").read_text(encoding="utf-8"))
        mutate(cfg)
        bad.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
        detail = ""
        try:
            rag.load_config(bad)
        except ValueError as exc:
            detail = str(exc)
        res = rag.check_saved_index(ROOT / "agent/rag/index.json", repo_root=ROOT, config_path=bad)
        err = str(res.get("error") or "")
        bad_cases.append((tag, token, detail, err))
    checks.append((
        "rag_invalid_top_level_config",
        all(
            token in detail and ("invalid RAG config" in err) and (token in err)
            for _tag, token, detail, err in bad_cases
        )
        and all(
            rag.check_saved_index(
                ROOT / "agent/rag/index.json",
                repo_root=ROOT,
                config_path=base / f"bad-top-{tag}.json",
            ).get("passed") is False
            for tag, _token, _detail, _err in bad_cases
        ),
        [f"{tag}: {detail} | {err}" for tag, _token, detail, err in bad_cases],
    ))

    # 15. RAG malformed index payload must raise named ValueError and CLI exit 2 without traceback
    bad_index = base / "bad-index.json"
    bad_index.write_text(json.dumps({"chunks": [{"id": "x", "path": "a.md", "title": "A", "heading": "A", "line_start": 1, "line_end": 1}]}), encoding="utf-8")
    detail = ""
    try:
        rag.KnowledgeIndex.load(bad_index)
    except ValueError as exc:
        detail = str(exc)
    proc = subprocess.run(
        [sys.executable, str(ROOT / "agent/rag/rag.py"), "stats", "--index", str(bad_index)],
        text=True,
        encoding="utf-8",
        capture_output=True,
        timeout=60,
        cwd=str(ROOT),
    )
    checks.append((
        "rag_malformed_index_payload",
        ("chunks[0]" in detail) and ("missing field: text" in detail)
        and proc.returncode == 2
        and ("RAG ERROR" in proc.stdout)
        and ("chunks[0]" in proc.stdout)
        and ("Traceback" not in proc.stderr),
        [detail, proc.stdout.strip(), proc.stderr.strip()],
    ))

# 16. MCP schema minLength must reject empty strings and name field/tool
    min_cases = [
        (2, "search_knowledge", {"query": ""}, "query must be at least 1 characters"),
        (3, "get_document", {"path": ""}, "path must be at least 1 characters"),
    ]
    responses = run_mcp(server, [init_message()] + [
        {"jsonrpc": "2.0", "id": rid, "method": "tools/call", "params": {"name": name, "arguments": args}}
        for rid, name, args, _ in min_cases
    ])
    errs = []
    ok = True
    for rid, name, _args, token in min_cases:
        result = responses[rid].get("result") or {}
        text = (result.get("content") or [{}])[0].get("text", "")
        errs.append(f"{rid}:{name}:{text}")
        ok = ok and result.get("isError") is True and f"invalid arguments for {name}:" in text and token in text
    checks.append(("mcp_schema_min_length", ok, errs))

    # 17. MCP schema maxLength must reject over-long strings and name field/tool
    max_cases = [
        (2, "search_knowledge", {"query": "x" * 2001}, "query must be at most 2000 characters"),
        (3, "get_skill", {"name": "a" * 65}, "name must be at most 64 characters"),
    ]
    responses = run_mcp(server, [init_message()] + [
        {"jsonrpc": "2.0", "id": rid, "method": "tools/call", "params": {"name": name, "arguments": args}}
        for rid, name, args, _ in max_cases
    ])
    errs = []
    ok = True
    for rid, name, _args, token in max_cases:
        result = responses[rid].get("result") or {}
        text = (result.get("content") or [{}])[0].get("text", "")
        errs.append(f"{rid}:{name}:{text}")
        ok = ok and result.get("isError") is True and f"invalid arguments for {name}:" in text and token in text
    checks.append(("mcp_schema_max_length", ok, errs))

    # 18. MCP schema pattern must reject bad strings and name field/tool
    pattern_cases = [
        (2, "search_knowledge", {"query": "   "}, "query must match pattern"),
        (3, "get_skill", {"name": "Bad_Name"}, "name must match pattern"),
        (4, "run_project_check", {"check": "ctest", "build_dir": "../build"}, "build_dir must match pattern"),
        (5, "get_benchmark_summary", {"suite": "BadSuite"}, "suite must match pattern"),
    ]
    responses = run_mcp(server, [init_message()] + [
        {"jsonrpc": "2.0", "id": rid, "method": "tools/call", "params": {"name": name, "arguments": args}}
        for rid, name, args, _ in pattern_cases
    ])
    errs = []
    ok = True
    for rid, name, _args, token in pattern_cases:
        result = responses[rid].get("result") or {}
        text = (result.get("content") or [{}])[0].get("text", "")
        errs.append(f"{rid}:{name}:{text}")
        ok = ok and result.get("isError") is True and f"invalid arguments for {name}:" in text and token in text
    checks.append(("mcp_schema_pattern", ok, errs))

ok = True
for name, passed, errs in checks:
    print(f"[{'PASS' if passed else 'FAIL'}] {name}")
    for e in errs:
        print(f"  error: {e}")
    ok = ok and passed
print("NEGATIVE_PROOF_OVERALL=" + ("0" if ok else "1"))
raise SystemExit(0 if ok else 1)