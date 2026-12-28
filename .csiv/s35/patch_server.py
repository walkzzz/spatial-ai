#!/usr/bin/env python3
"""Apply S35 MCP server contract updates preserving CRLF line endings."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PATH = ROOT / "agent/mcp/server.py"
text = PATH.read_text(encoding="utf-8").replace("\r\n", "\n")


def replace_once(old: str, new: str) -> None:
    global text
    assert old in text, f"missing anchor: {old[:80]!r}"
    text = text.replace(old, new, 1)


replace_once('SERVER_VERSION = "1.7.0"', 'SERVER_VERSION = "1.8.0"')

replace_once(
    '"description": "Run the fixed S34 documentation/manifest audit script (.csiv/s34/doc_audit.py) and return its exit code and output tail. Read-only for repository sources.",',
    '"description": "Run the fixed S35 documentation/manifest audit script (.csiv/s35/doc_audit.py) and return its exit code and output tail. Read-only for repository sources.",',
)

tool_anchor = '''            "additionalProperties": False,
        },
    },
]

PROMPTS'''
tool_addition = '''            "additionalProperties": False,
        },
    },
    {
        "name": "get_rag_eval_summary",
        "description": "Read the machine-readable RAG retrieval eval summary (agent/rag/eval-summary.json) generated from the fixed eval set. Optionally filter by exact query id.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query_id": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 128,
                    "pattern": "^[a-z0-9][a-z0-9_-]*$",
                    "description": "Optional exact query id, e.g. postgis_pool",
                }
            },
            "additionalProperties": False,
        },
    },
]

PROMPTS'''
replace_once(tool_anchor, tool_addition)

resource_anchor = '''    resources.append(
        {
            "uri": "spatialai://benchmarks/summary.json",
            "name": "Benchmark summary",
            "description": "Machine-readable summary of committed public benchmark evidence",
            "mimeType": "application/json",
        }
    )
    return resources'''
resource_addition = '''    resources.append(
        {
            "uri": "spatialai://benchmarks/summary.json",
            "name": "Benchmark summary",
            "description": "Machine-readable summary of committed public benchmark evidence",
            "mimeType": "application/json",
        }
    )
    resources.append(
        {
            "uri": "spatialai://rag/eval-summary.json",
            "name": "RAG eval summary",
            "description": "Machine-readable summary of the fixed offline RAG retrieval evaluation",
            "mimeType": "application/json",
        }
    )
    return resources'''
replace_once(resource_anchor, resource_addition)

replace_once(
    '''    elif parsed.netloc == "rag":
        if name != "config.json":
            raise ValueError("invalid rag resource name")
        path = AGENT_ROOT / "rag" / name''',
    '''    elif parsed.netloc == "rag":
        if name not in {"config.json", "eval-summary.json"}:
            raise ValueError("invalid rag resource name")
        path = AGENT_ROOT / "rag" / name''',
)

call_anchor = '''    if name == "run_project_check":'''
call_addition = '''    if name == "get_rag_eval_summary":
        query_filter = args.get("query_id")
        summary_path = AGENT_ROOT / "rag" / "eval-summary.json"
        if not summary_path.is_file():
            return _tool_result("RAG eval summary not found: agent/rag/eval-summary.json", is_error=True)
        try:
            data = json.loads(summary_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as exc:
            return _tool_result(f"failed to parse RAG eval summary: {exc}", is_error=True)
        if not isinstance(data, dict):
            return _tool_result("failed to parse RAG eval summary: expected JSON object", is_error=True)
        evaluation = data.get("evaluation")
        if not isinstance(evaluation, dict):
            evaluation = {}
        queries = evaluation.get("queries")
        if not isinstance(queries, list):
            queries = []
        if query_filter is not None:
            queries = [q for q in queries if isinstance(q, dict) and q.get("id") == query_filter]
            if not queries:
                return _tool_result(f"query not found: {query_filter}", is_error=True)
        return _tool_result(
            {
                "summary_path": summary_path.relative_to(REPO_ROOT).as_posix(),
                "schema_version": data.get("schema_version"),
                "sprint": data.get("sprint"),
                "generated_by": data.get("generated_by"),
                "dataset": data.get("dataset"),
                "index": data.get("index"),
                "metrics": evaluation.get("metrics"),
                "passed": evaluation.get("passed"),
                "failures": evaluation.get("failures", []),
                "count": len(queries),
                "queries": queries,
            }
        )

    if name == "run_project_check":'''
replace_once(call_anchor, call_addition)

replace_once(
    'script = REPO_ROOT / ".csiv" / "s34" / "doc_audit.py"',
    'script = REPO_ROOT / ".csiv" / "s35" / "doc_audit.py"',
)

PATH.write_bytes(text.replace("\n", "\r\n").encode("utf-8"))
print("server.py updated for S35")