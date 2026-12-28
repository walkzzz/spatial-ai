#!/usr/bin/env python3
"""Create S35 negative_proof.py from S34 baseline plus four summary/MCP classes."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
src = (ROOT / ".csiv/s34/negative_proof.py").read_text(encoding="utf-8")
text = src.replace("\r\n", "\n")

old_header = '''"""S34 negative proof: mutate temp copies / fixtures and show validators name failures.

Twenty-four classes (S33 twenty-one plus three RAG retrieval evaluation gate classes):
1-21. S33 skill/rule/manifest/RAG/benchmark/MCP/RAG payload/schema combinators
22. RAG eval missing expected source fails recall threshold and CLI exits 1
23. RAG eval threshold breach fails MRR threshold and names metric
24. RAG eval malformed/invalid dataset raises named ValueError and CLI exits 2
"""'''
new_header = '''"""S35 negative proof: mutate temp copies / fixtures and show validators name failures.

Twenty-eight classes (S34 twenty-four plus four RAG eval summary / MCP exposure classes):
1-21. S33 skill/rule/manifest/RAG/benchmark/MCP/RAG payload/schema combinators
22. RAG eval missing expected source fails recall threshold and CLI exits 1
23. RAG eval threshold breach fails MRR threshold and names metric
24. RAG eval malformed/invalid dataset raises named ValueError and CLI exits 2
25. RAG eval summary stale metrics/query row are named and CLI exits 1
26. RAG eval summary missing file is named and CLI exits 2
27. RAG eval summary corrupt JSON/non-object and malformed dataset build errors exit 2
28. MCP get_rag_eval_summary unknown query and invalid query_id are rejected
"""'''
assert old_header in text
text = text.replace(old_header, new_header, 1)

old_load = '''rag_spec = importlib.util.spec_from_file_location("rag_s34_negative", ROOT / "agent/rag/rag.py")
rag = importlib.util.module_from_spec(rag_spec)
sys.modules[rag_spec.name] = rag
rag_spec.loader.exec_module(rag)'''
new_load = '''if str(ROOT / "agent/rag") not in sys.path:
    sys.path.insert(0, str(ROOT / "agent/rag"))

rag_spec = importlib.util.spec_from_file_location("rag", ROOT / "agent/rag/rag.py")
rag = importlib.util.module_from_spec(rag_spec)
sys.modules[rag_spec.name] = rag
rag_spec.loader.exec_module(rag)

es_spec = importlib.util.spec_from_file_location("eval_summary", ROOT / "agent/rag/eval_summary.py")
es = importlib.util.module_from_spec(es_spec)
sys.modules[es_spec.name] = es
es_spec.loader.exec_module(es)'''
assert old_load in text
text = text.replace(old_load, new_load, 1)

anchor = '''
ok = True
for name, passed, errs in checks:'''
extra = '''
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
        input="\\n".join(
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
        ) + "\\n",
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

    ok = True
    for name, passed, errs in checks:'''

assert anchor in text
text = text.replace(anchor, extra, 1)
out = ROOT / ".csiv/s35/negative_proof.py"
out.write_bytes(text.replace("\n", "\r\n").encode("utf-8"))
print("wrote", out)