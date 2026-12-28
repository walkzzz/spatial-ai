#!/usr/bin/env python3
"""S35 machine-readable summary of the fixed offline RAG retrieval evaluation."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

RAG_DIR = Path(__file__).resolve().parent
REPO_ROOT = RAG_DIR.parents[1]
if str(RAG_DIR) not in sys.path:
    sys.path.insert(0, str(RAG_DIR))

from rag import (  # noqa: E402
    DEFAULT_CONFIG,
    DEFAULT_EVAL,
    EVAL_VERSION,
    build_index,
    compare_payloads,
    evaluate_retrieval,
    load_eval_dataset,
)

DEFAULT_SUMMARY = RAG_DIR / "eval-summary.json"
SCHEMA_VERSION = 1
SPRINT = "S35-RAG-EVAL-SUMMARY-MCP"
GENERATED_BY = "agent/rag/eval_summary.py"


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _display_path(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except (OSError, ValueError):
        return str(path).replace("\\", "/")


def build_summary(
    repo_root: Path | str = REPO_ROOT,
    *,
    dataset_path: Path | str = DEFAULT_EVAL,
    config_path: Path | str = DEFAULT_CONFIG,
) -> dict[str, Any]:
    """Build the summary from a live default-config index and the fixed eval set."""
    root = Path(repo_root).resolve()
    dataset_file = Path(dataset_path)
    dataset = load_eval_dataset(dataset_file, repo_root=root)
    index = build_index(root, Path(config_path))
    evaluation = evaluate_retrieval(index, dataset)
    stats = index.stats()
    return {
        "schema_version": SCHEMA_VERSION,
        "sprint": SPRINT,
        "generated_by": GENERATED_BY,
        "dataset": {
            "path": _display_path(dataset_file, root),
            "sha256": _sha256(dataset_file),
            "eval_version": EVAL_VERSION,
        },
        "index": {
            "sources": stats["sources"],
            "chunks": stats["chunks"],
            "vocabulary": stats["vocabulary"],
        },
        "evaluation": evaluation,
    }


def write_summary(
    out_path: Path | str = DEFAULT_SUMMARY,
    repo_root: Path | str = REPO_ROOT,
    *,
    dataset_path: Path | str = DEFAULT_EVAL,
    config_path: Path | str = DEFAULT_CONFIG,
) -> dict[str, Any]:
    payload = build_summary(repo_root, dataset_path=dataset_path, config_path=config_path)
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return payload


def check_saved_summary(
    summary_path: Path | str = DEFAULT_SUMMARY,
    repo_root: Path | str = REPO_ROOT,
    *,
    dataset_path: Path | str = DEFAULT_EVAL,
    config_path: Path | str = DEFAULT_CONFIG,
    max_diffs: int = 50,
) -> dict[str, Any]:
    root = Path(repo_root).resolve()
    path = Path(summary_path)
    display = _display_path(path, root)
    result: dict[str, Any] = {
        "check": "rag-eval-summary",
        "passed": False,
        "path": display,
        "queries": 0,
        "metrics": {},
        "mismatches": [],
        "error": None,
    }
    try:
        raw = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        result["error"] = f"RAG eval summary not found: {display}"
        return result
    except OSError as exc:
        result["error"] = f"cannot read RAG eval summary: {display}: {exc}"
        return result
    try:
        saved = json.loads(raw)
    except json.JSONDecodeError as exc:
        result["error"] = f"invalid RAG eval summary JSON: {display}: {exc}"
        return result
    if not isinstance(saved, dict):
        result["error"] = f"invalid RAG eval summary JSON: {display}: expected JSON object"
        return result
    try:
        live = build_summary(root, dataset_path=dataset_path, config_path=config_path)
    except (ValueError, OSError) as exc:
        result["error"] = f"cannot evaluate live RAG summary: {exc}"
        return result
    mismatches = compare_payloads(live, saved, max_diffs=max_diffs)
    evaluation = live["evaluation"]
    if not evaluation["passed"]:
        failures = "; ".join(evaluation.get("failures", [])) or "threshold failure"
        mismatches.append(f"evaluation.passed live=false: {failures}")
    result["queries"] = evaluation["query_count"]
    result["metrics"] = evaluation["metrics"]
    result["mismatches"] = mismatches
    result["passed"] = not mismatches
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build or check the SpatialAI machine-readable RAG retrieval eval summary"
    )
    sub = parser.add_subparsers(dest="command", required=True)
    build_p = sub.add_parser("build", help="evaluate and write agent/rag/eval-summary.json")
    build_p.add_argument("--out", default=str(DEFAULT_SUMMARY))
    build_p.add_argument("--dataset", default=str(DEFAULT_EVAL))
    build_p.add_argument("--config", default=str(DEFAULT_CONFIG))
    check_p = sub.add_parser("check", help="verify saved summary matches a live evaluation")
    check_p.add_argument("--file", default=str(DEFAULT_SUMMARY))
    check_p.add_argument("--dataset", default=str(DEFAULT_EVAL))
    check_p.add_argument("--config", default=str(DEFAULT_CONFIG))
    args = parser.parse_args(argv)

    try:
        if args.command == "build":
            payload = write_summary(
                args.out, REPO_ROOT, dataset_path=args.dataset, config_path=args.config
            )
            evaluation = payload["evaluation"]
            metrics = evaluation["metrics"]
            print(
                f"RAG EVAL SUMMARY BUILT path={_display_path(Path(args.out), REPO_ROOT)} "
                f"queries={evaluation['query_count']} k={evaluation['k']} "
                f"passed={str(evaluation['passed']).lower()} "
                f"recall_at_k={metrics['recall_at_k']:.4f} "
                f"mrr_at_k={metrics['mrr_at_k']:.4f} "
                f"ndcg_at_k={metrics['ndcg_at_k']:.4f}"
            )
            return 0
        result = check_saved_summary(
            args.file, REPO_ROOT, dataset_path=args.dataset, config_path=args.config
        )
        if result["error"]:
            print(f"RAG EVAL SUMMARY CHECK FAIL path={result['path']} error={result['error']}")
            return 2
        if not result["passed"]:
            print(
                f"RAG EVAL SUMMARY CHECK FAIL path={result['path']} "
                f"mismatches={len(result['mismatches'])}"
            )
            for item in result["mismatches"]:
                print(f" - {item}")
            return 1
        metrics = result["metrics"]
        print(
            f"RAG EVAL SUMMARY CHECK OK path={result['path']} "
            f"queries={result['queries']} "
            f"recall_at_k={metrics['recall_at_k']:.4f} "
            f"mrr_at_k={metrics['mrr_at_k']:.4f} "
            f"ndcg_at_k={metrics['ndcg_at_k']:.4f}"
        )
        return 0
    except (ValueError, OSError) as exc:
        print(f"RAG ERROR: {exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())