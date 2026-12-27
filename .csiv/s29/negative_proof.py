#!/usr/bin/env python3
"""S29 negative proof: mutate temp copies / fixtures and show validators name failures.

Seven classes:
1. Skills missing front matter
2. Rules missing R12
3. Knowledge manifest referencing missing file
4. Manifest missing entrypoint
5. RAG saved index stale in chunks[0].text (field path must be named)
6. Benchmark summary stale in suites[0].dataset.records (field path must be named)
7. Benchmark summary missing (path must be named in error)
"""
import importlib.util
import json
import shutil
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("agent_tests", ROOT / "agent/tests/test_agent_delivery.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

bs_spec = importlib.util.spec_from_file_location("benchmark_summary", ROOT / "agent/benchmark_summary.py")
bs = importlib.util.module_from_spec(bs_spec)
bs_spec.loader.exec_module(bs)


def fresh_copy(tmp: Path) -> Path:
    shutil.copytree(ROOT / "agent", tmp / "agent")
    shutil.copy2(ROOT / "AGENTS.md", tmp / "AGENTS.md")
    shutil.copytree(ROOT / ".cursor", tmp / ".cursor")
    return tmp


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
    idx["chunks"][0]["text"] = idx["chunks"][0]["text"] + "\nS29-NEGATIVE-MUTATION"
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

ok = True
for name, passed, errs in checks:
    print(f"[{'PASS' if passed else 'FAIL'}] {name}")
    for e in errs:
        print(f"  error: {e}")
    ok = ok and passed
print("NEGATIVE_PROOF_OVERALL=" + ("0" if ok else "1"))
raise SystemExit(0 if ok else 1)