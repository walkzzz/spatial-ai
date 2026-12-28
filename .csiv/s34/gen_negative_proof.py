from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
src = (ROOT / ".csiv/s33/negative_proof.py").read_text(encoding="utf-8")
src = src.replace(
    '''"""S33 negative proof: mutate temp copies / fixtures and show validators name failures.

Twenty-one classes (S32 eighteen plus three schema combinator classes):
1-18. S32 skill/rule/manifest/RAG/benchmark/MCP/RAG payload/schema constraints
19. MCP schema allOf violation and malformed allOf
20. MCP schema anyOf violation and malformed anyOf
21. MCP schema local $ref resolution and external/missing/cycle rejection
"""''',
    '''"""S34 negative proof: mutate temp copies / fixtures and show validators name failures.

Twenty-four classes (S33 twenty-one plus three RAG retrieval evaluation gate classes):
1-21. S33 skill/rule/manifest/RAG/benchmark/MCP/RAG payload/schema combinators
22. RAG eval missing expected source fails recall threshold and CLI exits 1
23. RAG eval threshold breach fails MRR threshold and names metric
24. RAG eval malformed/invalid dataset raises named ValueError and CLI exits 2
"""''',
)
src = src.replace('"rag_s33_negative"', '"rag_s34_negative"')
marker = '\nok = True\nfor name, passed, errs in checks:\n'
if marker not in src:
    raise SystemExit("negative proof marker not found")
addition = '''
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

'''
src = src.replace(marker, addition + marker, 1)
out = ROOT / ".csiv/s34/negative_proof.py"
out.write_text(src, encoding="utf-8")
print("wrote", out)