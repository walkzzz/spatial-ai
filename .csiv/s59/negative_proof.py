#!/usr/bin/env python3
"""S48 negative proof: mutate temp copies / fixtures and show validators name failures.

One hundred and thirty classes (S59 adds four MCP schema nested subschema shape classes):
1-21. S33 skill/rule/manifest/RAG/benchmark/MCP/RAG payload/schema combinators
22. RAG eval missing expected source fails recall threshold and CLI exits 1
23. RAG eval threshold breach fails MRR threshold and names metric
24. RAG eval malformed/invalid dataset raises named ValueError and CLI exits 2
25. RAG eval summary stale metrics/query row are named and CLI exits 1
26. RAG eval summary missing file is named and CLI exits 2
27. RAG eval summary corrupt JSON/non-object and malformed dataset build errors exit 2
28. MCP get_rag_eval_summary unknown query and invalid query_id are rejected
29. MCP schema oneOf must match exactly one branch and reject malformed oneOf
30. MCP schema array items must recursively validate elements and reject malformed items
31. MCP schema minItems/maxItems enforce bounds and reject malformed bounds
32. MCP schema uniqueItems rejects duplicates and malformed uniqueItems
33. MCP schema not rejects matching values, allows non-matching and rejects malformed/remote-ref not
34. MCP schema if/then applies then only on matching condition and rejects malformed if
35. MCP schema if/else applies else only on non-matching condition and returns branch errors
36. MCP schema conditional guards reject malformed then/else and ignore branches without if
37. MCP schema tuple items validate each index and allow extra elements
38. MCP schema tuple shape rejects empty tuple, non-schema element, scalar items and remote refs
39. MCP schema patternProperties validate matching keys, overlap with properties and reject unknown keys
40. MCP schema pattern guards reject malformed patternProperties, invalid regex, non-schema values and remote refs
41. MCP schema additionalItems enforces false/true/schema tails on tuple items with positional labels
42. MCP schema additionalItems guards reject malformed tuple tails, ignore non-tuple items and propagate remote refs
43. MCP schema additionalProperties validates unmatched keys while honoring properties/patternProperties matches
44. MCP schema additionalProperties guards reject malformed shapes, support standalone keyword and propagate remote refs
45. MCP schema dependentRequired enforces dependency only when trigger key is present
46. MCP schema dependentRequired guards reject malformed shapes and ignore non-object values
47. MCP schema propertyNames validates every key name with a labelled property name error
48. MCP schema propertyNames guards reject malformed shapes, standalone keyword and remote refs
49. MCP schema contains requires at least one matching element and rejects empty arrays
50. MCP schema contains guards reject malformed shapes, ignore non-arrays and propagate remote refs
51. MCP schema dependentSchemas applies subschema to whole object only when trigger key is present
52. MCP schema dependentSchemas guards reject malformed shapes, ignore non-objects and propagate remote refs
53. MCP schema minContains enforces minimum matching count including min=0 and default min=1 message
54. MCP schema minContains guards reject malformed bounds, min>max, ignore without contains and propagate remote refs
55. MCP schema maxContains enforces maximum matching count including max=0 and error naming
56. MCP schema maxContains guards reject malformed bounds, min>max, ignore without contains and non-arrays
57. MCP schema prefixItems validates leading positions and applies items schema only to tail elements
58. MCP schema prefixItems guards reject malformed shapes, tuple-item conflicts and propagate remote refs
59. MCP schema patternRequired requires a matching property per pattern in declared order
60. MCP schema patternRequired guards reject malformed patterns, invalid regex, ignore non-objects and propagate remote refs
61. MCP schema minProperties enforces minimum object property count with labelled errors
62. MCP schema minProperties guards reject malformed bounds, bools, ignore non-objects and check shape before required
63. MCP schema maxProperties enforces maximum object property count and min-before-max ordering
64. MCP schema maxProperties guards reject malformed bounds, ignore non-objects and propagate remote refs
65. MCP schema numeric bounds enforce inclusive minimum/maximum and strict exclusiveMinimum/exclusiveMaximum with labelled errors
66. MCP schema numeric bounds guards reject malformed bounds, ignore non-numbers, check shape before values and keep fixed first-error order
67. MCP schema multipleOf enforces positive divisor, integer/float tolerance, zero/negative multiples and nested labels
68. MCP schema multipleOf guards reject zero/negative/non-number/bool/NaN/Inf and ignore non-numbers, propagate remote refs
69. MCP schema const enforces JSON equality for scalars/containers with bool-vs-number distinction and labelled errors
70. MCP schema const guards reject non-JSON literal shapes, check shapes after type and before values, propagate remote refs
71. MCP schema enum enforces JSON equality for choices with bool-vs-number distinction and labelled choice errors
72. MCP schema enum guards reject non-list/empty/non-JSON choices, order shapes before values and propagate remote refs
73. MCP schema unevaluatedProperties rejects leftover object keys while honoring properties/patterns/additionalProperties
74. MCP schema unevaluatedProperties guards reject malformed shapes, order errors and collect combinator/$ref annotations
75. MCP schema unevaluatedItems rejects leftover array indices while honoring prefixItems/items/contains/allOf
76. MCP schema unevaluatedItems guards reject malformed shapes, order errors and preserve exact positional labels
77. MCP schema type null accepts only None and rejects other JSON values with labelled errors
78. MCP schema type guards reject bad scalar/empty/non-string/unknown type shapes and preserve nested labels
79. MCP schema type union matches any declared type in order and reports the declared list on mismatch
80. MCP schema type union guards preserve schema/value order, branch validation and const/enum ordering
81. MCP schema $anchor resolves plain-name local refs across schema positions with expected labels
82. MCP schema anchor ref guards reject missing/duplicate/cycle anchors and unsupported plain-name fragments
83. MCP schema $anchor shape rejects non-string or invalid anchor names at root and nested labels
84. MCP schema anchor targets participate in evaluated-key collection and ref-sibling validation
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

if str(ROOT / "agent/rag") not in sys.path:
    sys.path.insert(0, str(ROOT / "agent/rag"))

rag_spec = importlib.util.spec_from_file_location("rag", ROOT / "agent/rag/rag.py")
rag = importlib.util.module_from_spec(rag_spec)
sys.modules[rag_spec.name] = rag
rag_spec.loader.exec_module(rag)

es_spec = importlib.util.spec_from_file_location("eval_summary", ROOT / "agent/rag/eval_summary.py")
es = importlib.util.module_from_spec(es_spec)
sys.modules[es_spec.name] = es
es_spec.loader.exec_module(es)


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
    idx["chunks"][0]["text"] = idx["chunks"][0]["text"] + "\nS33-NEGATIVE-MUTATION"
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

    # 19. MCP schema allOf must apply every subschema and reject malformed allOf
    s33_spec = importlib.util.spec_from_file_location("mcp_s33_negative", server)
    s33_server = importlib.util.module_from_spec(s33_spec)
    s33_spec.loader.exec_module(s33_server)
    s33_validate = s33_server._validate_tool_arguments
    allof_schema = {
        "type": "object",
        "properties": {
            "value": {
                "allOf": [
                    {"type": "string", "minLength": 2},
                    {"maxLength": 4},
                    {"pattern": "^[a-z]+$"},
                ]
            }
        },
    }
    allof_errs = [
        s33_validate({"name": "fixture", "inputSchema": allof_schema}, {"value": "a"}) or "",
        s33_validate({"name": "fixture", "inputSchema": allof_schema}, {"value": "abcde"}) or "",
        s33_validate({"name": "fixture", "inputSchema": allof_schema}, {"value": "AB"}) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"value": {"allOf": "string"}}}},
            {"value": "abc"},
        ) or "",
    ]
    checks.append((
        "mcp_schema_allof",
        "value must be at least 2 characters" in allof_errs[0]
        and "value must be at most 4 characters" in allof_errs[1]
        and "value must match pattern" in allof_errs[2]
        and "invalid schema for value: allOf must be a list" in allof_errs[3],
        allof_errs,
    ))

    # 20. MCP schema anyOf must accept at least one branch and reject malformed anyOf
    anyof_schema = {
        "type": "object",
        "properties": {
            "value": {
                "anyOf": [
                    {"type": "string", "pattern": "^a"},
                    {"type": "integer", "minimum": 1},
                ]
            }
        },
    }
    anyof_ok = (
        s33_validate({"name": "fixture", "inputSchema": anyof_schema}, {"value": "abc"}) is None
        and s33_validate({"name": "fixture", "inputSchema": anyof_schema}, {"value": 3}) is None
    )
    anyof_errs = [
        s33_validate({"name": "fixture", "inputSchema": anyof_schema}, {"value": "xyz"}) or "",
        s33_validate({"name": "fixture", "inputSchema": anyof_schema}, {"value": 0}) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"value": {"anyOf": []}}}},
            {"value": "a"},
        ) or "",
    ]
    checks.append((
        "mcp_schema_anyof",
        anyof_ok
        and all("value must match at least one anyOf schema" in e for e in anyof_errs[:2])
        and "invalid schema for value: anyOf must be a non-empty list" in anyof_errs[2],
        anyof_errs,
    ))

    # 21. MCP schema local $ref must resolve, apply siblings, and reject external/missing/cycle
    ref_schema = {
        "type": "object",
        "$defs": {"base": {"type": "string", "minLength": 2, "pattern": "^[a-z]+$"}},
        "properties": {"value": {"$ref": "#/$defs/base", "maxLength": 3}},
        "required": ["value"],
    }
    ref_errs = [
        s33_validate({"name": "fixture", "inputSchema": ref_schema}, {"value": "a"}) or "",
        s33_validate({"name": "fixture", "inputSchema": ref_schema}, {"value": "abcd"}) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"value": {"$ref": "https://example.com/s.json"}}}},
            {"value": "x"},
        ) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"value": {"$ref": "#/$defs/missing"}}}},
            {"value": "x"},
        ) or "",
        s33_validate(
            {
                "name": "fixture",
                "inputSchema": {
                    "type": "object",
                    "$defs": {"a": {"$ref": "#/$defs/b"}, "b": {"$ref": "#/$defs/a"}},
                    "properties": {"value": {"$ref": "#/$defs/a"}},
                },
            },
            {"value": "x"},
        ) or "",
    ]
    checks.append((
        "mcp_schema_ref",
        s33_validate({"name": "fixture", "inputSchema": ref_schema}, {"value": "abc"}) is None
        and "value must be at least 2 characters" in ref_errs[0]
        and "value must be at most 3 characters" in ref_errs[1]
        and "unsupported schema reference: https://example.com/s.json" in ref_errs[2]
        and "unresolved schema reference: #/$defs/missing" in ref_errs[3]
        and "schema reference cycle" in ref_errs[4],
        ref_errs,
    ))

    # 22. RAG eval missing expected source must fail recall threshold and CLI exit 1
    eval_index = rag.build_index(ROOT)
    eval_raw = json.loads((ROOT / "agent/rag/eval_queries.json").read_text(encoding="utf-8"))
    missing_eval = base / "eval-missing-source.json"
    raw_missing = json.loads(json.dumps(eval_raw))
    raw_missing["queries"][0]["expected_source"] = "docs/missing-eval-source.md"
    raw_missing["thresholds"]["recall_at_k"] = 0.95
    missing_eval.write_text(json.dumps(raw_missing, ensure_ascii=False, indent=2), encoding="utf-8")
    result_missing = rag.evaluate_retrieval(eval_index, rag.load_eval_dataset(missing_eval, repo_root=ROOT))
    proc_missing = subprocess.run(
        [sys.executable, str(ROOT / "agent/rag/rag.py"), "eval", "--dataset", str(missing_eval)],
        text=True,
        encoding="utf-8",
        capture_output=True,
        timeout=90,
        cwd=str(ROOT),
    )
    checks.append((
        "rag_eval_missing_source",
        result_missing["passed"] is False
        and result_missing["queries"][0]["hit_rank"] == 0
        and any(f.startswith("recall_at_k=") for f in result_missing["failures"])
        and proc_missing.returncode == 1
        and "RAG EVAL FAIL" in proc_missing.stdout
        and "recall_at_k=" in proc_missing.stdout
        and "Traceback" not in proc_missing.stderr,
        [str(result_missing["failures"]), proc_missing.stdout.strip(), proc_missing.stderr.strip()],
    ))

    # 23. RAG eval threshold breach must fail MRR metric and name it
    breach_eval = base / "eval-threshold-breach.json"
    raw_breach = json.loads(json.dumps(eval_raw))
    raw_breach["thresholds"]["mrr_at_k"] = 0.99
    breach_eval.write_text(json.dumps(raw_breach, ensure_ascii=False, indent=2), encoding="utf-8")
    result_breach = rag.evaluate_retrieval(eval_index, rag.load_eval_dataset(breach_eval, repo_root=ROOT))
    proc_breach = subprocess.run(
        [sys.executable, str(ROOT / "agent/rag/rag.py"), "eval", "--dataset", str(breach_eval), "--json"],
        text=True,
        encoding="utf-8",
        capture_output=True,
        timeout=90,
        cwd=str(ROOT),
    )
    payload_breach = json.loads(proc_breach.stdout) if proc_breach.stdout.strip().startswith("{") else {}
    checks.append((
        "rag_eval_threshold_breach",
        result_breach["passed"] is False
        and any(f.startswith("mrr_at_k=") for f in result_breach["failures"])
        and proc_breach.returncode == 1
        and payload_breach.get("passed") is False
        and bool(payload_breach.get("failures"))
        and "Traceback" not in proc_breach.stderr,
        [str(result_breach["failures"]), proc_breach.stdout.strip()[:400], proc_breach.stderr.strip()],
    ))

    # 24. RAG eval malformed/invalid dataset must raise named ValueError and CLI exit 2
    malformed_eval = base / "eval-malformed.json"
    malformed_eval.write_text("{not valid json", encoding="utf-8")
    invalid_eval = base / "eval-invalid-source.json"
    raw_invalid = json.loads(json.dumps(eval_raw))
    raw_invalid["queries"][0]["expected_source"] = "../secret.md"
    invalid_eval.write_text(json.dumps(raw_invalid, ensure_ascii=False, indent=2), encoding="utf-8")
    malformed_detail = ""
    invalid_detail = ""
    try:
        rag.load_eval_dataset(malformed_eval, repo_root=ROOT)
    except ValueError as exc:
        malformed_detail = str(exc)
    try:
        rag.load_eval_dataset(invalid_eval, repo_root=ROOT)
    except ValueError as exc:
        invalid_detail = str(exc)
    proc_invalid = subprocess.run(
        [sys.executable, str(ROOT / "agent/rag/rag.py"), "eval", "--dataset", str(invalid_eval)],
        text=True,
        encoding="utf-8",
        capture_output=True,
        timeout=90,
        cwd=str(ROOT),
    )
    checks.append((
        "rag_eval_malformed_dataset",
        "invalid RAG eval dataset JSON" in malformed_detail
        and "expected_source must be a repo-relative .md path" in invalid_detail
        and proc_invalid.returncode == 2
        and "RAG ERROR" in proc_invalid.stdout
        and "expected_source must be a repo-relative .md path" in proc_invalid.stdout
        and "Traceback" not in proc_invalid.stderr,
        [malformed_detail, invalid_detail, proc_invalid.stdout.strip(), proc_invalid.stderr.strip()],
    ))


    # 25. RAG eval summary stale metrics/query row must be named and CLI exit 1
    summary_out = base / "eval-summary.json"
    es.write_summary(summary_out, ROOT)
    summary_raw = json.loads(summary_out.read_text(encoding="utf-8"))
    summary_stale_data = json.loads(json.dumps(summary_raw))
    summary_stale_data["evaluation"]["metrics"]["mrr_at_k"] = round(
        summary_stale_data["evaluation"]["metrics"]["mrr_at_k"] + 0.01, 6
    )
    summary_stale_data["evaluation"]["queries"][0]["hit_rank"] = 999
    summary_stale = base / "eval-summary-stale.json"
    summary_stale.write_text(
        json.dumps(summary_stale_data, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    summary_stale_result = es.check_saved_summary(summary_stale, ROOT)
    proc_summary_stale = subprocess.run(
        [sys.executable, str(ROOT / "agent/rag/eval_summary.py"), "check", "--file", str(summary_stale)],
        text=True,
        encoding="utf-8",
        capture_output=True,
        timeout=90,
        cwd=str(ROOT),
    )
    checks.append((
        "rag_eval_summary_stale_metrics",
        summary_stale_result["passed"] is False
        and any("evaluation.metrics.mrr_at_k" in item for item in summary_stale_result["mismatches"])
        and any("evaluation.queries[0].hit_rank" in item for item in summary_stale_result["mismatches"])
        and proc_summary_stale.returncode == 1
        and "RAG EVAL SUMMARY CHECK FAIL" in proc_summary_stale.stdout
        and "mismatches=" in proc_summary_stale.stdout
        and "evaluation.metrics.mrr_at_k" in proc_summary_stale.stdout
        and "evaluation.queries[0].hit_rank" in proc_summary_stale.stdout
        and "Traceback" not in proc_summary_stale.stderr,
        [str(summary_stale_result["mismatches"]), proc_summary_stale.stdout.strip()[:500], proc_summary_stale.stderr.strip()],
    ))

    # 26. RAG eval summary missing file must be named and CLI exit 2
    summary_missing = base / "eval-summary-missing.json"
    summary_missing_result = es.check_saved_summary(summary_missing, ROOT)
    proc_summary_missing = subprocess.run(
        [sys.executable, str(ROOT / "agent/rag/eval_summary.py"), "check", "--file", str(summary_missing)],
        text=True,
        encoding="utf-8",
        capture_output=True,
        timeout=90,
        cwd=str(ROOT),
    )
    checks.append((
        "rag_eval_summary_missing",
        summary_missing_result["passed"] is False
        and "RAG eval summary not found" in (summary_missing_result["error"] or "")
        and proc_summary_missing.returncode == 2
        and "RAG EVAL SUMMARY CHECK FAIL" in proc_summary_missing.stdout
        and "RAG eval summary not found" in proc_summary_missing.stdout
        and "Traceback" not in proc_summary_missing.stderr,
        [str(summary_missing_result["error"]), proc_summary_missing.stdout.strip(), proc_summary_missing.stderr.strip()],
    ))

    # 27. RAG eval summary corrupt JSON/non-object and malformed dataset build errors exit 2
    summary_corrupt = base / "eval-summary-corrupt.json"
    summary_corrupt.write_text("{not valid json", encoding="utf-8")
    summary_non_object = base / "eval-summary-non-object.json"
    summary_non_object.write_text("[]", encoding="utf-8")
    corrupt_result = es.check_saved_summary(summary_corrupt, ROOT)
    non_object_result = es.check_saved_summary(summary_non_object, ROOT)
    proc_summary_corrupt = subprocess.run(
        [sys.executable, str(ROOT / "agent/rag/eval_summary.py"), "check", "--file", str(summary_corrupt)],
        text=True,
        encoding="utf-8",
        capture_output=True,
        timeout=90,
        cwd=str(ROOT),
    )
    bad_dataset_summary = base / "eval-summary-bad-dataset.json"
    bad_dataset_summary.write_text("{broken", encoding="utf-8")
    bad_out = base / "eval-summary-bad-out.json"
    proc_summary_build_bad = subprocess.run(
        [
            sys.executable,
            str(ROOT / "agent/rag/eval_summary.py"),
            "build",
            "--dataset",
            str(bad_dataset_summary),
            "--out",
            str(bad_out),
        ],
        text=True,
        encoding="utf-8",
        capture_output=True,
        timeout=90,
        cwd=str(ROOT),
    )
    checks.append((
        "rag_eval_summary_corrupt",
        "invalid RAG eval summary JSON" in (corrupt_result["error"] or "")
        and "expected JSON object" in (non_object_result["error"] or "")
        and proc_summary_corrupt.returncode == 2
        and "invalid RAG eval summary JSON" in proc_summary_corrupt.stdout
        and "Traceback" not in proc_summary_corrupt.stderr
        and proc_summary_build_bad.returncode == 2
        and "RAG ERROR" in proc_summary_build_bad.stdout
        and "invalid RAG eval dataset JSON" in proc_summary_build_bad.stdout
        and not bad_out.exists()
        and "Traceback" not in proc_summary_build_bad.stderr,
        [
            str(corrupt_result["error"]),
            str(non_object_result["error"]),
            proc_summary_corrupt.stdout.strip(),
            proc_summary_build_bad.stdout.strip(),
        ],
    ))

    # 28. MCP get_rag_eval_summary unknown query and invalid query_id are rejected
    mcp_summary_proc = subprocess.run(
        [sys.executable, str(ROOT / "agent/mcp/server.py")],
        input="\n".join(
            json.dumps(m, ensure_ascii=False)
            for m in [
                init_message(),
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {"name": "get_rag_eval_summary", "arguments": {"query_id": "no-such-query"}},
                },
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {"name": "get_rag_eval_summary", "arguments": {"query_id": "Bad Query!"}},
                },
            ]
        ) + "\n",
        text=True,
        encoding="utf-8",
        capture_output=True,
        timeout=90,
        cwd=str(ROOT),
    )
    mcp_summary_responses = {}
    for line in mcp_summary_proc.stdout.splitlines():
        if line.strip():
            obj = json.loads(line)
            mcp_summary_responses[obj.get("id")] = obj
    unknown_summary = mcp_summary_responses.get(2, {}).get("result", {})
    invalid_summary = mcp_summary_responses.get(3, {}).get("result", {})
    unknown_summary_text = (unknown_summary.get("content") or [{}])[0].get("text", "")
    invalid_summary_text = (invalid_summary.get("content") or [{}])[0].get("text", "")
    checks.append((
        "mcp_eval_summary_unknown_query",
        mcp_summary_proc.returncode == 0
        and unknown_summary.get("isError") is True
        and "query not found" in unknown_summary_text
        and invalid_summary.get("isError") is True
        and "invalid arguments for get_rag_eval_summary" in invalid_summary_text
        and "query_id must match pattern" in invalid_summary_text
        and "Traceback" not in mcp_summary_proc.stderr,
        [unknown_summary_text, invalid_summary_text, mcp_summary_proc.stderr.strip()],
    ))

    # 29. MCP schema oneOf must match exactly one branch and reject malformed oneOf
    oneof_schema = {
        "type": "object",
        "properties": {
            "value": {
                "oneOf": [
                    {"type": "string", "pattern": "^a"},
                    {"type": "integer", "minimum": 1},
                ]
            }
        },
        "required": ["value"],
    }
    oneof_overlap_schema = {
        "type": "object",
        "properties": {"value": {"oneOf": [{"type": "string"}, {"type": "string", "minLength": 1}]}},
        "required": ["value"],
    }
    oneof_errs = [
        s33_validate({"name": "fixture", "inputSchema": oneof_schema}, {"value": "xyz"}) or "",
        s33_validate({"name": "fixture", "inputSchema": oneof_schema}, {"value": 0}) or "",
        s33_validate({"name": "fixture", "inputSchema": oneof_schema}, {"value": True}) or "",
        s33_validate({"name": "fixture", "inputSchema": oneof_overlap_schema}, {"value": "a"}) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"value": {"oneOf": []}}}},
            {"value": "a"},
        ) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"value": {"oneOf": "string"}}}},
            {"value": "a"},
        ) or "",
    ]
    checks.append((
        "mcp_schema_oneof",
        s33_validate({"name": "fixture", "inputSchema": oneof_schema}, {"value": "abc"}) is None
        and s33_validate({"name": "fixture", "inputSchema": oneof_schema}, {"value": 3}) is None
        and s33_validate({"name": "fixture", "inputSchema": oneof_overlap_schema}, {"value": ""}) is None
        and all("value must match exactly one oneOf schema" in e for e in oneof_errs[:4])
        and "invalid schema for value: oneOf must be a non-empty list" in oneof_errs[4]
        and "invalid schema for value: oneOf must be a non-empty list" in oneof_errs[5],
        oneof_errs,
    ))

    # 30. MCP schema array items must recursively validate elements and reject malformed items
    items_schema = {
        "type": "object",
        "properties": {"tags": {"type": "array", "items": {"type": "string", "minLength": 2}}},
        "required": ["tags"],
    }
    items_errs = [
        s33_validate({"name": "fixture", "inputSchema": items_schema}, {"tags": ["ab", "c"]}) or "",
        s33_validate({"name": "fixture", "inputSchema": items_schema}, {"tags": [3]}) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"tags": {"type": "array", "items": "string"}}}},
            {"tags": ["a"]},
        ) or "",
    ]
    checks.append((
        "mcp_schema_array_items",
        s33_validate({"name": "fixture", "inputSchema": items_schema}, {"tags": ["ab", "cd"]}) is None
        and "tags[1] must be at least 2 characters" in items_errs[0]
        and "tags[0] must be string" in items_errs[1]
        and "invalid schema for tags: items must be a schema object" in items_errs[2],
        items_errs,
    ))

    # 31. MCP schema minItems/maxItems enforce bounds and reject malformed bounds
    length_schema = {
        "type": "object",
        "properties": {"tags": {"type": "array", "minItems": 1, "maxItems": 2}},
        "required": ["tags"],
    }
    length_errs = [
        s33_validate({"name": "fixture", "inputSchema": length_schema}, {"tags": []}) or "",
        s33_validate({"name": "fixture", "inputSchema": length_schema}, {"tags": ["a", "b", "c"]}) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"tags": {"type": "array", "minItems": -1}}}},
            {"tags": []},
        ) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"tags": {"type": "array", "maxItems": True}}}},
            {"tags": []},
        ) or "",
    ]
    checks.append((
        "mcp_schema_array_length",
        s33_validate({"name": "fixture", "inputSchema": length_schema}, {"tags": ["a"]}) is None
        and s33_validate({"name": "fixture", "inputSchema": length_schema}, {"tags": ["a", "b"]}) is None
        and "tags must have at least 1 items" in length_errs[0]
        and "tags must have at most 2 items" in length_errs[1]
        and "invalid schema for tags: minItems must be a non-negative integer" in length_errs[2]
        and "invalid schema for tags: maxItems must be a non-negative integer" in length_errs[3],
        length_errs,
    ))

    # 32. MCP schema uniqueItems rejects duplicates and malformed uniqueItems
    unique_schema = {
        "type": "object",
        "properties": {"tags": {"type": "array", "uniqueItems": True}},
        "required": ["tags"],
    }
    unique_false_schema = {
        "type": "object",
        "properties": {"tags": {"type": "array", "uniqueItems": False}},
        "required": ["tags"],
    }
    unique_errs = [
        s33_validate({"name": "fixture", "inputSchema": unique_schema}, {"tags": ["a", "a"]}) or "",
        s33_validate({"name": "fixture", "inputSchema": unique_schema}, {"tags": [True, True]}) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"tags": {"type": "array", "uniqueItems": "yes"}}}},
            {"tags": []},
        ) or "",
    ]
    checks.append((
        "mcp_schema_array_unique",
        s33_validate({"name": "fixture", "inputSchema": unique_schema}, {"tags": ["a", "b"]}) is None
        and s33_validate({"name": "fixture", "inputSchema": unique_schema}, {"tags": [True, 1]}) is None
        and s33_validate({"name": "fixture", "inputSchema": unique_false_schema}, {"tags": ["a", "a"]}) is None
        and "tags must contain unique items" in unique_errs[0]
        and "tags must contain unique items" in unique_errs[1]
        and "invalid schema for tags: uniqueItems must be a boolean" in unique_errs[2],
        unique_errs,
    ))

    # 33. MCP schema not rejects matching values, allows non-matching and rejects malformed/remote-ref not
    not_schema = {
        "type": "object",
        "properties": {"value": {"type": "string", "not": {"enum": ["no"]}}},
        "required": ["value"],
    }
    not_errs = [
        s33_validate({"name": "fixture", "inputSchema": not_schema}, {"value": "no"}) or "",
        s33_validate({"name": "fixture", "inputSchema": not_schema}, {"value": "ok"}) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"value": {"not": "string"}}}},
            {"value": "a"},
        ) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"value": {"not": {"$ref": "https://example.com/schema.json"}}}}},
            {"value": "a"},
        ) or "",
    ]
    checks.append((
        "mcp_schema_not",
        s33_validate({"name": "fixture", "inputSchema": not_schema}, {"value": "ok"}) is None
        and "value must not match the not schema" in not_errs[0]
        and not_errs[1] == ""
        and "invalid schema for value: not must be a schema object" in not_errs[2]
        and "unsupported schema reference: https://example.com/schema.json" in not_errs[3],
        not_errs,
    ))

    # 34. MCP schema if/then applies then only on matching condition and rejects malformed if
    if_then_schema = {
        "type": "object",
        "properties": {"value": {"if": {"type": "string"}, "then": {"minLength": 3}}},
        "required": ["value"],
    }
    if_then_errs = [
        s33_validate({"name": "fixture", "inputSchema": if_then_schema}, {"value": "ab"}) or "",
        s33_validate({"name": "fixture", "inputSchema": if_then_schema}, {"value": "abcd"}) or "",
        s33_validate({"name": "fixture", "inputSchema": if_then_schema}, {"value": 3}) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"value": {"if": "string"}}}},
            {"value": "a"},
        ) or "",
    ]
    checks.append((
        "mcp_schema_if_then",
        "value must be at least 3 characters" in if_then_errs[0]
        and if_then_errs[1] == ""
        and if_then_errs[2] == ""
        and "invalid schema for value: if must be a schema object" in if_then_errs[3],
        if_then_errs,
    ))

    # 35. MCP schema if/else applies else only on non-matching condition and returns branch errors
    if_else_schema = {
        "type": "object",
        "properties": {"kind": {"type": "string"}, "note": {"type": "string"}},
        "required": ["kind"],
        "if": {"properties": {"kind": {"enum": ["strict"]}}, "required": ["kind"]},
        "then": {"required": ["note"]},
        "else": {"required": ["note"], "properties": {"note": {"minLength": 2}}},
    }
    if_else_errs = [
        s33_validate({"name": "fixture", "inputSchema": if_else_schema}, {"kind": "strict"}) or "",
        s33_validate({"name": "fixture", "inputSchema": if_else_schema}, {"kind": "strict", "note": "ok"}) or "",
        s33_validate({"name": "fixture", "inputSchema": if_else_schema}, {"kind": "lax", "note": "x"}) or "",
        s33_validate({"name": "fixture", "inputSchema": if_else_schema}, {"kind": "lax", "note": "ok"}) or "",
    ]
    checks.append((
        "mcp_schema_if_else",
        "missing required argument: note" in if_else_errs[0]
        and if_else_errs[1] == ""
        and "note must be at least 2 characters" in if_else_errs[2]
        and if_else_errs[3] == "",
        if_else_errs,
    ))

    # 36. MCP schema conditional guards reject malformed then/else and ignore branches without if
    guard_errs = [
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"value": {"if": {"type": "string"}, "then": []}}}},
            {"value": "a"},
        ) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"value": {"then": []}}}},
            {"value": "a"},
        ) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"value": {"else": "string"}}}},
            {"value": 1},
        ) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"a": {"then": {"minLength": 10}}, "b": {"else": {"type": "integer"}}}}},
            {"a": "x", "b": "y"},
        ) or "",
    ]
    checks.append((
        "mcp_schema_conditional_guard",
        "invalid schema for value: then must be a schema object" in guard_errs[0]
        and "invalid schema for value: then must be a schema object" in guard_errs[1]
        and "invalid schema for value: else must be a schema object" in guard_errs[2]
        and guard_errs[3] == "",
        guard_errs,
    ))

# 37. MCP schema tuple items validate each index and allow extra elements
    tuple_schema = {
        "type": "object",
        "properties": {
            "pair": {
                "type": "array",
                "items": [
                    {"type": "string", "minLength": 2},
                    {"type": "integer", "minimum": 1},
                ],
            }
        },
        "required": ["pair"],
    }
    tuple_errs = [
        s33_validate({"name": "fixture", "inputSchema": tuple_schema}, {"pair": ["x", 2]}) or "",
        s33_validate({"name": "fixture", "inputSchema": tuple_schema}, {"pair": ["id", 0]}) or "",
        s33_validate({"name": "fixture", "inputSchema": tuple_schema}, {"pair": [1, 2]}) or "",
    ]
    checks.append((
        "mcp_schema_tuple_items",
        s33_validate({"name": "fixture", "inputSchema": tuple_schema}, {"pair": ["id", 2]}) is None
        and s33_validate({"name": "fixture", "inputSchema": tuple_schema}, {"pair": ["id", 2, "extra"]}) is None
        and "pair[0] must be at least 2 characters" in tuple_errs[0]
        and "pair[1] must be >= 1" in tuple_errs[1]
        and "pair[0] must be string" in tuple_errs[2],
        tuple_errs,
    ))

    # 38. MCP schema tuple shape rejects empty tuple, non-schema element, scalar items and remote refs
    tuple_shape_errs = [
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"pair": {"type": "array", "items": []}}}},
            {"pair": []},
        ) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"pair": {"type": "array", "items": [{"type": "string"}, "bad"]}}}},
            {"pair": ["ok"]},
        ) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"pair": {"type": "array", "items": "string"}}}},
            {"pair": ["ok"]},
        ) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"pair": {"type": "array", "items": [{"$ref": "https://example.com/schema.json"}]}}}},
            {"pair": ["ok"]},
        ) or "",
    ]
    checks.append((
        "mcp_schema_tuple_shape",
        "invalid schema for pair: items tuple must be a non-empty list of schema objects" in tuple_shape_errs[0]
        and "invalid schema for pair: items tuple must contain schema objects" in tuple_shape_errs[1]
        and "invalid schema for pair: items must be a schema object" in tuple_shape_errs[2]
        and "unsupported schema reference: https://example.com/schema.json" in tuple_shape_errs[3],
        tuple_shape_errs,
    ))

    # 39. MCP schema patternProperties validate matching keys, overlap with properties and reject unknown keys
    pattern_schema = {
        "type": "object",
        "properties": {"name": {"type": "string"}},
        "patternProperties": {
            "^x_": {"type": "string", "minLength": 2},
            "^n_": {"type": "integer", "minimum": 1},
        },
        "additionalProperties": False,
    }
    overlap_schema = {
        "type": "object",
        "properties": {"x_a": {"type": "string"}},
        "patternProperties": {"^x_": {"minLength": 2}, "a$": {"minLength": 3}},
        "additionalProperties": False,
    }
    pattern_errs = [
        s33_validate({"name": "fixture", "inputSchema": pattern_schema}, {"x_a": "a"}) or "",
        s33_validate({"name": "fixture", "inputSchema": pattern_schema}, {"n_b": 0}) or "",
        s33_validate({"name": "fixture", "inputSchema": pattern_schema}, {"n_b": "2"}) or "",
        s33_validate({"name": "fixture", "inputSchema": pattern_schema}, {"other": 1}) or "",
        s33_validate({"name": "fixture", "inputSchema": overlap_schema}, {"x_a": "ab"}) or "",
    ]
    checks.append((
        "mcp_schema_pattern_properties",
        s33_validate({"name": "fixture", "inputSchema": pattern_schema}, {"name": "ok", "x_a": "ab", "n_b": 2}) is None
        and "x_a must be at least 2 characters" in pattern_errs[0]
        and "n_b must be >= 1" in pattern_errs[1]
        and "n_b must be integer" in pattern_errs[2]
        and "unknown argument: other" in pattern_errs[3]
        and "x_a must be at least 3 characters" in pattern_errs[4],
        pattern_errs,
    ))

    # 40. MCP schema pattern guards reject malformed patternProperties, invalid regex, non-schema values and remote refs
    pattern_guard_errs = [
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"obj": {"patternProperties": []}}}},
            {"obj": {}},
        ) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"obj": {"patternProperties": {"[": {"type": "string"}}}}}},
            {"obj": {"x": "a"}},
        ) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"obj": {"patternProperties": {"^x": "string"}}}}},
            {"obj": {"x": "a"}},
        ) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"obj": {"patternProperties": {"^x": {"$ref": "https://example.com/schema.json"}}}}}},
            {"obj": {"x": "a"}},
        ) or "",
    ]
    checks.append((
        "mcp_schema_pattern_guard",
        "invalid schema for obj: patternProperties must be an object" in pattern_guard_errs[0]
        and "invalid schema for obj: patternProperties pattern must be a valid regex" in pattern_guard_errs[1]
        and "invalid schema for obj: patternProperties values must be schema objects" in pattern_guard_errs[2]
        and "unsupported schema reference: https://example.com/schema.json" in pattern_guard_errs[3],
        pattern_guard_errs,
    ))

    # 41. MCP schema additionalItems enforces false/true/schema tails on tuple items with positional labels
    closed_tail_schema = {
        "type": "object",
        "properties": {
            "pair": {
                "type": "array",
                "items": [{"type": "string"}, {"type": "integer"}],
                "additionalItems": False,
            }
        },
    }
    typed_tail_schema = {
        "type": "object",
        "properties": {
            "pair": {
                "type": "array",
                "items": [{"type": "string"}, {"type": "integer"}],
                "additionalItems": {"type": "boolean"},
            }
        },
    }
    additional_items_errs = [
        s33_validate({"name": "fixture", "inputSchema": closed_tail_schema}, {"pair": ["id", 2, 3]}) or "",
        s33_validate({"name": "fixture", "inputSchema": typed_tail_schema}, {"pair": ["id", 2, "yes"]}) or "",
        s33_validate({"name": "fixture", "inputSchema": typed_tail_schema}, {"pair": ["id", 2, True, 1]}) or "",
    ]
    checks.append((
        "mcp_schema_additional_items",
        s33_validate({"name": "fixture", "inputSchema": closed_tail_schema}, {"pair": ["id", 2]}) is None
        and s33_validate({"name": "fixture", "inputSchema": typed_tail_schema}, {"pair": ["id", 2, True, False]}) is None
        and s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"pair": {"type": "array", "items": [{"type": "string"}], "additionalItems": True}}}},
            {"pair": ["id", "extra"]},
        ) is None
        and "pair must not contain additional items" in additional_items_errs[0]
        and "pair[2] must be boolean" in additional_items_errs[1]
        and "pair[3] must be boolean" in additional_items_errs[2],
        additional_items_errs,
    ))

    # 42. MCP schema additionalItems guards reject malformed tuple tails, ignore non-tuple items and propagate remote refs
    additional_items_guard_errs = [
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"pair": {"type": "array", "items": [{"type": "string"}], "additionalItems": "yes"}}}},
            {"pair": ["id"]},
        ) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"pair": {"type": "array", "items": [{"type": "string"}], "additionalItems": {"$ref": "https://example.com/schema.json"}}}}},
            {"pair": ["id", "extra"]},
        ) or "",
    ]
    checks.append((
        "mcp_schema_additional_items_guard",
        "invalid schema for pair: additionalItems must be a boolean or schema object" in additional_items_guard_errs[0]
        and "unsupported schema reference: https://example.com/schema.json" in additional_items_guard_errs[1]
        and "invalid schema for pair: additionalItems must be a boolean or schema object" in (s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"pair": {"type": "array", "items": {"type": "string"}, "additionalItems": "ignored"}}}},
            {"pair": ["a", "b"]},
        ) or "")
        and "invalid schema for pair: additionalItems must be a boolean or schema object" in (s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"pair": {"type": "array", "additionalItems": "ignored"}}}},
            {"pair": ["a", "b"]},
        ) or ""),
        additional_items_guard_errs,
    ))

    # 43. MCP schema additionalProperties validates unmatched keys while honoring properties/patternProperties matches
    additional_props_schema = {
        "type": "object",
        "properties": {"name": {"type": "string"}},
        "patternProperties": {"^x_": {"type": "string", "minLength": 2}},
        "additionalProperties": {"type": "integer", "minimum": 1},
    }
    additional_props_errs = [
        s33_validate({"name": "fixture", "inputSchema": additional_props_schema}, {"count": "3"}) or "",
        s33_validate({"name": "fixture", "inputSchema": additional_props_schema}, {"count": 0}) or "",
        s33_validate({"name": "fixture", "inputSchema": additional_props_schema}, {"name": 1}) or "",
    ]
    checks.append((
        "mcp_schema_additional_properties",
        s33_validate({"name": "fixture", "inputSchema": additional_props_schema}, {"name": "ok", "x_a": "ab", "count": 3}) is None
        and s33_validate({"name": "fixture", "inputSchema": additional_props_schema}, {"name": "ok", "x_a": "ab"}) is None
        and s33_validate({"name": "fixture", "inputSchema": additional_props_schema}, {"name": "ok", "extra": 1}) is None
        and "count must be integer" in additional_props_errs[0]
        and "count must be >= 1" in additional_props_errs[1]
        and "name must be string" in additional_props_errs[2],
        additional_props_errs,
    ))

    # 44. MCP schema additionalProperties guards reject malformed shapes, support standalone keyword and propagate remote refs
    standalone_additional = {"additionalProperties": {"type": "string", "minLength": 2}}
    additional_props_guard_errs = [
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"obj": {"additionalProperties": ["bad"]}}}},
            {"obj": {"a": 1}},
        ) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"obj": {"additionalProperties": {"$ref": "https://example.com/schema.json"}}}}},
            {"obj": {"a": 1}},
        ) or "",
        s33_validate({"name": "fixture", "inputSchema": standalone_additional}, {"a": "x"}) or "",
    ]
    checks.append((
        "mcp_schema_additional_properties_guard",
        "invalid schema for obj: additionalProperties must be a boolean or schema object" in additional_props_guard_errs[0]
        and "unsupported schema reference: https://example.com/schema.json" in additional_props_guard_errs[1]
        and "a must be at least 2 characters" in additional_props_guard_errs[2]
        and s33_validate({"name": "fixture", "inputSchema": standalone_additional}, {"a": "ab"}) is None
        and "unknown argument: other" in (
            s33_validate(
                {"name": "fixture", "inputSchema": {"type": "object", "properties": {"name": {"type": "string"}}, "additionalProperties": False}},
                {"other": 1},
            ) or ""
        ),
        additional_props_guard_errs,
    ))

    # 45. MCP schema dependentRequired enforces dependency only when trigger key is present
    dep_schema = {
        "type": "object",
        "properties": {"card": {"type": "string"}, "billing": {"type": "string"}},
        "dependentRequired": {"card": ["billing"]},
    }
    dep_errs = [
        s33_validate({"name": "fixture", "inputSchema": dep_schema}, {"card": "4242"}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"dependentRequired": {"card": ["billing"]}}}, {"card": "4242"}) or "",
    ]
    checks.append((
        "mcp_schema_dependent_required",
        "missing dependent required argument: billing" in dep_errs[0]
        and "missing dependent required argument: billing" in dep_errs[1]
        and s33_validate({"name": "fixture", "inputSchema": dep_schema}, {"billing": "addr"}) is None
        and s33_validate({"name": "fixture", "inputSchema": dep_schema}, {"card": "4242", "billing": "addr"}) is None
        and s33_validate({"name": "fixture", "inputSchema": {"dependentRequired": {"card": []}}}, {"card": "4242"}) is None,
        dep_errs,
    ))

    # 46. MCP schema dependentRequired guards reject malformed shapes and ignore non-object values
    dep_guard_errs = [
        s33_validate({"name": "fixture", "inputSchema": {"dependentRequired": ["card"]}}, {"card": "4242"}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"dependentRequired": {"card": "billing"}}}, {"card": "4242"}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"dependentRequired": {"card": [1]}}}, {"card": "4242"}) or "",
    ]
    checks.append((
        "mcp_schema_dependent_required_guard",
        "invalid schema for arguments: dependentRequired must be an object" in dep_guard_errs[0]
        and "invalid schema for arguments: dependentRequired values must be lists of strings" in dep_guard_errs[1]
        and "invalid schema for arguments: dependentRequired values must be lists of strings" in dep_guard_errs[2]
        and s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"obj": {"dependentRequired": {"a": ["b"]}}}}},
            {"obj": "not-an-object"},
        ) is None
        and s33_validate({"name": "fixture", "inputSchema": {"dependentRequired": {"card": ["billing"]}}}, {"other": 1}) is None,
        dep_guard_errs,
    ))

    # 47. MCP schema propertyNames validates every key name with a labelled property name error
    name_schema = {"type": "object", "propertyNames": {"type": "string", "pattern": "^[a-z_]+$"}}
    name_errs = [
        s33_validate({"name": "fixture", "inputSchema": name_schema}, {"Bad Key": 1}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"type": "object", "properties": {"Bad Key": {"type": "integer"}}, "propertyNames": {"type": "string", "pattern": "^[a-z_]+$"}}}, {"Bad Key": 1}) or "",
    ]
    checks.append((
        "mcp_schema_property_names",
        "property name 'Bad Key' must match pattern: ^[a-z_]+$" in name_errs[0]
        and "property name 'Bad Key' must match pattern: ^[a-z_]+$" in name_errs[1]
        and s33_validate({"name": "fixture", "inputSchema": name_schema}, {"good_key": 1}) is None,
        name_errs,
    ))

    # 48. MCP schema propertyNames guards reject malformed shapes, standalone keyword and remote refs
    name_guard_errs = [
        s33_validate({"name": "fixture", "inputSchema": {"propertyNames": ["bad"]}}, {"a": 1}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"propertyNames": {"$ref": "https://example.com/schema.json"}}}, {"a": 1}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"propertyNames": {"type": "string", "minLength": 2}}}, {"a": 1}) or "",
    ]
    checks.append((
        "mcp_schema_property_names_guard",
        "invalid schema for arguments: propertyNames must be a schema object" in name_guard_errs[0]
        and "unsupported schema reference: https://example.com/schema.json" in name_guard_errs[1]
        and "property name 'a' must be at least 2 characters" in name_guard_errs[2]
        and s33_validate({"name": "fixture", "inputSchema": {"propertyNames": {"type": "string", "minLength": 2}}}, {"ab": 1}) is None
        and "invalid schema for obj: propertyNames must be a schema object" in (s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"obj": {"propertyNames": ["ignored"]}}}},
            {"obj": "not-an-object"},
        ) or ""),
        name_guard_errs,
    ))

    # 49. MCP schema contains requires at least one matching element and rejects empty arrays
    contains_schema = {"type": "array", "contains": {"type": "integer", "minimum": 10}}
    contains_errs = [
        s33_validate({"name": "fixture", "inputSchema": contains_schema}, [1, 2]) or "",
        s33_validate({"name": "fixture", "inputSchema": contains_schema}, []) or "",
        s33_validate({"name": "fixture", "inputSchema": {"type": "object", "properties": {"items": {"type": "array", "contains": {"type": "integer"}}}}}, {"items": ["x"]}) or "",
    ]
    checks.append((
        "mcp_schema_contains",
        "arguments must contain at least one matching item" in contains_errs[0]
        and "arguments must contain at least one matching item" in contains_errs[1]
        and "items must contain at least one matching item" in contains_errs[2]
        and s33_validate({"name": "fixture", "inputSchema": contains_schema}, [1, 10, 2]) is None
        and s33_validate({"name": "fixture", "inputSchema": {"contains": {"type": "string", "pattern": "^ok"}}}, ["no", "ok!"]) is None,
        contains_errs,
    ))

    # 50. MCP schema contains guards reject malformed shapes, ignore non-arrays and propagate remote refs
    contains_guard_errs = [
        s33_validate({"name": "fixture", "inputSchema": {"contains": "bad"}}, [1]) or "",
        s33_validate({"name": "fixture", "inputSchema": {"contains": {"$ref": "https://example.com/schema.json"}}}, [1]) or "",
    ]
    checks.append((
        "mcp_schema_contains_guard",
        "invalid schema for arguments: contains must be a schema object" in contains_guard_errs[0]
        and "unsupported schema reference: https://example.com/schema.json" in contains_guard_errs[1]
        and "invalid schema for obj: contains must be a schema object" in (s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"obj": {"contains": ["ignored"]}}}},
            {"obj": "not-an-array"},
        ) or ""),
        contains_guard_errs,
    ))

    # 51. MCP schema dependentSchemas applies subschema to whole object only when trigger key is present
    dependent_schemas_schema = {
        "type": "object",
        "properties": {"card": {"type": "string"}, "billing": {"type": "string"}},
        "dependentSchemas": {
            "card": {"required": ["billing"], "properties": {"billing": {"type": "string", "minLength": 2}}}
        },
    }
    dependent_schemas_errs = [
        s33_validate({"name": "fixture", "inputSchema": dependent_schemas_schema}, {"card": "4242"}) or "",
        s33_validate({"name": "fixture", "inputSchema": dependent_schemas_schema}, {"card": "4242", "billing": "x"}) or "",
        s33_validate(
            {
                "name": "fixture",
                "inputSchema": {
                    "dependentSchemas": {
                        "b": {"required": ["b_dep"]},
                        "a": {"required": ["a_dep"]},
                    }
                },
            },
            {"a": 1, "b": 2},
        ) or "",
    ]
    checks.append((
        "mcp_schema_dependent_schemas",
        "missing required argument: billing" in dependent_schemas_errs[0]
        and "billing must be at least 2 characters" in dependent_schemas_errs[1]
        and "missing required argument: a_dep" in dependent_schemas_errs[2]
        and s33_validate({"name": "fixture", "inputSchema": dependent_schemas_schema}, {"billing": "addr"}) is None
        and s33_validate({"name": "fixture", "inputSchema": dependent_schemas_schema}, {"card": "4242", "billing": "addr"}) is None
        and s33_validate({"name": "fixture", "inputSchema": {"dependentSchemas": {"card": {"required": ["billing"]}}}}, {"other": 1}) is None,
        dependent_schemas_errs,
    ))

    # 52. MCP schema dependentSchemas guards reject malformed shapes, ignore non-objects and propagate remote refs
    dependent_schemas_guard_errs = [
        s33_validate({"name": "fixture", "inputSchema": {"dependentSchemas": ["card"]}}, {"card": "4242"}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"dependentSchemas": {"card": "billing"}}}, {"card": "4242"}) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"dependentSchemas": {"card": {"$ref": "https://example.com/schema.json"}}}},
            {"card": "4242"},
        ) or "",
    ]
    checks.append((
        "mcp_schema_dependent_schemas_guard",
        "invalid schema for arguments: dependentSchemas must be an object" in dependent_schemas_guard_errs[0]
        and "invalid schema for arguments: dependentSchemas values must be schema objects" in dependent_schemas_guard_errs[1]
        and "unsupported schema reference: https://example.com/schema.json" in dependent_schemas_guard_errs[2]
        and "invalid schema for obj: dependentSchemas must be an object" in (s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"obj": {"dependentSchemas": ["ignored"]}}}},
            {"obj": "not-an-object"},
        ) or ""),
        dependent_schemas_guard_errs,
    ))

    # 53. MCP schema minContains enforces minimum matching count including min=0 and default min=1 message
    min_contains_schema = {
        "type": "array",
        "contains": {"type": "integer", "minimum": 10},
        "minContains": 2,
    }
    min_contains_errs = [
        s33_validate({"name": "fixture", "inputSchema": min_contains_schema}, [10, 1]) or "",
        s33_validate({"name": "fixture", "inputSchema": {"contains": {"type": "integer", "minimum": 10}}}, [1]) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"items": {"type": "array", "contains": {"type": "integer"}, "minContains": 2}}}},
            {"items": [1, "x"]},
        ) or "",
    ]
    checks.append((
        "mcp_schema_contains_min",
        "arguments must contain at least 2 matching items" in min_contains_errs[0]
        and "arguments must contain at least one matching item" in min_contains_errs[1]
        and "items must contain at least 2 matching items" in min_contains_errs[2]
        and s33_validate({"name": "fixture", "inputSchema": min_contains_schema}, [10, 11, 1]) is None
        and s33_validate({"name": "fixture", "inputSchema": {"contains": {"type": "integer"}, "minContains": 0}}, []) is None
        and s33_validate({"name": "fixture", "inputSchema": {"contains": {"type": "integer"}, "minContains": 0}}, [1, 2]) is None,
        min_contains_errs,
    ))

    # 54. MCP schema minContains guards reject malformed bounds, min>max, ignore without contains and propagate remote refs
    min_contains_guard_errs = [
        s33_validate({"name": "fixture", "inputSchema": {"contains": {"type": "integer"}, "minContains": -1}}, []) or "",
        s33_validate({"name": "fixture", "inputSchema": {"contains": {"type": "integer"}, "minContains": True}}, []) or "",
        s33_validate({"name": "fixture", "inputSchema": {"contains": {"type": "integer"}, "minContains": 3, "maxContains": 2}}, []) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"contains": {"$ref": "https://example.com/schema.json"}, "minContains": 2}},
            [1],
        ) or "",
    ]
    checks.append((
        "mcp_schema_contains_min_guard",
        "invalid schema for arguments: minContains must be a non-negative integer" in min_contains_guard_errs[0]
        and "invalid schema for arguments: minContains must be a non-negative integer" in min_contains_guard_errs[1]
        and "invalid schema for arguments: minContains must not exceed maxContains" in min_contains_guard_errs[2]
        and "unsupported schema reference: https://example.com/schema.json" in min_contains_guard_errs[3]
        and "invalid schema for arguments: minContains must be a non-negative integer" in (s33_validate({"name": "fixture", "inputSchema": {"minContains": "ignored"}}, []) or "")
        and s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"obj": {"contains": {"type": "integer"}, "minContains": 2}}}},
            {"obj": "not-an-array"},
        ) is None,
        min_contains_guard_errs,
    ))

    # 55. MCP schema maxContains enforces maximum matching count including max=0 and error naming
    max_contains_schema = {
        "type": "array",
        "contains": {"type": "integer", "minimum": 10},
        "maxContains": 2,
    }
    max_contains_errs = [
        s33_validate({"name": "fixture", "inputSchema": max_contains_schema}, [10, 11, 12]) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"contains": {"type": "integer"}, "minContains": 0, "maxContains": 0}},
            [10],
        ) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"items": {"type": "array", "contains": {"type": "integer"}, "maxContains": 1}}}},
            {"items": [1, 2]},
        ) or "",
    ]
    checks.append((
        "mcp_schema_contains_max",
        "arguments must contain at most 2 matching items" in max_contains_errs[0]
        and "arguments must contain at most 0 matching items" in max_contains_errs[1]
        and "items must contain at most 1 matching items" in max_contains_errs[2]
        and s33_validate({"name": "fixture", "inputSchema": max_contains_schema}, [10, 11, 1]) is None
        and s33_validate({"name": "fixture", "inputSchema": {"contains": {"type": "integer"}, "minContains": 0, "maxContains": 0}}, ["x"]) is None,
        max_contains_errs,
    ))

    # 56. MCP schema maxContains guards reject malformed bounds, min>max, ignore without contains and non-arrays
    max_contains_guard_errs = [
        s33_validate({"name": "fixture", "inputSchema": {"contains": {"type": "integer"}, "maxContains": -1}}, []) or "",
        s33_validate({"name": "fixture", "inputSchema": {"contains": {"type": "integer"}, "maxContains": "2"}}, []) or "",
        s33_validate({"name": "fixture", "inputSchema": {"contains": {"type": "integer"}, "minContains": 2, "maxContains": 1}}, []) or "",
    ]
    checks.append((
        "mcp_schema_contains_max_guard",
        "invalid schema for arguments: maxContains must be a non-negative integer" in max_contains_guard_errs[0]
        and "invalid schema for arguments: maxContains must be a non-negative integer" in max_contains_guard_errs[1]
        and "invalid schema for arguments: minContains must not exceed maxContains" in max_contains_guard_errs[2]
        and "invalid schema for arguments: maxContains must be a non-negative integer" in (s33_validate({"name": "fixture", "inputSchema": {"maxContains": "ignored"}}, []) or "")
        and s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"obj": {"contains": {"type": "integer"}, "maxContains": 1}}}},
            {"obj": "not-an-array"},
        ) is None,
        max_contains_guard_errs,
    ))

# 57. MCP schema prefixItems validates leading positions and applies items schema only to tail elements
    prefix_positional = {
        "type": "array",
        "prefixItems": [{"type": "string"}, {"type": "integer"}],
    }
    prefix_tail = {
        "type": "array",
        "prefixItems": [{"type": "string"}],
        "items": {"type": "integer"},
    }
    prefix_errs = [
        s33_validate({"name": "fixture", "inputSchema": prefix_positional}, [1]) or "",
        s33_validate({"name": "fixture", "inputSchema": prefix_positional}, ["a", "b"]) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"pair": prefix_positional}}},
            {"pair": ["a", "b"]},
        ) or "",
        s33_validate({"name": "fixture", "inputSchema": prefix_tail}, ["a", 1, "x"]) or "",
        s33_validate({"name": "fixture", "inputSchema": prefix_tail}, [1]) or "",
        s33_validate(
            {
                "name": "fixture",
                "inputSchema": {"type": "array", "prefixItems": [{"type": "string"}], "contains": {"type": "integer"}, "minContains": 1},
            },
            ["a", "b"],
        ) or "",
    ]
    checks.append((
        "mcp_schema_prefix_items",
        "arguments[0] must be string" in prefix_errs[0]
        and "arguments[1] must be integer" in prefix_errs[1]
        and "pair[1] must be integer" in prefix_errs[2]
        and "arguments[2] must be integer" in prefix_errs[3]
        and "arguments[0] must be string" in prefix_errs[4]
        and "arguments must contain at least one matching item" in prefix_errs[5]
        and s33_validate({"name": "fixture", "inputSchema": prefix_positional}, ["a", 1, True]) is None
        and s33_validate({"name": "fixture", "inputSchema": prefix_positional}, ["a"]) is None
        and s33_validate({"name": "fixture", "inputSchema": prefix_tail}, ["a", 1, 2]) is None
        and s33_validate({"name": "fixture", "inputSchema": prefix_tail}, []) is None,
        prefix_errs,
    ))

    # 58. MCP schema prefixItems guards reject malformed shapes, tuple-item conflicts and propagate remote refs
    prefix_guard_errs = [
        s33_validate({"name": "fixture", "inputSchema": {"prefixItems": []}}, ["a"]) or "",
        s33_validate({"name": "fixture", "inputSchema": {"prefixItems": "ignored"}}, ["a"]) or "",
        s33_validate({"name": "fixture", "inputSchema": {"prefixItems": [{"type": "string"}, "ignored"]}}, ["a"]) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"prefixItems": [{"type": "string"}], "items": [{"type": "integer"}]}},
            ["a"],
        ) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"prefixItems": [{"$ref": "https://example.com/schema.json"}]}},
            ["a"],
        ) or "",
    ]
    checks.append((
        "mcp_schema_prefix_items_guard",
        "invalid schema for arguments: prefixItems must be a non-empty list of schema objects" in prefix_guard_errs[0]
        and "invalid schema for arguments: prefixItems must be a non-empty list of schema objects" in prefix_guard_errs[1]
        and "invalid schema for arguments: prefixItems must contain schema objects" in prefix_guard_errs[2]
        and "invalid schema for arguments: prefixItems cannot be combined with tuple items" in prefix_guard_errs[3]
        and "unsupported schema reference: https://example.com/schema.json" in prefix_guard_errs[4]
        and "invalid schema for obj: prefixItems must contain schema objects" in (s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"obj": {"prefixItems": ["ignored"]}}}},
            {"obj": "not-an-array"},
        ) or ""),
        prefix_guard_errs,
    ))

    # 59. MCP schema patternRequired requires a matching property per pattern in declared order
    pattern_schema = {
        "type": "object",
        "properties": {"name": {"type": "string"}, "nickname": {"type": "string"}},
        "patternRequired": ["^nick", "^name"],
    }
    pattern_errs = [
        s33_validate({"name": "fixture", "inputSchema": pattern_schema}, {"name": "a"}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"patternRequired": ["^a", "^b"]}}, {"a": 1}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"patternRequired": ["^a", "^b"]}}, {"c": 1}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"patternRequired": ["^user"]}}, {"superuser": 1}) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"required": ["target"], "patternRequired": ["^nick"]}},
            {"name": "a"},
        ) or "",
        s33_validate(
            {
                "name": "fixture",
                "inputSchema": {"properties": {"a": {"type": "integer"}}, "patternRequired": ["^b"]},
            },
            {"a": "bad"},
        ) or "",
    ]
    checks.append((
        "mcp_schema_pattern_required",
        "arguments must contain a property matching pattern: ^nick" in pattern_errs[0]
        and "arguments must contain a property matching pattern: ^b" in pattern_errs[1]
        and "arguments must contain a property matching pattern: ^a" in pattern_errs[2]
        and "arguments must contain a property matching pattern: ^user" in pattern_errs[3]
        and "missing required argument: target" in pattern_errs[4]
        and "a must be integer" in pattern_errs[5]
        and s33_validate({"name": "fixture", "inputSchema": pattern_schema}, {"name": "a", "nickname": "b"}) is None
        and s33_validate({"name": "fixture", "inputSchema": {"patternRequired": ["id$"]}}, {"user_id": 1}) is None
        and s33_validate({"name": "fixture", "inputSchema": {"patternRequired": ["^a"]}}, {"alpha": 1, "beta": 2}) is None,
        pattern_errs,
    ))

    # 60. MCP schema patternRequired guards reject malformed patterns, invalid regex, ignore non-objects and propagate remote refs
    pattern_guard_errs = [
        s33_validate({"name": "fixture", "inputSchema": {"patternRequired": []}}, {}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"patternRequired": "ignored"}}, {}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"patternRequired": ["^a", 123]}}, {"a": 1}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"patternRequired": ["("]}}, {"a": 1}) or "",
        s33_validate(
            {
                "name": "fixture",
                "inputSchema": {
                    "properties": {"a": {"$ref": "https://example.com/schema.json"}},
                    "patternRequired": ["^a"],
                },
            },
            {"a": 1},
        ) or "",
    ]
    checks.append((
        "mcp_schema_pattern_required_guard",
        "invalid schema for arguments: patternRequired must be a non-empty list of regex strings" in pattern_guard_errs[0]
        and "invalid schema for arguments: patternRequired must be a non-empty list of regex strings" in pattern_guard_errs[1]
        and "invalid schema for arguments: patternRequired values must be regex strings" in pattern_guard_errs[2]
        and "invalid schema for arguments: patternRequired pattern must be a valid regex" in pattern_guard_errs[3]
        and "unsupported schema reference: https://example.com/schema.json" in pattern_guard_errs[4]
        and "invalid schema for obj: patternRequired pattern must be a valid regex" in (s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"obj": {"patternRequired": ["("]}}}},
            {"obj": "not-an-object"},
        ) or ""),
        pattern_guard_errs,
    ))

    # 61. MCP schema minProperties enforces minimum object property count with labelled errors
    min_prop_schema = {"type": "object", "minProperties": 2}
    min_prop_errs = [
        s33_validate({"name": "fixture", "inputSchema": min_prop_schema}, {"a": 1}) or "",
        s33_validate({"name": "fixture", "inputSchema": min_prop_schema}, {}) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"payload": min_prop_schema}}},
            {"payload": {"a": 1}},
        ) or "",
    ]
    checks.append((
        "mcp_schema_min_properties",
        "arguments must have at least 2 properties" in min_prop_errs[0]
        and "arguments must have at least 2 properties" in min_prop_errs[1]
        and "payload must have at least 2 properties" in min_prop_errs[2]
        and s33_validate({"name": "fixture", "inputSchema": min_prop_schema}, {"a": 1, "b": 2}) is None
        and s33_validate({"name": "fixture", "inputSchema": min_prop_schema}, {"a": 1, "b": 2, "c": 3}) is None
        and s33_validate({"name": "fixture", "inputSchema": {"minProperties": 0}}, {}) is None,
        min_prop_errs,
    ))

    # 62. MCP schema minProperties guards reject malformed bounds, bools, ignore non-objects and check shape before required
    min_prop_guard_errs = [
        s33_validate({"name": "fixture", "inputSchema": {"minProperties": -1}}, {"a": 1}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"minProperties": "2"}}, {"a": 1}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"minProperties": True}}, {"a": 1}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"minProperties": 1.5}}, {"a": 1}) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"required": ["target"], "minProperties": -1}},
            {"a": 1},
        ) or "",
    ]
    checks.append((
        "mcp_schema_min_properties_guard",
        all("invalid schema for arguments: minProperties must be a non-negative integer" in e for e in min_prop_guard_errs)
        and "missing required argument: target" in (
            s33_validate(
                {"name": "fixture", "inputSchema": {"required": ["target"], "minProperties": 2}},
                {"a": 1},
            ) or ""
        )
        and "invalid schema for obj: minProperties must be a non-negative integer" in (s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"obj": {"minProperties": "bad"}}}},
            {"obj": "not-an-object"},
        ) or "")
        and "invalid schema for arguments: minProperties must be a non-negative integer" in (s33_validate({"name": "fixture", "inputSchema": {"minProperties": "bad"}}, "not-an-object") or ""),
        min_prop_guard_errs,
    ))

    # 63. MCP schema maxProperties enforces maximum object property count and min-before-max ordering
    max_prop_schema = {"type": "object", "maxProperties": 2}
    max_prop_errs = [
        s33_validate({"name": "fixture", "inputSchema": max_prop_schema}, {"a": 1, "b": 2, "c": 3}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"maxProperties": 0}}, {"a": 1}) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"payload": {"maxProperties": 1}}}},
            {"payload": {"a": 1, "b": 2}},
        ) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"minProperties": 2, "maxProperties": 1}},
            {},
        ) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"minProperties": 2, "maxProperties": 1}},
            {"a": 1, "b": 2},
        ) or "",
    ]
    checks.append((
        "mcp_schema_max_properties",
        "arguments must have at most 2 properties" in max_prop_errs[0]
        and "arguments must have at most 0 properties" in max_prop_errs[1]
        and "payload must have at most 1 properties" in max_prop_errs[2]
        and "arguments must have at least 2 properties" in max_prop_errs[3]
        and "arguments must have at most 1 properties" in max_prop_errs[4]
        and s33_validate({"name": "fixture", "inputSchema": max_prop_schema}, {"a": 1}) is None
        and s33_validate({"name": "fixture", "inputSchema": max_prop_schema}, {"a": 1, "b": 2}) is None
        and s33_validate({"name": "fixture", "inputSchema": {"maxProperties": 0}}, {}) is None,
        max_prop_errs,
    ))

    # 64. MCP schema maxProperties guards reject malformed bounds, ignore non-objects and propagate remote refs
    max_prop_guard_errs = [
        s33_validate({"name": "fixture", "inputSchema": {"maxProperties": -1}}, {"a": 1}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"maxProperties": "2"}}, {"a": 1}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"maxProperties": True}}, {"a": 1}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"maxProperties": 1.5}}, {"a": 1}) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"required": ["target"], "maxProperties": "bad"}},
            {"a": 1},
        ) or "",
        s33_validate(
            {
                "name": "fixture",
                "inputSchema": {
                    "maxProperties": 1,
                    "properties": {"a": {"$ref": "https://example.com/schema.json"}},
                },
            },
            {"a": 1},
        ) or "",
    ]
    checks.append((
        "mcp_schema_max_properties_guard",
        all("invalid schema for arguments: maxProperties must be a non-negative integer" in e for e in max_prop_guard_errs[:5])
        and "unsupported schema reference: https://example.com/schema.json" in max_prop_guard_errs[5]
        and "invalid schema for obj: maxProperties must be a non-negative integer" in (s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"obj": {"maxProperties": "bad"}}}},
            {"obj": "not-an-object"},
        ) or "")
        and "invalid schema for arguments: maxProperties must be a non-negative integer" in (s33_validate({"name": "fixture", "inputSchema": {"maxProperties": "bad"}}, "not-an-object") or ""),
        max_prop_guard_errs,
    ))

    # 65. MCP schema numeric bounds enforce inclusive minimum/maximum and strict exclusiveMinimum/exclusiveMaximum with labelled errors
    bounds_schema = {"type": "number", "minimum": 1.5, "maximum": 3.5}
    exclusive_schema = {"type": "number", "exclusiveMinimum": 1, "exclusiveMaximum": 3}
    bounds_errs = [
        s33_validate({"name": "fixture", "inputSchema": bounds_schema}, 1.4) or "",
        s33_validate({"name": "fixture", "inputSchema": bounds_schema}, 3.6) or "",
        s33_validate({"name": "fixture", "inputSchema": exclusive_schema}, 1) or "",
        s33_validate({"name": "fixture", "inputSchema": exclusive_schema}, 3) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"amount": {"minimum": 2}}}},
            {"amount": 1},
        ) or "",
    ]
    checks.append((
        "mcp_schema_numeric_bounds",
        "arguments must be >= 1.5" in bounds_errs[0]
        and "arguments must be <= 3.5" in bounds_errs[1]
        and "arguments must be > 1" in bounds_errs[2]
        and "arguments must be < 3" in bounds_errs[3]
        and "amount must be >= 2" in bounds_errs[4]
        and s33_validate({"name": "fixture", "inputSchema": bounds_schema}, 1.5) is None
        and s33_validate({"name": "fixture", "inputSchema": bounds_schema}, 3.5) is None
        and s33_validate({"name": "fixture", "inputSchema": exclusive_schema}, 1.1) is None
        and s33_validate({"name": "fixture", "inputSchema": exclusive_schema}, 2.9) is None,
        bounds_errs,
    ))

    # 66. MCP schema numeric bounds guards reject malformed bounds, ignore non-numbers, check shape before values and keep fixed first-error order
    bounds_guard_errs = []
    for keyword in ("minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum"):
        for bad in ("1", True, float("nan"), float("inf")):
            bounds_guard_errs.append(
                s33_validate({"name": "fixture", "inputSchema": {keyword: bad}}, 2) or ""
            )
    ordered_schema = {
        "minimum": 0,
        "maximum": 10,
        "exclusiveMinimum": 4,
        "exclusiveMaximum": 9,
        "multipleOf": 2,
    }
    bounds_guard_errs.extend([
        s33_validate({"name": "fixture", "inputSchema": {"minimum": 5, "multipleOf": "2"}}, 1) or "",
        s33_validate({"name": "fixture", "inputSchema": {"exclusiveMinimum": 5, "maximum": "bad"}}, 1) or "",
        s33_validate({"name": "fixture", "inputSchema": ordered_schema}, 4) or "",
        s33_validate({"name": "fixture", "inputSchema": ordered_schema}, 9) or "",
        s33_validate({"name": "fixture", "inputSchema": {"maximum": 10, "exclusiveMaximum": 9}}, 11) or "",
        s33_validate({"name": "fixture", "inputSchema": {"type": "integer", "minimum": 2, "multipleOf": "bad"}}, "x") or "",
    ])
    checks.append((
        "mcp_schema_numeric_bounds_guard",
        all("minimum must be a number" in e for e in bounds_guard_errs[0:4])
        and all("maximum must be a number" in e for e in bounds_guard_errs[4:8])
        and all("exclusiveMinimum must be a number" in e for e in bounds_guard_errs[8:12])
        and all("exclusiveMaximum must be a number" in e for e in bounds_guard_errs[12:16])
        and "multipleOf must be a positive number" in bounds_guard_errs[16]
        and "maximum must be a number" in bounds_guard_errs[17]
        and "arguments must be > 4" in bounds_guard_errs[18]
        and "arguments must be < 9" in bounds_guard_errs[19]
        and "arguments must be <= 10" in bounds_guard_errs[20]
        and "multipleOf must be a positive number" in bounds_guard_errs[21]
        and "minimum must be a number" in (
            s33_validate(
                {"name": "fixture", "inputSchema": {"minimum": "bad", "maximum": "bad", "exclusiveMinimum": "bad", "exclusiveMaximum": "bad"}},
                "not-a-number",
            ) or ""
        )
        and "minimum must be a number" in (
            s33_validate({"name": "fixture", "inputSchema": {"minimum": "bad", "maximum": "bad"}}, True) or ""
        ),
        bounds_guard_errs,
    ))

    # 67. MCP schema multipleOf enforces positive divisor, integer/float tolerance, zero/negative multiples and nested labels
    baseline_multiple = {"type": "number", "multipleOf": 2}
    multiple_errs = [
        s33_validate({"name": "fixture", "inputSchema": baseline_multiple}, 3) or "",
        s33_validate({"name": "fixture", "inputSchema": baseline_multiple}, 3.0) or "",
        s33_validate({"name": "fixture", "inputSchema": {"multipleOf": 0.1}}, 0.35) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"amount": {"minimum": 2, "multipleOf": 2}}}},
            {"amount": 3},
        ) or "",
    ]
    checks.append((
        "mcp_schema_multiple_of",
        "arguments must be a multiple of 2" in multiple_errs[0]
        and "arguments must be a multiple of 2" in multiple_errs[1]
        and "arguments must be a multiple of 0.1" in multiple_errs[2]
        and "amount must be a multiple of 2" in multiple_errs[3]
        and s33_validate({"name": "fixture", "inputSchema": baseline_multiple}, 0) is None
        and s33_validate({"name": "fixture", "inputSchema": baseline_multiple}, 2) is None
        and s33_validate({"name": "fixture", "inputSchema": baseline_multiple}, -4) is None
        and s33_validate({"name": "fixture", "inputSchema": baseline_multiple}, 4.0) is None
        and s33_validate({"name": "fixture", "inputSchema": {"multipleOf": 0.1}}, 0.3) is None
        and s33_validate({"name": "fixture", "inputSchema": {"multipleOf": 0.1}}, 0.7) is None
        and s33_validate({"name": "fixture", "inputSchema": {"multipleOf": 2}}, 10**400) is None
        and "arguments must be a multiple of 3" in (
            s33_validate({"name": "fixture", "inputSchema": {"multipleOf": 3}}, 10**400) or ""
        ),
        multiple_errs,
    ))

    # 68. MCP schema multipleOf guards reject zero/negative/non-number/bool/NaN/Inf and ignore non-numbers, propagate remote refs
    multiple_guard_errs = []
    for bad in (0, -2, "2", True, float("nan"), float("inf")):
        multiple_guard_errs.append(
            s33_validate({"name": "fixture", "inputSchema": {"multipleOf": bad}}, 2) or ""
        )
    multiple_guard_errs.append(
        s33_validate(
            {
                "name": "fixture",
                "inputSchema": {
                    "type": "object",
                    "properties": {"a": {"multipleOf": 2, "$ref": "https://example.com/schema.json"}},
                },
            },
            {"a": 2},
        ) or ""
    )
    checks.append((
        "mcp_schema_multiple_of_guard",
        all("multipleOf must be a positive number" in e for e in multiple_guard_errs[:6])
        and "unsupported schema reference: https://example.com/schema.json" in multiple_guard_errs[6]
        and "multipleOf must be a positive number" in (
            s33_validate({"name": "fixture", "inputSchema": {"multipleOf": "bad"}}, "not-a-number") or ""
        )
        and "multipleOf must be a positive number" in (
            s33_validate({"name": "fixture", "inputSchema": {"multipleOf": "bad"}}, True) or ""
        )
        and "minimum must be a number" in (
            s33_validate({"name": "fixture", "inputSchema": {"multipleOf": 2, "minimum": "bad"}}, "x") or ""
        )
        and s33_validate({"name": "fixture", "inputSchema": {"multipleOf": 2}}, 7) is not None,
        multiple_guard_errs,
    ))

    # 69. MCP schema const enforces JSON equality for scalars/containers with bool-vs-number distinction and labelled errors
    const_errs = [
        s33_validate({"name": "fixture", "inputSchema": {"const": "free"}}, "paid") or "",
        s33_validate({"name": "fixture", "inputSchema": {"const": 1}}, True) or "",
        s33_validate({"name": "fixture", "inputSchema": {"const": True}}, 1) or "",
        s33_validate({"name": "fixture", "inputSchema": {"const": {"a": 1}}}, {"a": True}) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"value": {"const": "ok"}}}},
            {"value": "bad"},
        ) or "",
    ]
    checks.append((
        "mcp_schema_const",
        "arguments must equal free" in const_errs[0]
        and "arguments must equal 1" in const_errs[1]
        and "arguments must equal True" in const_errs[2]
        and "arguments must equal {'a': 1}" in const_errs[3]
        and "value must equal ok" in const_errs[4]
        and s33_validate({"name": "fixture", "inputSchema": {"const": "free"}}, "free") is None
        and s33_validate({"name": "fixture", "inputSchema": {"const": 1}}, 1.0) is None
        and s33_validate({"name": "fixture", "inputSchema": {"const": 1.0}}, 1) is None
        and s33_validate({"name": "fixture", "inputSchema": {"const": None}}, None) is None
        and s33_validate(
            {"name": "fixture", "inputSchema": {"const": {"b": [1, {"c": True}], "a": "x"}}},
            {"a": "x", "b": [1.0, {"c": True}]},
        ) is None,
        const_errs,
    ))

    # 70. MCP schema const guards reject non-JSON literal shapes, check shapes after type and before values, propagate remote refs
    const_guard_errs = []
    for bad_const in (float("nan"), float("inf"), float("-inf"), object(), {1: "x"}, ("a",), [float("nan")], {"a": float("inf")}):
        const_guard_errs.append(
            s33_validate({"name": "fixture", "inputSchema": {"const": bad_const}}, "anything") or ""
        )
    const_guard_errs.extend([
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"value": {"const": object()}}}},
            {"value": 1},
        ) or "",
        s33_validate({"name": "fixture", "inputSchema": {"type": "integer", "const": object(), "enum": []}}, "no") or "",
        s33_validate({"name": "fixture", "inputSchema": {"const": object(), "enum": []}}, 1) or "",
        s33_validate({"name": "fixture", "inputSchema": {"const": "ok", "enum": []}}, "bad") or "",
        s33_validate(
            {
                "name": "fixture",
                "inputSchema": {
                    "type": "object",
                    "properties": {"a": {"const": object(), "$ref": "https://example.com/schema.json"}},
                },
            },
            {"a": 1},
        ) or "",
    ])
    checks.append((
        "mcp_schema_const_guard",
        all("invalid schema for arguments: const must be a JSON value" in e for e in const_guard_errs[:8])
        and "invalid schema for value: const must be a JSON value" in const_guard_errs[8]
        and "arguments must be integer" in const_guard_errs[9]
        and "invalid schema for arguments: const must be a JSON value" in const_guard_errs[10]
        and "invalid schema for arguments: enum must be a non-empty list" in const_guard_errs[11]
        and "unsupported schema reference: https://example.com/schema.json" in const_guard_errs[12]
        and s33_validate({"name": "fixture", "inputSchema": {"const": object()}}, True) is not None
        and s33_validate({"name": "fixture", "inputSchema": {"const": "ok"}}, "ok") is None,
        const_guard_errs,
    ))

    # 71. MCP schema enum enforces JSON equality for choices with bool-vs-number distinction and labelled choice errors
    enum_errs = [
        s33_validate({"name": "fixture", "inputSchema": {"enum": ["a", "b"]}}, "c") or "",
        s33_validate({"name": "fixture", "inputSchema": {"enum": [1, 2]}}, True) or "",
        s33_validate({"name": "fixture", "inputSchema": {"enum": [True]}}, 1) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"amount": {"enum": [1, 2]}}}},
            {"amount": 3},
        ) or "",
    ]
    checks.append((
        "mcp_schema_enum",
        "arguments must be one of: a, b" in enum_errs[0]
        and "arguments must be one of: 1, 2" in enum_errs[1]
        and "arguments must be one of: True" in enum_errs[2]
        and "amount must be one of: 1, 2" in enum_errs[3]
        and s33_validate({"name": "fixture", "inputSchema": {"enum": ["a", "b", 1, True, None]}}, "a") is None
        and s33_validate({"name": "fixture", "inputSchema": {"enum": [1]}}, 1.0) is None
        and s33_validate({"name": "fixture", "inputSchema": {"enum": [{"x": 1, "y": [True]}]}}, {"y": [True], "x": 1.0}) is None
        and s33_validate({"name": "fixture", "inputSchema": {"enum": [True]}}, 1) is not None,
        enum_errs,
    ))

    # 72. MCP schema enum guards reject non-list/empty/non-JSON choices, order shapes before values and propagate remote refs
    enum_guard_errs = []
    for bad_enum in ("abc", {"a": 1}, 1, None, True, []):
        enum_guard_errs.append(
            s33_validate({"name": "fixture", "inputSchema": {"enum": bad_enum}}, "x") or ""
        )
    for bad_enum in ([float("nan")], [object()], [{1: "x"}], [("a",)], [{"a": float("inf")}]):
        enum_guard_errs.append(
            s33_validate({"name": "fixture", "inputSchema": {"enum": bad_enum}}, "x") or ""
        )
    enum_guard_errs.extend([
        s33_validate({"name": "fixture", "inputSchema": {"type": "integer", "enum": []}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"enum": [], "minLength": 5}}, "bad") or "",
        s33_validate({"name": "fixture", "inputSchema": {"const": "ok", "enum": ["other"]}}, "bad") or "",
        s33_validate(
            {
                "name": "fixture",
                "inputSchema": {
                    "type": "object",
                    "properties": {"a": {"type": "integer"}},
                    "enum": [{"a": 2}],
                },
            },
            {"a": "x"},
        ) or "",
        s33_validate(
            {
                "name": "fixture",
                "inputSchema": {"type": "array", "items": {"type": "integer"}, "enum": [[2]]},
            },
            ["bad"],
        ) or "",
        s33_validate(
            {
                "name": "fixture",
                "inputSchema": {
                    "type": "object",
                    "properties": {"a": {"enum": [], "$ref": "https://example.com/schema.json"}},
                },
            },
            {"a": 1},
        ) or "",
    ])
    checks.append((
        "mcp_schema_enum_guard",
        all("invalid schema for arguments: enum must be a non-empty list" in e for e in enum_guard_errs[:6])
        and all("invalid schema for arguments: enum values must be JSON values" in e for e in enum_guard_errs[6:11])
        and "arguments must be integer" in enum_guard_errs[11]
        and "invalid schema for arguments: enum must be a non-empty list" in enum_guard_errs[12]
        and "arguments must equal ok" in enum_guard_errs[13]
        and "a must be integer" in enum_guard_errs[14]
        and "arguments[0] must be integer" in enum_guard_errs[15]
        and "unsupported schema reference: https://example.com/schema.json" in enum_guard_errs[16]
        and s33_validate({"name": "fixture", "inputSchema": {"enum": [], "minLength": 5}}, "x") is not None
        and s33_validate({"name": "fixture", "inputSchema": {"enum": ["a"]}}, "a") is None,
        enum_guard_errs,
    ))

    # 73. MCP schema unevaluatedProperties blocks leftover keys and honors sibling keyword annotations
    up_errors = [
        s33_validate(
            {"name": "fixture", "inputSchema": {
                "type": "object", "properties": {"a": {"type": "integer"}}, "unevaluatedProperties": False,
            }},
            {"a": 1, "b": 2},
        ) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {
                "type": "object", "properties": {"a": {"type": "integer"}},
                "unevaluatedProperties": {"type": "integer"},
            }},
            {"a": 1, "b": "x"},
        ) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {
                "type": "object", "properties": {"a": {}}, "patternProperties": {"^x-": {}},
                "unevaluatedProperties": False,
            }},
            {"a": 1, "x-ok": 2, "other": 3},
        ) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {
                "type": "object", "properties": {"a": {}}, "additionalProperties": False,
                "unevaluatedProperties": False,
            }},
            {"a": 1, "b": 2},
        ) or "",
    ]
    checks.append((
        "mcp_schema_unevaluated_properties",
        "unknown argument: b" in up_errors[0]
        and "b must be integer" in up_errors[1]
        and "unknown argument: other" in up_errors[2]
        and "unknown argument: b" in up_errors[3]
        and s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "unevaluatedProperties": True}}, {"b": 2}
        ) is None
        and s33_validate(
            {"name": "fixture", "inputSchema": {
                "type": "object", "properties": {"a": {}}, "additionalProperties": True,
                "unevaluatedProperties": False,
            }}, {"a": 1, "b": 2},
        ) is None
        and s33_validate(
            {"name": "fixture", "inputSchema": {
                "type": "object", "properties": {"a": {}}, "patternProperties": {"^x-": {}},
                "unevaluatedProperties": False,
            }}, {"a": 1, "x-ok": 2},
        ) is None,
        up_errors,
    ))

    # 74. MCP schema unevaluatedProperties guards reject shapes and honor $ref/allOf/anyOf/if-then-else annotations
    up_guard_errs = [
        s33_validate({"name": "fixture", "inputSchema": {"unevaluatedProperties": bad}}, {}) or ""
        for bad in (1, "x", [], None, [True])
    ]
    up_guard_errs += [
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "unevaluatedProperties": 1}}, "x"
        ) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {
                "type": "object", "properties": {"a": {"type": "integer"}}, "unevaluatedProperties": False,
            }}, {"a": "x", "b": 2},
        ) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {
                "type": "object", "$defs": {"base": {"properties": {"a": {"type": "integer"}}}},
                "allOf": [{"$ref": "#/$defs/base"}], "unevaluatedProperties": False,
            }}, {"a": 1, "b": 2},
        ) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {
                "type": "object", "anyOf": [{"properties": {"a": {}}}, {"properties": {"b": {}}}],
                "unevaluatedProperties": False,
            }}, {"a": 1, "b": 2},
        ) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {
                "type": "object", "if": {"required": ["a"], "properties": {"a": {}}},
                "then": {"properties": {"b": {}}}, "else": {"properties": {"c": {}}},
                "unevaluatedProperties": False,
            }}, {"a": 1, "b": 2, "c": 3},
        ) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {
                "type": "object", "properties": {"value": {"unevaluatedProperties": 1}},
            }}, {"value": {}},
        ) or "",
    ]
    checks.append((
        "mcp_schema_unevaluated_properties_guard",
        all("invalid schema for arguments: unevaluatedProperties must be a boolean or schema object" in e
            for e in up_guard_errs[:5])
        and "invalid schema for arguments: unevaluatedProperties must be a boolean or schema object" in up_guard_errs[5]
        and "a must be integer" in up_guard_errs[6]
        and "unknown argument: b" in up_guard_errs[7]
        and up_guard_errs[8] == ""
        and "unknown argument: c" in up_guard_errs[9]
        and "invalid schema for value: unevaluatedProperties must be a boolean or schema object" in up_guard_errs[10],
        up_guard_errs,
    ))

    # 75. MCP schema unevaluatedItems blocks leftover indices and honors prefixItems/items/contains/allOf annotations
    ui_errors = [
        s33_validate({"name": "fixture", "inputSchema": {"type": "array", "unevaluatedItems": False}}, [1]) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "array", "unevaluatedItems": {"type": "integer"}}}, [1, "x"]
        ) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {
                "type": "array", "prefixItems": [{"type": "string"}], "unevaluatedItems": False,
            }}, ["a", 1],
        ) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {
                "type": "array", "contains": {"const": "x"}, "unevaluatedItems": False,
            }}, ["x", "y"],
        ) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {
                "type": "array", "allOf": [{"prefixItems": [{"type": "string"}]}],
                "unevaluatedItems": False,
            }}, ["a", 1],
        ) or "",
    ]
    checks.append((
        "mcp_schema_unevaluated_items",
        "arguments must not contain unevaluated items" in ui_errors[0]
        and "arguments[1] must be integer" in ui_errors[1]
        and "arguments must not contain unevaluated items" in ui_errors[2]
        and "arguments must not contain unevaluated items" in ui_errors[3]
        and "arguments must not contain unevaluated items" in ui_errors[4]
        and s33_validate(
            {"name": "fixture", "inputSchema": {"type": "array", "unevaluatedItems": True}}, [1]
        ) is None
        and s33_validate(
            {"name": "fixture", "inputSchema": {
                "type": "array", "items": {"type": "string"}, "unevaluatedItems": False,
            }}, ["a", "b"],
        ) is None
        and s33_validate(
            {"name": "fixture", "inputSchema": {
                "type": "array", "prefixItems": [{"type": "string"}], "unevaluatedItems": False,
            }}, ["a"],
        ) is None
        and s33_validate(
            {"name": "fixture", "inputSchema": {
                "type": "array", "contains": {"const": "x"}, "unevaluatedItems": False,
            }}, ["x"],
        ) is None,
        ui_errors,
    ))

    # 76. MCP schema unevaluatedItems guards reject shapes, order errors and preserve positional labels
    ui_guard_errs = [
        s33_validate({"name": "fixture", "inputSchema": {"unevaluatedItems": bad}}, []) or ""
        for bad in (1, "x", [], None, [True])
    ]
    ui_guard_errs += [
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "array", "unevaluatedItems": 1}}, "x"
        ) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "array", "items": {"unevaluatedItems": 1}}}, [[]]
        ) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {
                "type": "array", "allOf": [{"prefixItems": [{"type": "string"}]}],
                "unevaluatedItems": False,
            }}, ["a"],
        ) or "",
    ]
    checks.append((
        "mcp_schema_unevaluated_items_guard",
        all("invalid schema for arguments: unevaluatedItems must be a boolean or schema object" in e
            for e in ui_guard_errs[:5])
        and "invalid schema for arguments: unevaluatedItems must be a boolean or schema object" in ui_guard_errs[5]
        and "invalid schema for arguments[0]: unevaluatedItems must be a boolean or schema object" in ui_guard_errs[6]
        and ui_guard_errs[7] == "",
        ui_guard_errs,
    ))

    # 77. MCP schema type null accepts only None and rejects other JSON values
    tn_errors = [
        s33_validate({"name": "fixture", "inputSchema": {"type": "null"}}, value) or ""
        for value in ("x", 0, 1.5, False, [], {})
    ]
    tn_errors += [
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"x": {"type": "null"}}}},
            {"x": "no"},
        ) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "array", "items": {"type": "null"}}},
            [0],
        ) or "",
    ]
    checks.append((
        "mcp_schema_type_null",
        all("arguments must be null" in e for e in tn_errors[:6])
        and "x must be null" in tn_errors[6]
        and "arguments[0] must be null" in tn_errors[7]
        and s33_validate({"name": "fixture", "inputSchema": {"type": "null"}}, None) is None
        and s33_validate(
            {"name": "fixture", "inputSchema": {"type": ["null", "string"]}}, "x"
        ) is None,
        tn_errors,
    ))

    # 78. MCP schema type guards reject bad shapes and preserve nested labels
    tg_errors = [
        s33_validate({"name": "fixture", "inputSchema": {"type": bad}}, "x") or ""
        for bad in (1, True, None, {})
    ]
    tg_errors += [
        s33_validate({"name": "fixture", "inputSchema": {"type": []}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"type": [1]}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"type": ["string", None]}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"type": "bogus"}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"type": ["bogus"]}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {
            "type": "object", "properties": {"x": {"type": ["bogus"]}},
        }}, {"x": 1}) or "",
    ]
    checks.append((
        "mcp_schema_type_null_guard",
        all("invalid schema for arguments: type must be a string or list of strings" in e
            for e in tg_errors[:4])
        and "invalid schema for arguments: type must be a non-empty list of valid JSON Schema types" in tg_errors[4]
        and "invalid schema for arguments: type list must contain strings" in tg_errors[5]
        and "invalid schema for arguments: type list must contain strings" in tg_errors[6]
        and "invalid schema for arguments: unknown type: bogus" in tg_errors[7]
        and "invalid schema for arguments: unknown type: bogus" in tg_errors[8]
        and "invalid schema for x: unknown type: bogus" in tg_errors[9],
        tg_errors,
    ))

    # 79. MCP schema type union matches any declared type in order
    tu_errors = [
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": ["string", "null"]}}, 1
        ) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": ["integer", "number"]}}, True
        ) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": ["object", "null"]}}, 3
        ) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": ["array", "null"]}}, 3
        ) or "",
    ]
    tu_errors += [
        s33_validate(
            {"name": "fixture", "inputSchema": {
                "type": ["object", "null"], "properties": {"a": {"type": "integer"}},
            }}, {"a": "x"},
        ) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {
                "type": ["array", "null"], "items": {"type": "integer"},
            }}, ["x"],
        ) or "",
    ]
    checks.append((
        "mcp_schema_type_union",
        "arguments must be one of: string, null" in tu_errors[0]
        and "arguments must be one of: integer, number" in tu_errors[1]
        and "arguments must be one of: object, null" in tu_errors[2]
        and "arguments must be one of: array, null" in tu_errors[3]
        and "a must be integer" in tu_errors[4]
        and "arguments[0] must be integer" in tu_errors[5]
        and s33_validate(
            {"name": "fixture", "inputSchema": {"type": ["string", "null"]}}, None
        ) is None
        and s33_validate(
            {"name": "fixture", "inputSchema": {"type": ["integer", "number"]}}, 1.5
        ) is None
        and s33_validate(
            {"name": "fixture", "inputSchema": {
                "type": ["object", "null"], "properties": {"a": {"type": "integer"}},
            }}, None,
        ) is None
        and s33_validate(
            {"name": "fixture", "inputSchema": {
                "type": ["array", "null"], "items": {"type": "integer"},
            }}, None,
        ) is None,
        tu_errors,
    ))

    # 80. MCP schema type union guards preserve schema/value order and branch errors
    tug_errors = [
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "bogus", "const": object(), "enum": []}}, "x"
        ) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": ["string", "integer"], "const": object()}}, True
        ) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": ["string", "bogus", "also"]}}, "x"
        ) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": [True, "string"]}}, "x"
        ) or "",
    ]
    checks.append((
        "mcp_schema_type_union_guard",
        "invalid schema for arguments: unknown type: bogus" in tug_errors[0]
        and "arguments must be one of: string, integer" in tug_errors[1]
        and "invalid schema for arguments: unknown type: bogus" in tug_errors[2]
        and "invalid schema for arguments: type list must contain strings" in tug_errors[3]
        and s33_validate(
            {"name": "fixture", "inputSchema": {
                "type": ["string", "null"], "const": "x", "enum": ["x", "y"],
            }}, "x",
        ) is None
        and s33_validate(
            {"name": "fixture", "inputSchema": {
                "type": "object", "properties": {"a": {"type": ["integer", "null"]}},
            }}, {"a": None},
        ) is None,
        tug_errors,
    ))


    # 81. MCP schema $anchor resolves plain-name refs across schema positions
    ar_errors = [
        s33_validate({"name": "fixture", "inputSchema": {
            "$defs": {"positive": {"$anchor": "positive", "type": "integer", "minimum": 1}},
            "type": "object", "properties": {"n": {"$ref": "#positive"}},
        }}, {"n": 0}) or "",
        s33_validate({"name": "fixture", "inputSchema": {
            "type": "object", "properties": {"a": {"$anchor": "value_node", "type": "string"},
                                             "b": {"allOf": [{"$ref": "#value_node"}]}},
        }}, {"a": "x", "b": 1}) or "",
        s33_validate({"name": "fixture", "inputSchema": {
            "$defs": {"obj": {"$anchor": "obj", "type": "object"}},
            "if": {"$ref": "#obj"}, "then": {"required": ["kind"]}, "type": "object",
        }}, {}) or "",
    ]
    checks.append((
        "mcp_schema_anchor_ref",
        "n must be >= 1" in ar_errors[0]
        and "b must be string" in ar_errors[1]
        and "missing required argument: kind" in ar_errors[2]
        and s33_validate({"name": "fixture", "inputSchema": {
            "$defs": {"positive": {"$anchor": "positive", "type": "integer", "minimum": 1}},
            "type": "object", "properties": {"n": {"$ref": "#positive"}},
        }}, {"n": 2}) is None
        and s33_validate({"name": "fixture", "inputSchema": {
            "type": "object", "properties": {"a": {"$anchor": "value_node", "type": "string"},
                                             "b": {"allOf": [{"$ref": "#value_node"}]}},
        }}, {"a": "x", "b": "y"}) is None,
        ar_errors,
    ))

    # 82. anchor ref guards: missing/duplicate/cycle/unsupported fragments and data-value decoys
    arg_errors = [
        s33_validate({"name": "fixture", "inputSchema": {"$ref": "#missing"}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {
            "$defs": {"a": {"$anchor": "dup", "type": "string"}, "b": {"$anchor": "dup", "type": "integer"}},
            "$ref": "#dup",
        }}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {
            "$defs": {"loop": {"$anchor": "loop", "$ref": "#loop"}}, "$ref": "#loop",
        }}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"$ref": "#1bad"}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"$ref": "#bad name"}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {
            "$ref": "#decoy", "const": {"$anchor": "decoy"},
        }}, {"$anchor": "decoy"}) or "",
    ]
    checks.append((
        "mcp_schema_anchor_ref_guard",
        "unresolved schema reference: #missing" in arg_errors[0]
        and "duplicate schema anchor: dup" in arg_errors[1]
        and "schema reference cycle: #loop" in arg_errors[2]
        and "unsupported schema reference: #1bad" in arg_errors[3]
        and "unsupported schema reference: #bad name" in arg_errors[4]
        and "unresolved schema reference: #decoy" in arg_errors[5],
        arg_errors,
    ))

    # 83. $anchor shape errors at root and nested labels
    ashape_errors = [
        s33_validate({"name": "fixture", "inputSchema": {"$anchor": bad}}, {}) or ""
        for bad in (123, None, "", "1bad", "bad name", "bad/name", "bad#name")
    ]
    ashape_errors += [
        s33_validate({"name": "fixture", "inputSchema": {
            "type": "object", "properties": {"x": {"$anchor": "bad name"}},
        }}, {"x": 1}) or "",
        s33_validate({"name": "fixture", "inputSchema": {
            "$anchor": "bad name", "allOf": [{"type": "bogus"}], "const": object(),
        }}, "x") or "",
    ]
    checks.append((
        "mcp_schema_anchor_shape",
        all("invalid schema for arguments: $anchor must be a valid anchor name" in e
            for e in ashape_errors[:7])
        and "invalid schema for x: $anchor must be a valid anchor name" in ashape_errors[7]
        and "invalid schema for arguments: $anchor must be a valid anchor name" in ashape_errors[8]
        and s33_validate({"name": "fixture", "inputSchema": {"$anchor": "_a.b-c_1", "type": "object"}}, {}) is None,
        ashape_errors,
    ))

    # 84. anchor targets participate in evaluated-key collection and ref siblings
    eval_errors = [
        s33_validate({"name": "fixture", "inputSchema": {
            "$defs": {"base": {"$anchor": "base", "properties": {"a": {"type": "integer"}}}},
            "$ref": "#base", "unevaluatedProperties": False,
        }}, {"a": 1, "b": 2}) or "",
        s33_validate({"name": "fixture", "inputSchema": {
            "$defs": {"base": {"$anchor": "base", "type": "integer"}},
            "$ref": "#base", "maximum": 3,
        }}, 4) or "",
    ]
    checks.append((
        "mcp_schema_anchor_guard",
        "unknown argument: b" in eval_errors[0]
        and "arguments must be <= 3" in eval_errors[1]
        and s33_validate({"name": "fixture", "inputSchema": {
            "$defs": {"base": {"$anchor": "base", "properties": {"a": {"type": "integer"}}}},
            "$ref": "#base", "unevaluatedProperties": False,
        }}, {"a": 1}) is None
        and s33_validate({"name": "fixture", "inputSchema": {
            "$defs": {"base": {"$anchor": "base", "type": "integer"}},
            "$ref": "#base", "maximum": 3,
        }}, 3) is None,
        eval_errors,
    ))

    # 85. $defs and definitions containers validate schema-map shapes and remain ref targets
    defs_errors = []
    defs_ok = [
        s33_validate({"name": "fixture", "inputSchema": {
            "$defs": {"n": {"type": "integer"}}, "definitions": {"s": {"type": "string"}},
            "type": "object", "properties": {"a": {"$ref": "#/$defs/n"}, "b": {"$ref": "#/definitions/s"}},
        }}, {"a": 1, "b": "x"}) is None,
    ]
    defs_errors.append(s33_validate({"name": "fixture", "inputSchema": {
        "$defs": {"n": {"type": "integer"}}, "definitions": {"s": {"type": "string"}},
        "type": "object", "properties": {"a": {"$ref": "#/$defs/n"}, "b": {"$ref": "#/definitions/s"}},
    }}, {"a": "1", "b": "x"}) or "")
    checks.append((
        "mcp_schema_defs_containers",
        all(defs_ok) and "a must be integer" in defs_errors[0],
        defs_errors,
    ))

    # 86. malformed $defs/definitions containers report object/value errors in fixed order
    dguard_errors = [
        s33_validate({"name": "fixture", "inputSchema": {"$defs": bad}}, {}) or ""
        for bad in (None, [], "x", 1, True)
    ]
    dguard_errors += [
        s33_validate({"name": "fixture", "inputSchema": {"definitions": bad}}, {}) or ""
        for bad in (None, [], "x", 1, True)
    ]
    dguard_errors += [
        s33_validate({"name": "fixture", "inputSchema": {"$defs": {"a": bad}}}, {}) or ""
        for bad in (None, [], "x", 1, True)
    ]
    dguard_errors += [
        s33_validate({"name": "fixture", "inputSchema": {"definitions": {"a": bad}}}, {}) or ""
        for bad in (None, [], "x", 1, True)
    ]
    dguard_errors += [
        s33_validate({"name": "fixture", "inputSchema": {
            "type": "object", "properties": {"x": {"definitions": {"a": 1}}},
        }}, {"x": 1}) or "",
        s33_validate({"name": "fixture", "inputSchema": {
            "$defs": {"bad": 1}, "definitions": {"bad": 1}, "title": 1,
            "allOf": [{"type": "bogus"}], "type": "bogus",
        }}, 1) or "",
    ]
    checks.append((
        "mcp_schema_defs_containers_guard",
        all("invalid schema for arguments: $defs must be an object" in e for e in dguard_errors[0:5])
        and all("invalid schema for arguments: definitions must be an object" in e for e in dguard_errors[5:10])
        and all("invalid schema for arguments: $defs values must be schema objects" in e for e in dguard_errors[10:15])
        and all("invalid schema for arguments: definitions values must be schema objects" in e for e in dguard_errors[15:20])
        and "invalid schema for x: definitions values must be schema objects" in dguard_errors[20]
        and "invalid schema for arguments: $defs values must be schema objects" in dguard_errors[21],
        dguard_errors,
    ))

    # 87. valid metadata annotations are accepted without constraining values
    meta_errors = [
        s33_validate({"name": "fixture", "inputSchema": {
            "title": "T", "description": "D", "$comment": "C",
            "deprecated": False, "readOnly": True, "writeOnly": False,
            "examples": [1, "a", None, {"k": True}], "default": {"a": [1, 2]},
            "type": "object", "properties": {"x": {"title": "X", "description": "desc", "default": 1}},
        }}, {"x": 1}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"title": "T", "type": "integer"}}, "x") or "",
    ]
    checks.append((
        "mcp_schema_metadata_annotations",
        meta_errors[0] == "" and "arguments must be integer" in meta_errors[1],
        meta_errors,
    ))

    # 88. malformed metadata shapes, fixed order, schema-wide scope and ref precedence
    mguard_errors = []
    for keyword in ("title", "description", "$comment"):
        for bad in (1, None, [], {}, True):
            mguard_errors.append(s33_validate({"name": "fixture", "inputSchema": {keyword: bad}}, 1) or "")
    for keyword in ("deprecated", "readOnly", "writeOnly"):
        for bad in (0, 1, "true", None, []):
            mguard_errors.append(s33_validate({"name": "fixture", "inputSchema": {keyword: bad}}, 1) or "")
    for bad in ({}, "x", 1, None, True):
        mguard_errors.append(s33_validate({"name": "fixture", "inputSchema": {"examples": bad}}, 1) or "")
    for bad in (object(), float("nan"), float("inf")):
        mguard_errors.append(s33_validate({"name": "fixture", "inputSchema": {"examples": [bad]}}, 1) or "")
        mguard_errors.append(s33_validate({"name": "fixture", "inputSchema": {"default": bad}}, 1) or "")
    ordered_errors = [
        s33_validate({"name": "fixture", "inputSchema": {k: v}}, 1) or ""
        for k, v in (
            ("title", 1), ("description", 1), ("$comment", 1), ("deprecated", "x"),
            ("readOnly", "x"), ("writeOnly", "x"), ("examples", "x"), ("default", object()),
        )
    ]
    checks.append((
        "mcp_schema_metadata_annotations_guard",
        all("invalid schema for arguments: title must be a string" in e for e in mguard_errors[0:5])
        and all("invalid schema for arguments: description must be a string" in e for e in mguard_errors[5:10])
        and all("invalid schema for arguments: $comment must be a string" in e for e in mguard_errors[10:15])
        and all("invalid schema for arguments: deprecated must be a boolean" in e for e in mguard_errors[15:20])
        and all("invalid schema for arguments: readOnly must be a boolean" in e for e in mguard_errors[20:25])
        and all("invalid schema for arguments: writeOnly must be a boolean" in e for e in mguard_errors[25:30])
        and all("invalid schema for arguments: examples must be a list" in e for e in mguard_errors[30:35])
        and "invalid schema for arguments: examples values must be JSON values" in mguard_errors[35]
        and "invalid schema for arguments: default must be a JSON value" in mguard_errors[36]
        and "invalid schema for arguments: examples values must be JSON values" in mguard_errors[37]
        and "invalid schema for arguments: default must be a JSON value" in mguard_errors[38]
        and "invalid schema for arguments: examples values must be JSON values" in mguard_errors[39]
        and "invalid schema for arguments: default must be a JSON value" in mguard_errors[40]
        and "invalid schema for arguments: title must be a string" in ordered_errors[0]
        and "invalid schema for arguments: description must be a string" in ordered_errors[1]
        and "invalid schema for arguments: $comment must be a string" in ordered_errors[2]
        and "invalid schema for arguments: deprecated must be a boolean" in ordered_errors[3]
        and "invalid schema for arguments: readOnly must be a boolean" in ordered_errors[4]
        and "invalid schema for arguments: writeOnly must be a boolean" in ordered_errors[5]
        and "invalid schema for arguments: examples must be a list" in ordered_errors[6]
        and "invalid schema for arguments: default must be a JSON value" in ordered_errors[7]
        and "invalid schema for arguments: title must be a string" in (s33_validate({"name": "fixture", "inputSchema": {"type": "string", "title": 1}}, 5) or "")
        and "unresolved schema reference: #missing" in (s33_validate({"name": "fixture", "inputSchema": {"$ref": "#missing", "title": 1}}, 1) or "")
        and "invalid schema for arguments: $anchor must be a valid anchor name" in (s33_validate({"name": "fixture", "inputSchema": {"$anchor": "bad name", "title": 1}}, 1) or "")
        and s33_validate({"name": "fixture", "inputSchema": {"$defs": {"bad": {"type": "bogus"}}, "type": "string"}}, "x") == "invalid schema for bad: unknown type: bogus",
        mguard_errors + ordered_errors,
    ))


    # 89. supported string formats accept valid values for all ten formats
    format_valid = {
        "email": "dev@example.com", "uri": "https://example.com/a?b=1",
        "date": "2026-12-30", "date-time": "2026-12-30T12:34:56Z",
        "time": "12:34:56Z", "ipv4": "192.168.1.1", "ipv6": "2001:db8::1",
        "hostname": "example.com", "uuid": "123e4567-e89b-12d3-a456-426614174000",
        "regex": "^a+$",
    }
    format_valid_errors = [
        s33_validate({"name": "fixture", "inputSchema": {"type": "string", "format": fmt}}, value) or ""
        for fmt, value in format_valid.items()
    ]
    checks.append((
        "mcp_schema_format_strings",
        all(e == "" for e in format_valid_errors),
        format_valid_errors,
    ))

    # 90. format shape/unknown errors, fixed order, schema-wide and ref/anchor precedence
    fguard_errors = [
        s33_validate({"name": "fixture", "inputSchema": {"format": bad}}, "x") or ""
        for bad in (None, 1, [], {}, True)
    ]
    fguard_errors += [
        s33_validate({"name": "fixture", "inputSchema": {"format": bad}}, "x") or ""
        for bad in ("bogus", "Email", "", "date_time")
    ]
    fguard_errors += [
        s33_validate({"name": "fixture", "inputSchema": {"type": "object", "properties": {"x": {"format": 1}}}}, {"x": "a"}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"default": object(), "format": 1, "allOf": [{"type": "bogus"}]}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"format": 1, "allOf": [{"type": "bogus"}], "type": "bogus"}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"format": "bogus", "allOf": [{"type": "bogus"}]}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"type": "integer", "format": "bogus"}}, 5) or "",
        s33_validate({"name": "fixture", "inputSchema": {"$anchor": "bad name", "format": 1}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"title": 1, "format": 1}}, "x") or "",
    ]
    checks.append((
        "mcp_schema_format_strings_guard",
        all("invalid schema for arguments: format must be a string" in e for e in fguard_errors[0:5])
        and all("invalid schema for arguments: unknown format: " in e for e in fguard_errors[5:9])
        and fguard_errors[9] == "invalid schema for x: format must be a string"
        and "default must be a JSON value" in fguard_errors[10]
        and "format must be a string" in fguard_errors[11]
        and "unknown format: bogus" in fguard_errors[12]
        and "unknown format: bogus" in fguard_errors[13]
        and "$anchor must be a valid anchor name" in fguard_errors[14]
        and "title must be a string" in fguard_errors[15],
        fguard_errors,
    ))

    # 91. invalid string values fail with exact format error (root + nested label)
    format_invalid = {
        "email": "bad", "uri": "/relative", "date": "2026-02-30",
        "date-time": "2026-12-30 12:34:56", "time": "25:00:00",
        "ipv4": "256.1.1.1", "ipv6": "2001:db8::1%eth0",
        "hostname": "-bad.com", "uuid": "not-a-uuid", "regex": "(",
    }
    fvalue_errors = [
        s33_validate({"name": "fixture", "inputSchema": {"type": "string", "format": fmt}}, value) or ""
        for fmt, value in format_invalid.items()
    ]
    fvalue_errors += [
        s33_validate({"name": "fixture", "inputSchema": {"type": "object", "properties": {"email": {"type": "string", "format": fmt}}}}, {"email": value}) or ""
        for fmt, value in format_invalid.items()
    ]
    checks.append((
        "mcp_schema_format_values",
        all(e == f"arguments must be a valid {fmt}" for e, fmt in zip(fvalue_errors[0:10], format_invalid))
        and all(e == f"email must be a valid {fmt}" for e, fmt in zip(fvalue_errors[10:20], format_invalid)),
        fvalue_errors,
    ))

    # 92. string constraints precede format; non-string instances ignore format values
    forder_errors = [
        s33_validate({"name": "fixture", "inputSchema": {"type": "string", "minLength": 5, "format": "email"}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"type": "string", "maxLength": 1, "format": "email"}}, "toolong") or "",
        s33_validate({"name": "fixture", "inputSchema": {"type": "string", "pattern": "^x", "format": "email"}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"format": "email"}}, 123) or "",
        s33_validate({"name": "fixture", "inputSchema": {"type": "integer", "format": "email"}}, 5) or "",
        s33_validate({"name": "fixture", "inputSchema": {"type": "string", "format": "email"}}, "dev@example.com") or "",
    ]
    checks.append((
        "mcp_schema_format_values_guard",
        "at least 5 characters" in forder_errors[0]
        and "at most 1 characters" in forder_errors[1]
        and "must be a valid email" in forder_errors[2]
        and forder_errors[3] == ""
        and forder_errors[4] == ""
        and forder_errors[5] == "",
        forder_errors,
    ))

    # 93. valid minLength/maxLength/pattern shapes accepted and enforce value boundaries
    skvalid_errors = [
        s33_validate({"name": "fixture", "inputSchema": {"minLength": 0}}, "") or "",
        s33_validate({"name": "fixture", "inputSchema": {"maxLength": 0}}, "") or "",
        s33_validate({"name": "fixture", "inputSchema": {"minLength": 2}}, "ab") or "",
        s33_validate({"name": "fixture", "inputSchema": {"maxLength": 2}}, "ab") or "",
        s33_validate({"name": "fixture", "inputSchema": {"minLength": 2, "maxLength": 2}}, "ab") or "",
        s33_validate({"name": "fixture", "inputSchema": {"pattern": "^a+$"}}, "aaa") or "",
        s33_validate({"name": "fixture", "inputSchema": {"pattern": ""}}, "anything") or "",
        s33_validate({"name": "fixture", "inputSchema": {
            "type": "object", "properties": {"x": {"minLength": 1, "maxLength": 2, "pattern": "^a"}},
        }}, {"x": "ab"}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"type": "string", "minLength": 2}}, "a") or "",
        s33_validate({"name": "fixture", "inputSchema": {"type": "string", "maxLength": 2}}, "abc") or "",
    ]
    checks.append((
        "mcp_schema_string_keyword_shapes",
        all(e == "" for e in skvalid_errors[0:8])
        and skvalid_errors[8] == "arguments must be at least 2 characters"
        and skvalid_errors[9] == "arguments must be at most 2 characters",
        skvalid_errors,
    ))

    # 94. malformed minLength/maxLength shapes: exact messages, schema-wide, fixed order, no exception
    skguard_errors = []
    for bad in (-1, True, False, "3", 1.5, None, [], {}):
        skguard_errors.append(s33_validate({"name": "fixture", "inputSchema": {"minLength": bad}}, "x") or "")
        skguard_errors.append(s33_validate({"name": "fixture", "inputSchema": {"maxLength": bad}}, "x") or "")
        skguard_errors.append(s33_validate({"name": "fixture", "inputSchema": {"type": "integer", "minLength": bad}}, 5) or "")
        skguard_errors.append(s33_validate({"name": "fixture", "inputSchema": {"type": "integer", "maxLength": bad}}, 5) or "")
    skorder_errors = [
        s33_validate({"name": "fixture", "inputSchema": {
            "format": 1, "minLength": -1, "maxLength": -1, "pattern": 5,
        }}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {
            "format": "bogus", "minLength": -1, "maxLength": -1, "pattern": 5,
        }}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {
            "maxLength": -1, "pattern": 5, "allOf": [{"type": "bogus"}],
        }}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {
            "pattern": 5, "allOf": [{"type": "bogus"}], "type": "bogus",
        }}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {
            "type": "object", "properties": {"x": {"maxLength": "2"}},
        }}, {"x": 5}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"title": 1, "minLength": -1}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"default": object(), "maxLength": -1}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"$anchor": "bad name", "minLength": -1}}, "x") or "",
    ]
    checks.append((
        "mcp_schema_string_keyword_shapes_guard",
        all(e == "invalid schema for arguments: minLength must be a non-negative integer" for e in skguard_errors[0::4])
        and all(e == "invalid schema for arguments: minLength must be a non-negative integer" for e in skguard_errors[2::4])
        and all(e == "invalid schema for arguments: maxLength must be a non-negative integer" for e in skguard_errors[1::4])
        and all(e == "invalid schema for arguments: maxLength must be a non-negative integer" for e in skguard_errors[3::4])
        and skorder_errors[0] == "invalid schema for arguments: format must be a string"
        and skorder_errors[1] == "invalid schema for arguments: unknown format: bogus"
        and skorder_errors[2] == "invalid schema for arguments: maxLength must be a non-negative integer"
        and skorder_errors[3] == "invalid schema for arguments: pattern must be a string"
        and skorder_errors[4] == "invalid schema for x: maxLength must be a non-negative integer"
        and skorder_errors[5] == "invalid schema for arguments: title must be a string"
        and skorder_errors[6] == "invalid schema for arguments: default must be a JSON value"
        and "invalid schema for arguments: $anchor must be a valid anchor name" in skorder_errors[7],
        skguard_errors + skorder_errors,
    ))

    # 95. pattern shape: valid patterns compile, non-string and invalid regex report exact errors
    patvalid_errors = [
        s33_validate({"name": "fixture", "inputSchema": {"pattern": pattern}}, value) or ""
        for pattern, value in (
            ("", "anything"), ("^a", "abc"), ("c$", "abc"), ("[a-z]+", "abc"),
            ("\\d{2}", "a12"), ("^\\S$", "x"),
        )
    ]
    patbad_errors = [
        s33_validate({"name": "fixture", "inputSchema": {"pattern": bad}}, "x") or ""
        for bad in (None, 5, True, [], {})
    ]
    patbad_errors += [
        s33_validate({"name": "fixture", "inputSchema": {"type": "integer", "pattern": bad}}, 5) or ""
        for bad in (None, 5, True)
    ]
    patbad_errors += [
        s33_validate({"name": "fixture", "inputSchema": {"pattern": bad}}, "x") or ""
        for bad in ("[", "(", "\\", "(?P<")
    ]
    patbad_errors += [
        s33_validate({"name": "fixture", "inputSchema": {
            "type": "object", "properties": {"x": {"pattern": "["}},
        }}, {"x": 5}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"pattern": 5, "allOf": [{"type": "bogus"}]}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"title": 1, "pattern": 5}}, "x") or "",
    ]
    checks.append((
        "mcp_schema_string_keyword_patterns",
        all(e == "" for e in patvalid_errors)
        and all(e == "invalid schema for arguments: pattern must be a string" for e in patbad_errors[0:5])
        and all(e == "invalid schema for arguments: pattern must be a string" for e in patbad_errors[5:8])
        and all(e == "invalid schema for arguments: pattern must be a valid regex" for e in patbad_errors[8:12])
        and patbad_errors[12] == "invalid schema for x: pattern must be a valid regex"
        and patbad_errors[13] == "invalid schema for arguments: pattern must be a string"
        and patbad_errors[14] == "invalid schema for arguments: title must be a string",
        patvalid_errors + patbad_errors,
    ))

    # 96. string constraint values/order unchanged: minLength -> maxLength -> pattern -> format; non-strings ignore
    skvalue_errors = [
        s33_validate({"name": "fixture", "inputSchema": {"type": "string", "minLength": 3}}, "ab") or "",
        s33_validate({"name": "fixture", "inputSchema": {"type": "string", "maxLength": 2}}, "abc") or "",
        s33_validate({"name": "fixture", "inputSchema": {"type": "string", "pattern": "^a+$"}}, "bbb") or "",
        s33_validate({"name": "fixture", "inputSchema": {
            "type": "string", "minLength": 5, "maxLength": 1, "pattern": "^a+$", "format": "email",
        }}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {
            "type": "string", "maxLength": 1, "pattern": "^a+$", "format": "email",
        }}, "toolong") or "",
        s33_validate({"name": "fixture", "inputSchema": {
            "type": "string", "pattern": "^a+$", "format": "email",
        }}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"type": "string", "format": "email"}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {
            "minLength": 5, "maxLength": 1, "pattern": "^z", "format": "email",
        }}, 123) or "",
        s33_validate({"name": "fixture", "inputSchema": {
            "type": "integer", "minLength": 5, "maxLength": 1, "pattern": "^z", "format": "email",
        }}, 5) or "",
        s33_validate({"name": "fixture", "inputSchema": {
            "type": "string", "minLength": 2, "maxLength": 20, "pattern": "^a+@", "format": "email",
        }}, "a@example.com") or "",
    ]
    checks.append((
        "mcp_schema_string_keyword_values_guard",
        skvalue_errors[0] == "arguments must be at least 3 characters"
        and skvalue_errors[1] == "arguments must be at most 2 characters"
        and skvalue_errors[2] == "arguments must match pattern: ^a+$"
        and skvalue_errors[3] == "arguments must be at least 5 characters"
        and skvalue_errors[4] == "arguments must be at most 1 characters"
        and skvalue_errors[5] == "arguments must match pattern: ^a+$"
        and skvalue_errors[6] == "arguments must be a valid email"
        and all(e == "" for e in skvalue_errors[7:10]),
        skvalue_errors,
    ))


    # 97. valid properties schemas accepted; object runtime checks unchanged
    opvalid_errors = [
        s33_validate({"name": "fixture", "inputSchema": {"properties": {}}}, {"a": 1}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"properties": {}}}, "not-object") or "",
        s33_validate({"name": "fixture", "inputSchema": {"properties": {"a": {"type": "string"}}}}, {"a": "ok"}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"properties": {"a": {"type": "string"}}}}, "not-object") or "",
        s33_validate({"name": "fixture", "inputSchema": {"properties": {"a": {"type": "string"}}}}, {"a": 1}) or "",
        s33_validate({"name": "fixture", "inputSchema": {
            "type": "object", "properties": {"a": {"type": "integer"}},
        }}, {"a": 2}) or "",
        s33_validate({"name": "fixture", "inputSchema": {
            "type": "object", "properties": {"a": {"type": "integer"}},
        }}, {"a": "2"}) or "",
    ]
    checks.append((
        "mcp_schema_object_properties_shape",
        all(e == "" for e in (opvalid_errors[0], opvalid_errors[1], opvalid_errors[2], opvalid_errors[3], opvalid_errors[5]))
        and opvalid_errors[4] == "a must be string"
        and opvalid_errors[6] == "a must be integer",
        opvalid_errors,
    ))

    # 98. malformed properties shapes: schema-wide, exact messages, fixed order, no exception
    opguard_errors = []
    for bad in (5, True, "x", None, [], 1.5):
        for instance in ("x", {"a": "b"}, 5):
            opguard_errors.append(s33_validate({"name": "fixture", "inputSchema": {"properties": bad}}, instance) or "")
            opguard_errors.append(s33_validate({"name": "fixture", "inputSchema": {"properties": {"a": bad}}}, instance) or "")
    oporder_errors = [
        s33_validate({"name": "fixture", "inputSchema": {
            "pattern": 5, "properties": 5, "required": 5,
        }}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {
            "properties": 5, "required": 5, "allOf": [{"type": "bogus"}],
        }}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {
            "properties": {"a": 5}, "required": 5, "allOf": [{"type": "bogus"}],
        }}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {
            "type": "object", "properties": {"x": {"properties": {"a": 5}}},
        }}, {"x": "not-object"}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"title": 1, "properties": 5}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"default": object(), "properties": 5}}, "x") or "",
    ]
    checks.append((
        "mcp_schema_object_properties_shape_guard",
        all(e == "invalid schema for arguments: properties must be an object" for e in opguard_errors[0::2])
        and all(e == "invalid schema for arguments: properties values must be schema objects" for e in opguard_errors[1::2])
        and oporder_errors[0] == "invalid schema for arguments: pattern must be a string"
        and oporder_errors[1] == "invalid schema for arguments: properties must be an object"
        and oporder_errors[2] == "invalid schema for arguments: properties values must be schema objects"
        and oporder_errors[3] == "invalid schema for x: properties values must be schema objects"
        and oporder_errors[4] == "invalid schema for arguments: title must be a string"
        and oporder_errors[5] == "invalid schema for arguments: default must be a JSON value",
        opguard_errors + oporder_errors,
    ))

    # 99. valid required schemas accepted; empty and unique lists legal; runtime checks unchanged
    orvalid_errors = [
        s33_validate({"name": "fixture", "inputSchema": {"required": []}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"required": []}}, {"a": 1}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"required": ["a"]}}, {"a": 1}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"required": ["a"]}}, "not-object") or "",
        s33_validate({"name": "fixture", "inputSchema": {"required": ["a"]}}, {"b": 1}) or "",
        s33_validate({"name": "fixture", "inputSchema": {
            "type": "object", "required": ["a", "b"], "properties": {"a": {"type": "integer"}, "b": {"type": "string"}},
        }}, {"a": 1, "b": "x"}) or "",
        s33_validate({"name": "fixture", "inputSchema": {
            "type": "object", "required": ["a", "b"], "properties": {"a": {"type": "integer"}, "b": {"type": "string"}},
        }}, {"a": 1}) or "",
    ]
    checks.append((
        "mcp_schema_object_required_shape",
        all(e == "" for e in (orvalid_errors[0], orvalid_errors[1], orvalid_errors[2], orvalid_errors[3], orvalid_errors[5]))
        and orvalid_errors[4] == "missing required argument: a"
        and orvalid_errors[6] == "missing required argument: b",
        orvalid_errors,
    ))

    # 100. malformed required shapes and duplicates: schema-wide, exact messages, fixed order, no exception
    orguard_errors = []
    for bad in (5, True, "a", None, {}, ["a", 1], ["a", None], [True]):
        for instance in ("x", {"a": 1}, 5):
            orguard_errors.append(s33_validate({"name": "fixture", "inputSchema": {"required": bad}}, instance) or "")
    ordup_errors = [
        s33_validate({"name": "fixture", "inputSchema": {"required": ["a", "a"]}}, instance) or ""
        for instance in ("x", {"a": 1}, 5)
    ]
    ororder_errors = [
        s33_validate({"name": "fixture", "inputSchema": {
            "required": 5, "allOf": [{"type": "bogus"}],
        }}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {
            "type": "object", "properties": {"x": {"required": 5}},
        }}, {"x": {}}) or "",
        s33_validate({"name": "fixture", "inputSchema": {
            "type": "object", "properties": {"x": {"required": ["a", "a"]}},
        }}, {"x": {}}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"title": 1, "required": 5}}, "x") or "",
    ]
    checks.append((
        "mcp_schema_object_required_shape_guard",
        all(e == "invalid schema for arguments: required must be a list of strings" for e in orguard_errors)
        and all(e == "invalid schema for arguments: required must not contain duplicate entries" for e in ordup_errors)
        and ororder_errors[0] == "invalid schema for arguments: required must be a list of strings"
        and ororder_errors[1] == "invalid schema for x: required must be a list of strings"
        and ororder_errors[2] == "invalid schema for x: required must not contain duplicate entries"
        and ororder_errors[3] == "invalid schema for arguments: title must be a string",
        orguard_errors + ordup_errors + ororder_errors,
    ))

    # 101. malformed contentEncoding/contentMediaType/contentSchema shapes: schema-wide, exact messages, no exception
    cenc_errors = []
    cmedia_errors = []
    csch_errors = []
    for bad in (5, True, None, [], {}, 1.5):
        for instance in ("x", {"a": "b"}, 5):
            cenc_errors.append(s33_validate({"name": "fixture", "inputSchema": {"contentEncoding": bad}}, instance) or "")
            cmedia_errors.append(s33_validate({"name": "fixture", "inputSchema": {"contentMediaType": bad}}, instance) or "")
    for bad in (5, True, None, [], "x", 1.5):
        for instance in ("x", {"a": "b"}, 5):
            csch_errors.append(s33_validate({"name": "fixture", "inputSchema": {"contentSchema": bad}}, instance) or "")
    checks.append((
        "mcp_schema_string_content_shape",
        all(e == "invalid schema for arguments: contentEncoding must be a string" for e in cenc_errors)
        and all(e == "invalid schema for arguments: contentMediaType must be a string" for e in cmedia_errors)
        and all(e == "invalid schema for arguments: contentSchema must be a schema object" for e in csch_errors),
        cenc_errors + cmedia_errors + csch_errors,
    ))

    # 102. content keywords fixed order: required -> contentEncoding -> contentMediaType -> contentSchema -> allOf; title/default unchanged
    corder_errors = [
        s33_validate({"name": "fixture", "inputSchema": {"required": 5, "contentEncoding": 5}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"contentEncoding": 5, "contentMediaType": 5}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"contentMediaType": 5, "contentSchema": 5}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"contentSchema": 5, "allOf": [{"type": "bogus"}]}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"title": 1, "contentEncoding": 5}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"default": object(), "contentMediaType": 5}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"type": "object", "properties": {"x": {"contentEncoding": 5}}}}, {"x": "s"}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"type": "object", "properties": {"x": {"contentSchema": 5}}}}, {"x": "not-object"}) or "",
    ]
    checks.append((
        "mcp_schema_string_content_shape_guard",
        corder_errors[0] == "invalid schema for arguments: required must be a list of strings"
        and corder_errors[1] == "invalid schema for arguments: contentEncoding must be a string"
        and corder_errors[2] == "invalid schema for arguments: contentMediaType must be a string"
        and corder_errors[3] == "invalid schema for arguments: contentSchema must be a schema object"
        and corder_errors[4] == "invalid schema for arguments: title must be a string"
        and corder_errors[5] == "invalid schema for arguments: default must be a JSON value"
        and corder_errors[6] == "invalid schema for x: contentEncoding must be a string"
        and corder_errors[7] == "invalid schema for x: contentSchema must be a schema object",
        corder_errors,
    ))

    # 103. valid content annotation schemas accepted across instance types
    cvalid_errors = []
    for instance in ("x", {"a": "b"}, 5):
        cvalid_errors.append(s33_validate({"name": "fixture", "inputSchema": {"contentEncoding": "base64"}}, instance) or "")
        cvalid_errors.append(s33_validate({"name": "fixture", "inputSchema": {"contentMediaType": "application/json"}}, instance) or "")
        cvalid_errors.append(s33_validate({"name": "fixture", "inputSchema": {"contentSchema": {"type": "object"}}}, instance) or "")
        cvalid_errors.append(s33_validate({"name": "fixture", "inputSchema": {"contentSchema": {}}}, instance) or "")
    checks.append((
        "mcp_schema_string_content_values",
        all(e == "" for e in cvalid_errors),
        cvalid_errors,
    ))

    # 104. existing schema validation order and error messages unchanged with content annotations present
    cexisting_errors = [
        s33_validate({"name": "fixture", "inputSchema": {"type": "string", "contentEncoding": "base64"}}, 5) or "",
        s33_validate({"name": "fixture", "inputSchema": {"type": "string", "contentMediaType": "text/plain"}}, 5) or "",
        s33_validate({"name": "fixture", "inputSchema": {"type": "object", "properties": {"a": {"type": "string"}}, "contentEncoding": "base64"}}, {"a": 1}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"type": "object", "required": ["a"], "contentMediaType": "application/json"}}, {"b": 1}) or "",
    ]
    checks.append((
        "mcp_schema_string_content_existing_guard",
        cexisting_errors[0] == "arguments must be string"
        and cexisting_errors[1] == "arguments must be string"
        and cexisting_errors[2] == "a must be string"
        and cexisting_errors[3] == "missing required argument: a",
        cexisting_errors,
    ))

    # 105. dialect/identification keyword shapes: schema-wide exact messages
    id_errors = []
    for key, msg in (("$id", "$id must be a string"), ("$schema", "$schema must be a string"), ("$dynamicRef", "$dynamicRef must be a string"), ("$dynamicAnchor", "$dynamicAnchor must be a valid anchor name")):
        for bad in (5, True, None, [], {}, 1.5, "bad name" if key == "$dynamicAnchor" else 1):
            for inst in ("x", [1], {"a": 1}, 5):
                id_errors.append((key, s33_validate({"name": "fixture", "inputSchema": {key: bad}}, inst) or ""))
    checks.append((
        "mcp_schema_identification_shape",
        all(e == f"invalid schema for arguments: {k} {'must be a valid anchor name' if k == '$dynamicAnchor' else 'must be a string'}" for k, e in id_errors),
        [f"{k}:{e}" for k, e in id_errors],
    ))

    # 106. identification order and nested labels
    idorder = [
        s33_validate({"name": "fixture", "inputSchema": {"$id": 5, "$schema": 5}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"$schema": 5, "$dynamicRef": 5}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"$dynamicRef": 5, "$dynamicAnchor": 5}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"$dynamicAnchor": "bad name", "$vocabulary": 5}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"$vocabulary": {"https://x": 5}, "$defs": 5}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"type": "object", "properties": {"x": {"$id": 5}}}}, {"x": "s"}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"type": "object", "properties": {"x": {"$dynamicAnchor": "bad name"}}}}, {"x": "s"}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"title": 1, "$id": 5}}, "x") or "",
    ]
    checks.append((
        "mcp_schema_identification_shape_guard",
        idorder[0] == "invalid schema for arguments: $id must be a string"
        and idorder[1] == "invalid schema for arguments: $schema must be a string"
        and idorder[2] == "invalid schema for arguments: $dynamicRef must be a string"
        and idorder[3] == "invalid schema for arguments: $dynamicAnchor must be a valid anchor name"
        and idorder[4] == "invalid schema for arguments: $vocabulary values must be booleans"
        and idorder[5] == "invalid schema for x: $id must be a string"
        and idorder[6] == "invalid schema for x: $dynamicAnchor must be a valid anchor name"
        and idorder[7] == "invalid schema for arguments: $id must be a string",
        idorder,
    ))

    # 107. vocabulary object shape
    voc_errors = []
    for bad in (5, True, None, [], 1.5, "x"):
        for inst in ("x", [1], {"a": 1}):
            voc_errors.append(s33_validate({"name": "fixture", "inputSchema": {"$vocabulary": bad}}, inst) or "")
    for bad in (5, None, [], {}, 1.5, "x"):
        voc_errors.append(s33_validate({"name": "fixture", "inputSchema": {"$vocabulary": {"https://x": bad}}}, "x") or "")
    checks.append((
        "mcp_schema_vocabulary_shape",
        all(e == "invalid schema for arguments: $vocabulary must be an object" for e in voc_errors[:18])
        and all(e == "invalid schema for arguments: $vocabulary values must be booleans" for e in voc_errors[18:]),
        voc_errors,
    ))

    # 108. array keyword shapes schema-wide even for non-array instances
    arr_errors = []
    for bad in (True, None, [], {}, 1.5, "x", -1):
        for inst in ("x", [1, 2], {"a": 1}, 5):
            arr_errors.append(s33_validate({"name": "fixture", "inputSchema": {"minItems": bad}}, inst) or "")
            arr_errors.append(s33_validate({"name": "fixture", "inputSchema": {"maxItems": bad}}, inst) or "")
    for bad in (5, None, [], {}, 1.5, "x"):
        for inst in ("x", [1, 2], {"a": 1}, 5):
            arr_errors.append(s33_validate({"name": "fixture", "inputSchema": {"uniqueItems": bad}}, inst) or "")
    checks.append((
        "mcp_schema_array_keyword_shape",
        all(e == "invalid schema for arguments: minItems must be a non-negative integer" for e in arr_errors[0:56:2])
        and all(e == "invalid schema for arguments: maxItems must be a non-negative integer" for e in arr_errors[1:56:2])
        and all(e == "invalid schema for arguments: uniqueItems must be a boolean" for e in arr_errors[56:]),
        arr_errors[:12] + arr_errors[56:64],
    ))

    # 109. array keyword order/nested labels and existing runtime behavior
    arrguard = [
        s33_validate({"name": "fixture", "inputSchema": {"minItems": 5, "properties": 5}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"contentSchema": 5, "minItems": 5}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"minItems": "x", "allOf": [{"type": "bogus"}]}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"type": "object", "minItems": "x"}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"type": "string", "uniqueItems": 5}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"type": "array", "minItems": 2}}, [1]) or "",
        s33_validate({"name": "fixture", "inputSchema": {"type": "array", "maxItems": 2}}, [1, 2, 3]) or "",
        s33_validate({"name": "fixture", "inputSchema": {"type": "array", "uniqueItems": True}}, [1, 1]) or "",
    ]
    checks.append((
        "mcp_schema_array_keyword_shape_guard",
        arrguard[0] == "invalid schema for arguments: properties must be an object"
        and arrguard[1] == "invalid schema for arguments: contentSchema must be a schema object"
        and arrguard[2] == "invalid schema for arguments: minItems must be a non-negative integer"
        and arrguard[3] == "invalid schema for arguments: minItems must be a non-negative integer"
        and arrguard[4] == "invalid schema for arguments: uniqueItems must be a boolean"
        and arrguard[5] == "arguments must have at least 2 items"
        and arrguard[6] == "arguments must have at most 2 items"
        and arrguard[7] == "arguments must contain unique items",
        arrguard,
    ))

    # 114. valid dialect/array keyword values accepted across instance types
    val_errors = []
    for inst in ("x", [1, 2], {"a": 1}, 5):
        val_errors.append(s33_validate({"name": "fixture", "inputSchema": {"$id": "https://example.test/schema"}}, inst) or "")
        val_errors.append(s33_validate({"name": "fixture", "inputSchema": {"$schema": "https://json-schema.org/draft/2020-12/schema"}}, inst) or "")
        val_errors.append(s33_validate({"name": "fixture", "inputSchema": {"$dynamicRef": "#node"}}, inst) or "")
        val_errors.append(s33_validate({"name": "fixture", "inputSchema": {"$dynamicAnchor": "node_1"}}, inst) or "")
        val_errors.append(s33_validate({"name": "fixture", "inputSchema": {"$vocabulary": {"https://json-schema.org/draft/2020-12/vocab/core": True}}}, inst) or "")
        val_errors.append(s33_validate({"name": "fixture", "inputSchema": {"$vocabulary": {}}}, inst) or "")
        val_errors.append(s33_validate({"name": "fixture", "inputSchema": {"minItems": 0, "maxItems": 2, "uniqueItems": False}}, inst) or "")
    checks.append(("mcp_schema_dialect_array_values", all(e == "" for e in val_errors), val_errors))


    # 111. numeric keyword shapes schema-wide even for non-numeric instances
    num_errors = []
    for kw in ("minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum"):
        for bad in (True, False, None, [], {}, "x", float("nan"), float("inf")):
            for inst in ("x", [1, 2], {"a": 1}, 5, True, None):
                num_errors.append(s33_validate({"name": "fixture", "inputSchema": {kw: bad}}, inst) or "")
    mul_errors = []
    for bad in (True, None, [], {}, "x", 0, -1, float("nan"), float("inf")):
        for inst in ("x", [1, 2], {"a": 1}, 5, True, None):
            mul_errors.append(s33_validate({"name": "fixture", "inputSchema": {"multipleOf": bad}}, inst) or "")
    checks.append((
        "mcp_schema_numeric_keyword_shape",
        all(num_errors[i*48:(i+1)*48].count(f"invalid schema for arguments: {kw} must be a number") == 48
            for i, kw in enumerate(("minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum")))
        and all(e == "invalid schema for arguments: multipleOf must be a positive number" for e in mul_errors),
        num_errors[0:8] + mul_errors[0:8],
    ))

    # 112. numeric keyword order/nested labels and existing runtime behavior
    numguard = [
        s33_validate({"name": "fixture", "inputSchema": {"minimum": "x", "maximum": "x"}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"maximum": True, "exclusiveMinimum": None}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"exclusiveMinimum": [], "exclusiveMaximum": {}}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"exclusiveMaximum": None, "multipleOf": 0}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"minimum": "x", "allOf": [{"type": "bogus"}]}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"properties": 5, "minimum": "x"}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"uniqueItems": 5, "minimum": "x"}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"type": "object", "properties": {"x": {"minimum": "x"}}}}, {"x": "s"}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"minimum": 5, "allOf": [{"type": "bogus"}]}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"minimum": 10}}, 5) or "",
        s33_validate({"name": "fixture", "inputSchema": {"maximum": 3}}, 5) or "",
        s33_validate({"name": "fixture", "inputSchema": {"exclusiveMinimum": 5}}, 5) or "",
        s33_validate({"name": "fixture", "inputSchema": {"exclusiveMaximum": 5}}, 5) or "",
        s33_validate({"name": "fixture", "inputSchema": {"multipleOf": 2}}, 3) or "",
    ]
    checks.append((
        "mcp_schema_numeric_keyword_shape_guard",
        numguard[0] == "invalid schema for arguments: minimum must be a number"
        and numguard[1] == "invalid schema for arguments: maximum must be a number"
        and numguard[2] == "invalid schema for arguments: exclusiveMinimum must be a number"
        and numguard[3] == "invalid schema for arguments: exclusiveMaximum must be a number"
        and numguard[4] == "invalid schema for arguments: minimum must be a number"
        and numguard[5] == "invalid schema for arguments: properties must be an object"
        and numguard[6] == "invalid schema for arguments: uniqueItems must be a boolean"
        and numguard[7] == "invalid schema for x: minimum must be a number"
        and numguard[8] == "invalid schema for arguments: unknown type: bogus"
        and numguard[9] == "arguments must be >= 10"
        and numguard[10] == "arguments must be <= 3"
        and numguard[11] == "arguments must be > 5"
        and numguard[12] == "arguments must be < 5"
        and numguard[13] == "arguments must be a multiple of 2",
        numguard,
    ))

    # 113. valid numeric keyword values accepted across instance types
    numval = []
    for inst in ("x", [1, 2], {"a": 1}, 5, True, None):
        numval.append(s33_validate({"name": "fixture", "inputSchema": {"minimum": -1.5, "maximum": 10, "exclusiveMinimum": 0, "exclusiveMaximum": 10.5, "multipleOf": 0.5}}, inst) or "")
        numval.append(s33_validate({"name": "fixture", "inputSchema": {"minimum": 0, "maximum": 10, "multipleOf": 0.5}}, 5) or "")
    checks.append(("mcp_schema_numeric_keyword_values", all(e == "" for e in numval), numval))

    # 114. numeric value constraints still enforced only for numeric instances
    numruntime = [
        s33_validate({"name": "fixture", "inputSchema": {"minimum": 10}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"minimum": 10}}, True) or "",
        s33_validate({"name": "fixture", "inputSchema": {"multipleOf": 2}}, [3]) or "",
        s33_validate({"name": "fixture", "inputSchema": {"minimum": 10}}, 10) or "",
        s33_validate({"name": "fixture", "inputSchema": {"exclusiveMinimum": 5}}, 6) or "",
        s33_validate({"name": "fixture", "inputSchema": {"multipleOf": 0.5}}, 1.5) or "",
    ]
    checks.append(("mcp_schema_numeric_keyword_existing_guard", all(e == "" for e in numruntime), numruntime))

    # 115. array structure keyword shapes schema-wide even for non-array instances
    arr_shape_errors = []
    for inst in ("x", [1, 2], {"a": 1}, 5, True, None):
        cases = [
            ({"items": 5}, "items must be a schema object"),
            ({"items": []}, "items tuple must be a non-empty list of schema objects"),
            ({"items": [{"type": "string"}, "x"]}, "items tuple must contain schema objects"),
            ({"prefixItems": 5}, "prefixItems must be a non-empty list of schema objects"),
            ({"prefixItems": []}, "prefixItems must be a non-empty list of schema objects"),
            ({"prefixItems": [{"type": "string"}, "x"]}, "prefixItems must contain schema objects"),
            ({"prefixItems": [{"type": "string"}], "items": [{"type": "integer"}]}, "prefixItems cannot be combined with tuple items"),
            ({"additionalItems": 5}, "additionalItems must be a boolean or schema object"),
            ({"unevaluatedItems": 5}, "unevaluatedItems must be a boolean or schema object"),
            ({"contains": 5}, "contains must be a schema object"),
            ({"minContains": "x"}, "minContains must be a non-negative integer"),
            ({"minContains": True}, "minContains must be a non-negative integer"),
            ({"maxContains": -1}, "maxContains must be a non-negative integer"),
            ({"contains": {}, "minContains": 3, "maxContains": 2}, "minContains must not exceed maxContains"),
        ]
        for schema, expected in cases:
            got = s33_validate({"name": "fixture", "inputSchema": schema}, inst) or ""
            want = f"invalid schema for arguments: {expected}"
            if got != want:
                arr_shape_errors.append(f"{schema} {inst!r} -> {got!r} != {want!r}")
    checks.append(("mcp_schema_array_structure_keyword_shape", all(e == "" for e in arr_shape_errors), arr_shape_errors[:10]))

    # 116. array structure keyword order, nested labels and valid shapes
    arrguard = [
        s33_validate({"name": "fixture", "inputSchema": {"items": 5, "prefixItems": 5}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"prefixItems": 5, "contains": 5}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"prefixItems": [{"type": "string"}], "items": [{"type": "integer"}], "additionalItems": 5}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"additionalItems": 5, "unevaluatedItems": 5}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"unevaluatedItems": 5, "contains": 5}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"contains": 5, "minContains": "x"}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"minContains": "x", "maxContains": "x"}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"maxContains": "x", "allOf": [{"type": "bogus"}]}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"uniqueItems": 5, "items": 5}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"minimum": "x", "items": 5}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"type": "object", "properties": {"x": {"items": 5}}}}, {"x": "s"}) or "",
    ]
    checks.append((
        "mcp_schema_array_structure_keyword_shape_guard",
        arrguard[0] == "invalid schema for arguments: items must be a schema object"
        and arrguard[1] == "invalid schema for arguments: prefixItems must be a non-empty list of schema objects"
        and arrguard[2] == "invalid schema for arguments: prefixItems cannot be combined with tuple items"
        and arrguard[3] == "invalid schema for arguments: additionalItems must be a boolean or schema object"
        and arrguard[4] == "invalid schema for arguments: unevaluatedItems must be a boolean or schema object"
        and arrguard[5] == "invalid schema for arguments: contains must be a schema object"
        and arrguard[6] == "invalid schema for arguments: minContains must be a non-negative integer"
        and arrguard[7] == "invalid schema for arguments: maxContains must be a non-negative integer"
        and arrguard[8] == "invalid schema for arguments: uniqueItems must be a boolean"
        and arrguard[9] == "invalid schema for arguments: minimum must be a number"
        and arrguard[10] == "invalid schema for x: items must be a schema object",
        arrguard,
    ))

    # 117. valid array structure keyword values accepted across instance types
    arrval = []
    for inst in ("x", {"a": 1}, 5, True, None):
        arrval.append(s33_validate({"name": "fixture", "inputSchema": {"items": {}, "prefixItems": [{"type": "string"}], "additionalItems": False, "unevaluatedItems": True, "contains": {}, "minContains": 0, "maxContains": 2}}, inst) or "")
        arrval.append(s33_validate({"name": "fixture", "inputSchema": {"items": [{"type": "string"}], "additionalItems": True, "unevaluatedItems": False}}, inst) or "")
    arrval.append(s33_validate({"name": "fixture", "inputSchema": {"items": {}, "prefixItems": [{"type": "string"}]}}, ["a", 1]) or "")
    arrval.append(s33_validate({"name": "fixture", "inputSchema": {"items": [{"type": "string"}], "additionalItems": True, "unevaluatedItems": False}}, ["a", "b"]) or "")
    checks.append(("mcp_schema_array_structure_keyword_values", all(e == "" for e in arrval), arrval))

    # 118. existing array runtime constraints keep behavior and error messages
    arrruntime = [
        s33_validate({"name": "fixture", "inputSchema": {"items": {"type": "integer"}}}, [1, "x"]) or "",
        s33_validate({"name": "fixture", "inputSchema": {"items": [{"type": "string"}], "additionalItems": False}}, ["a", "b"]) or "",
        s33_validate({"name": "fixture", "inputSchema": {"prefixItems": [{"type": "string"}]}}, [1]) or "",
        s33_validate({"name": "fixture", "inputSchema": {"contains": {"type": "integer"}}}, ["x"]) or "",
        s33_validate({"name": "fixture", "inputSchema": {"contains": {"type": "integer"}, "minContains": 2}}, [1, "x"]) or "",
        s33_validate({"name": "fixture", "inputSchema": {"contains": {"type": "integer"}, "maxContains": 1}}, [1, 2]) or "",
        s33_validate({"name": "fixture", "inputSchema": {"items": {"type": "integer"}}}, [1, 2]) or "",
    ]
    checks.append((
        "mcp_schema_array_structure_keyword_existing_guard",
        arrruntime[0] == "arguments[1] must be integer"
        and arrruntime[1] == "arguments must not contain additional items"
        and arrruntime[2] == "arguments[0] must be string"
        and arrruntime[3] == "arguments must contain at least one matching item"
        and arrruntime[4] == "arguments must contain at least 2 matching items"
        and arrruntime[5] == "arguments must contain at most 1 matching items"
        and arrruntime[6] == "",
        arrruntime,
    ))

    # 119. object structure keyword shapes schema-wide even for non-object instances
    obj_shape_errors = []
    for inst in ("x", [1, 2], {"a": 1}, 5, True, None):
        cases = [
            ({"patternProperties": 5}, "patternProperties must be an object"),
            ({"patternProperties": {"[": {"type": "string"}}}, "patternProperties pattern must be a valid regex"),
            ({"patternProperties": {1: {"type": "string"}}}, "patternProperties pattern must be a valid regex"),
            ({"patternProperties": {"^a": 5}}, "patternProperties values must be schema objects"),
            ({"additionalProperties": 5}, "additionalProperties must be a boolean or schema object"),
            ({"unevaluatedProperties": 5}, "unevaluatedProperties must be a boolean or schema object"),
            ({"dependentRequired": 5}, "dependentRequired must be an object"),
            ({"dependentRequired": {"a": "x"}}, "dependentRequired values must be lists of strings"),
            ({"dependentRequired": {"a": [5]}}, "dependentRequired values must be lists of strings"),
            ({"propertyNames": 5}, "propertyNames must be a schema object"),
            ({"dependentSchemas": 5}, "dependentSchemas must be an object"),
            ({"dependentSchemas": {"a": 5}}, "dependentSchemas values must be schema objects"),
            ({"minProperties": "x"}, "minProperties must be a non-negative integer"),
            ({"minProperties": True}, "minProperties must be a non-negative integer"),
            ({"maxProperties": -1}, "maxProperties must be a non-negative integer"),
            ({"patternRequired": 5}, "patternRequired must be a non-empty list of regex strings"),
            ({"patternRequired": []}, "patternRequired must be a non-empty list of regex strings"),
            ({"patternRequired": [5]}, "patternRequired values must be regex strings"),
            ({"patternRequired": ["["]}, "patternRequired pattern must be a valid regex"),
        ]
        for schema, expected in cases:
            got = s33_validate({"name": "fixture", "inputSchema": schema}, inst) or ""
            want = f"invalid schema for arguments: {expected}"
            if got != want:
                obj_shape_errors.append(f"{schema} {inst!r} -> {got!r} != {want!r}")
    checks.append(("mcp_schema_object_structure_keyword_shape", all(e == "" for e in obj_shape_errors), obj_shape_errors[:10]))

    # 120. object structure keyword order, nested labels and precedence
    objguard = [
        s33_validate({"name": "fixture", "inputSchema": {"patternProperties": 5, "additionalProperties": 5}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"additionalProperties": 5, "unevaluatedProperties": 5}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"unevaluatedProperties": 5, "dependentRequired": 5}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"dependentRequired": 5, "propertyNames": 5}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"propertyNames": 5, "dependentSchemas": 5}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"dependentSchemas": 5, "minProperties": "x"}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"minProperties": "x", "maxProperties": "x"}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"maxProperties": "x", "patternRequired": 5}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"patternRequired": 5, "allOf": [{"type": "bogus"}]}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"items": 5, "patternProperties": 5}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"minimum": "x", "patternProperties": 5}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"type": "object", "properties": {"x": {"patternProperties": 5}}}}, {"x": "s"}) or "",
    ]
    checks.append((
        "mcp_schema_object_structure_keyword_shape_guard",
        objguard[0] == "invalid schema for arguments: patternProperties must be an object"
        and objguard[1] == "invalid schema for arguments: additionalProperties must be a boolean or schema object"
        and objguard[2] == "invalid schema for arguments: unevaluatedProperties must be a boolean or schema object"
        and objguard[3] == "invalid schema for arguments: dependentRequired must be an object"
        and objguard[4] == "invalid schema for arguments: propertyNames must be a schema object"
        and objguard[5] == "invalid schema for arguments: dependentSchemas must be an object"
        and objguard[6] == "invalid schema for arguments: minProperties must be a non-negative integer"
        and objguard[7] == "invalid schema for arguments: maxProperties must be a non-negative integer"
        and objguard[8] == "invalid schema for arguments: patternRequired must be a non-empty list of regex strings"
        and objguard[9] == "invalid schema for arguments: items must be a schema object"
        and objguard[10] == "invalid schema for arguments: minimum must be a number"
        and objguard[11] == "invalid schema for x: patternProperties must be an object",
        objguard,
    ))

    # 121. valid object structure keyword values accepted across instance types
    objval = []
    valid_obj_schema = {
        "properties": {"b": {"type": "string"}},
        "patternProperties": {"^a": {"type": "string"}},
        "additionalProperties": False,
        "unevaluatedProperties": True,
        "dependentRequired": {"a": ["b"]},
        "propertyNames": {"minLength": 1},
        "dependentSchemas": {"a": {"required": ["b"]}},
        "minProperties": 0,
        "maxProperties": 3,
        "patternRequired": ["^a"],
    }
    for inst in ("x", [1, 2], 5, None):
        objval.append(s33_validate({"name": "fixture", "inputSchema": valid_obj_schema}, inst) or "")
    objval.append(s33_validate({"name": "fixture", "inputSchema": valid_obj_schema}, {"a": "x", "b": "y"}) or "")
    objval.append(s33_validate({"name": "fixture", "inputSchema": {"additionalProperties": True, "unevaluatedProperties": False, "dependentRequired": {"a": []}, "patternRequired": ["^a"]}}, {"a": 1}) or "")
    checks.append(("mcp_schema_object_structure_keyword_values", all(e == "" for e in objval), objval))

    # 122. existing object runtime constraints keep behavior and error messages
    objruntime = [
        s33_validate({"name": "fixture", "inputSchema": {"patternProperties": {"^a": {"type": "string"}}}}, {"abc": 1}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"additionalProperties": False}}, {"x": 1}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"dependentRequired": {"a": ["b"]}}}, {"a": 1}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"propertyNames": {"minLength": 2}}}, {"a": 1}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"dependentSchemas": {"a": {"required": ["b"]}}}}, {"a": 1}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"minProperties": 2}}, {"a": 1}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"maxProperties": 1}}, {"a": 1, "b": 2}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"patternRequired": ["^a"]}}, {"b": 1}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"unevaluatedProperties": False}}, {"x": 1}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"patternProperties": {"^a": {"type": "string"}}}}, {"abc": "ok"}) or "",
    ]
    checks.append((
        "mcp_schema_object_structure_keyword_existing_guard",
        objruntime[0] == "abc must be string"
        and objruntime[1] == "unknown argument: x"
        and objruntime[2] == "missing dependent required argument: b"
        and objruntime[3] == "property name 'a' must be at least 2 characters"
        and objruntime[4] == "missing required argument: b"
        and objruntime[5] == "arguments must have at least 2 properties"
        and objruntime[6] == "arguments must have at most 1 properties"
        and objruntime[7] == "arguments must contain a property matching pattern: ^a"
        and objruntime[8] == "unknown argument: x"
        and objruntime[9] == "",
        objruntime,
    ))

    # 123. combinator keyword shapes schema-wide, including hidden bad siblings
    comb_shape_errors = []
    for inst in ("x", [1, 2], {"a": 1}, 5, True, None):
        cases = [
            ({"allOf": 5}, "allOf must be a list"),
            ({"allOf": [5]}, "allOf values must be schema objects"),
            ({"anyOf": 5}, "anyOf must be a non-empty list"),
            ({"anyOf": []}, "anyOf must be a non-empty list"),
            ({"anyOf": [5]}, "anyOf values must be schema objects"),
            ({"oneOf": 5}, "oneOf must be a non-empty list"),
            ({"oneOf": []}, "oneOf must be a non-empty list"),
            ({"oneOf": [5]}, "oneOf values must be schema objects"),
            ({"not": 5}, "not must be a schema object"),
            ({"if": 5}, "if must be a schema object"),
            ({"then": 5}, "then must be a schema object"),
            ({"else": 5}, "else must be a schema object"),
            ({"anyOf": [{"type": "string"}, 5]}, "anyOf values must be schema objects"),
            ({"oneOf": [{"type": "string"}, 5]}, "oneOf values must be schema objects"),
            ({"allOf": [{"type": "string"}, None]}, "allOf values must be schema objects"),
        ]
        for schema, expected in cases:
            got = s33_validate({"name": "fixture", "inputSchema": schema}, inst) or ""
            want = f"invalid schema for arguments: {expected}"
            if got != want:
                comb_shape_errors.append(f"{schema} {inst!r} -> {got!r} != {want!r}")
    checks.append(("mcp_schema_combinator_keyword_shape", all(e == "" for e in comb_shape_errors), comb_shape_errors[:10]))

    # 124. combinator order, nested labels, and shape precedence over value errors
    combguard = [
        s33_validate({"name": "fixture", "inputSchema": {"allOf": 5, "anyOf": 5}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"anyOf": 5, "oneOf": 5}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"oneOf": 5, "not": 5}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"not": 5, "if": 5}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"if": 5, "then": 5}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"then": 5, "else": 5}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"else": 5, "type": "integer"}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"anyOf": [{"type": "string"}, 5], "oneOf": 5}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"oneOf": [{"type": "string"}, 5], "not": 5}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"oneOf": [{"type": "string"}, {"type": "integer"}], "else": 5}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"type": "object", "properties": {"x": {"anyOf": [{"type": "string"}, 5]}}}}, {"x": "s"}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"type": "object", "properties": {"x": {"if": 5}}}}, {"x": "s"}) or "",
    ]
    checks.append((
        "mcp_schema_combinator_keyword_shape_guard",
        combguard[0] == "invalid schema for arguments: allOf must be a list"
        and combguard[1] == "invalid schema for arguments: anyOf must be a non-empty list"
        and combguard[2] == "invalid schema for arguments: oneOf must be a non-empty list"
        and combguard[3] == "invalid schema for arguments: not must be a schema object"
        and combguard[4] == "invalid schema for arguments: if must be a schema object"
        and combguard[5] == "invalid schema for arguments: then must be a schema object"
        and combguard[6] == "invalid schema for arguments: else must be a schema object"
        and combguard[7] == "invalid schema for arguments: anyOf values must be schema objects"
        and combguard[8] == "invalid schema for arguments: oneOf values must be schema objects"
        and combguard[9] == "invalid schema for arguments: else must be a schema object"
        and combguard[10] == "invalid schema for x: anyOf values must be schema objects"
        and combguard[11] == "invalid schema for x: if must be a schema object",
        combguard,
    ))

    # 125. valid combinator schema values accepted across instance types
    combval = []
    for probe in [
        ({"allOf": []}, "x"),
        ({"allOf": [{"type": "string"}]}, "x"),
        ({"anyOf": [{"type": "string"}, {"type": "integer"}]}, "x"),
        ({"oneOf": [{"type": "string"}, {"type": "integer"}]}, "x"),
        ({"not": {"type": "integer"}}, "x"),
        ({"if": {"type": "string"}, "then": {"minLength": 1}, "else": {"type": "integer"}}, "x"),
        ({"then": {}, "else": {}}, "x"),
    ]:
        combval.append(s33_validate({"name": "fixture", "inputSchema": probe[0]}, probe[1]) or "")
    checks.append(("mcp_schema_combinator_keyword_values", all(e == "" for e in combval), combval))

    # 126. existing combinator runtime constraints keep behavior and error messages
    combruntime = [
        s33_validate({"name": "fixture", "inputSchema": {"allOf": [{"type": "string"}]}}, 5) or "",
        s33_validate({"name": "fixture", "inputSchema": {"anyOf": [{"type": "string"}, {"type": "integer"}]}}, 1.5) or "",
        s33_validate({"name": "fixture", "inputSchema": {"oneOf": [{"type": "string"}, {"minLength": 1}]}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"not": {"type": "string"}}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"if": {"type": "string"}, "then": {"minLength": 2}}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"if": {"type": "integer"}, "else": {"type": "integer"}}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"not": {"$ref": "https://example.com/schema.json"}}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"if": {"$ref": "https://example.com/schema.json"}}}, "x") or "",
    ]
    checks.append((
        "mcp_schema_combinator_keyword_existing_guard",
        combruntime[0] == "arguments must be string"
        and combruntime[1] == "arguments must match at least one anyOf schema"
        and combruntime[2] == "arguments must match exactly one oneOf schema"
        and combruntime[3] == "arguments must not match the not schema"
        and combruntime[4] == "arguments must be at least 2 characters"
        and combruntime[5] == "arguments must be integer"
        and combruntime[6] == "unsupported schema reference: https://example.com/schema.json"
        and combruntime[7] == "unsupported schema reference: https://example.com/schema.json",
        combruntime,
    ))


    # 127. nested subschema shapes schema-wide even when no argument reaches them
    nested_shape_errors = []
    nested_cases = [
        ({"type": "object", "properties": {"unused": {"allOf": 5}}}, {}, "invalid schema for unused: allOf must be a list"),
        ({"type": "object", "properties": {"unused": {"items": {"anyOf": []}}}}, {}, "invalid schema for unused[]: anyOf must be a non-empty list"),
        ({"$defs": {"bad": {"patternProperties": {"[": {}}}}, "type": "object"}, {}, "invalid schema for bad: patternProperties pattern must be a valid regex"),
        ({"definitions": {"d": {"title": 5}}, "type": "object"}, {}, "invalid schema for d: title must be a string"),
        ({"patternProperties": {"^x$": {"required": ["a", "a"]}}}, {}, "invalid schema for ^x$: required must not contain duplicate entries"),
        ({"dependentSchemas": {"flag": {"oneOf": []}}}, {}, "invalid schema for flag: oneOf must be a non-empty list"),
        ({"additionalProperties": {"not": 5}}, {}, "invalid schema for arguments.additionalProperties: not must be a schema object"),
        ({"propertyNames": {"type": "bogus"}}, {}, "invalid schema for arguments.propertyNames: unknown type: bogus"),
        ({"prefixItems": [{"allOf": 5}]}, [], "invalid schema for arguments[0]: allOf must be a list"),
        ({"items": [{"anyOf": []}]}, [], "invalid schema for arguments[0]: anyOf must be a non-empty list"),
        ({"items": [{}], "additionalItems": {"if": 5}}, [], "invalid schema for arguments.additionalItems: if must be a schema object"),
        ({"unevaluatedItems": {"then": 5}}, [], "invalid schema for arguments.unevaluatedItems: then must be a schema object"),
        ({"properties": {"unused": {"contains": {"oneOf": 5}}}}, {}, "invalid schema for unused.contains: oneOf must be a non-empty list"),
        ({"contentSchema": {"minimum": True}}, {}, "invalid schema for arguments.contentSchema: minimum must be a number"),
        ({"properties": {"unused": {"allOf": [{"anyOf": [{"type": "bogus"}]}]}}}, {}, "invalid schema for unused.allOf[0].anyOf[0]: unknown type: bogus"),
        ({"not": {"type": "integer", "properties": {"x": {"required": "a"}}}}, {}, "invalid schema for x: required must be a list of strings"),
        ({"properties": {"unused": {"if": {"type": "integer", "then": 5}}}}, {}, "invalid schema for unused.if: then must be a schema object"),
    ]
    for schema, inst, want in nested_cases:
        got = s33_validate({"name": "fixture", "inputSchema": schema}, inst) or ""
        if got != want:
            nested_shape_errors.append(f"{schema} {inst!r} -> {got!r} != {want!r}")
    checks.append(("mcp_schema_nested_subschema_shape", all(e == "" for e in nested_shape_errors), nested_shape_errors[:10]))

    # 128. fixed traversal order and runtime error precedence preserved
    nested_guard = [
        s33_validate({"name": "fixture", "inputSchema": {"$defs": {"a": {"allOf": 5}}, "properties": {"b": {"title": 5}}}}, {}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"definitions": {"d": {"title": 5}}, "$defs": {"a": {"title": 5}}}}, {}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"properties": {"b": {"title": 5}}, "patternProperties": {"^x$": {"title": 5}}}}, {}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"patternProperties": {"^x$": {"title": 5}}, "dependentSchemas": {"flag": {"title": 5}}}}, {}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"properties": {"unused": {"not": {"title": 5}, "allOf": [{"title": 5}]}}}}, {}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"required": ["x"], "properties": {"unused": {"allOf": 5}}}}, {}) or "",
    ]
    checks.append((
        "mcp_schema_nested_subschema_shape_guard",
        nested_guard[0] == "invalid schema for a: allOf must be a list"
        and nested_guard[1] == "invalid schema for a: title must be a string"
        and nested_guard[2] == "invalid schema for b: title must be a string"
        and nested_guard[3] == "invalid schema for ^x$: title must be a string"
        and nested_guard[4] == "invalid schema for unused.allOf[0]: title must be a string"
        and nested_guard[5] == "missing required argument: x",
        nested_guard,
    ))

    # 129. valid nested schemas accepted across instance types and unused definitions
    nestedval = []
    for schema, inst in [
        ({"type": "object", "properties": {"unused": {"allOf": [{"type": "string"}]}}}, {}),
        ({"type": "object", "properties": {"unused": {"items": {"anyOf": [{"type": "string"}, {"type": "integer"}]}}}}, {}),
        ({"type": "array", "properties": {"unused": {"allOf": [{"type": "string"}]}}}, []),
        ({"$defs": {"ok": {"type": "integer", "minimum": 1}}, "type": "object"}, {}),
        ({"definitions": {"ok": {"type": "string", "minLength": 1}}, "type": "object"}, {}),
    ]:
        nestedval.append(s33_validate({"name": "fixture", "inputSchema": schema}, inst) or "")
    checks.append(("mcp_schema_nested_subschema_values", all(e == "" for e in nestedval), nestedval))

    # 130. existing runtime values and unreferenced definition behavior after tree validation
    nestedruntime = [
        s33_validate({"name": "fixture", "inputSchema": {"type": "object", "properties": {"x": {"type": "integer"}}}}, {"x": "s"}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"type": "object", "properties": {"x": {"type": "integer"}}}}, {"x": 1}) or "",
        s33_validate({"name": "fixture", "inputSchema": {"$defs": {"bad": {"type": "bogus"}}, "type": "string"}}, "x") or "",
        s33_validate({"name": "fixture", "inputSchema": {"allOf": [{"type": "string"}]}}, 5) or "",
        s33_validate({"name": "fixture", "inputSchema": {"not": {"type": "string"}}}, "x") or "",
    ]
    checks.append((
        "mcp_schema_nested_subschema_existing_guard",
        nestedruntime[0] == "x must be integer"
        and nestedruntime[1] == ""
        and nestedruntime[2] == "invalid schema for bad: unknown type: bogus"
        and nestedruntime[3] == "arguments must be string"
        and nestedruntime[4] == "arguments must not match the not schema",
        nestedruntime,
    ))

ok = True
for name, passed, errs in checks:
    print(f"[{'PASS' if passed else 'FAIL'}] {name}")
    for e in errs:
        print(f"  error: {e}")
    ok = ok and passed
print("NEGATIVE_PROOF_OVERALL=" + ("0" if ok else "1"))
raise SystemExit(0 if ok else 1)
