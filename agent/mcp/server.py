#!/usr/bin/env python3
"""SpatialAI MCP server (stdio, JSON-RPC 2.0, zero third-party dependencies).

Supported MCP methods:
- initialize, notifications/initialized, ping
- tools/list, tools/call
- resources/list, resources/read, resources/templates/list
- prompts/list, prompts/get

Run:
    python agent/mcp/server.py
"""

from __future__ import annotations

import datetime as _datetime
import ipaddress as _ipaddress
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

AGENT_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = AGENT_ROOT.parent
RAG_DIR = AGENT_ROOT / "rag"
if str(RAG_DIR) not in sys.path:
    sys.path.insert(0, str(RAG_DIR))

from rag import KnowledgeIndex, build_index, check_saved_index  # noqa: E402

SERVER_NAME = "spatial-ai-agent"
SERVER_VERSION = "1.32.0"
DEFAULT_PROTOCOL_VERSION = "2024-11-05"

ALLOWED_READ_ROOTS = [
    AGENT_ROOT / "knowledge",
    AGENT_ROOT / "skills",
    AGENT_ROOT / "rules",
    REPO_ROOT / "docs",
]
ALLOWED_ROOT_FILES = [
    REPO_ROOT / "README.md",
    REPO_ROOT / "CHANGELOG.md",
    REPO_ROOT / "CONTRIBUTING.md",
    REPO_ROOT / "AGENTS.md",
]
ALLOWED_SUFFIXES = {".md", ".mdc", ".json", ".txt"}
MAX_READ_CHARS = 24000

MODULE_DESCRIPTIONS = {
    "core": "foundations: Vec3/Mat3/Pose, Status/StatusOr, logging, config, version",
    "geometry": "geometric kernel: pinhole camera, SO(3)/SE(3)",
    "perception": "spatial perception: depth->cloud, voxel grid, ICP, 3D NMS",
    "reasoning": "spatial reasoning: qualitative relations, 3D scene graph",
    "generation": "spatial generation: generator interface, SDS, structured latent",
    "reconstruction": "3D reconstruction: triangulation, reprojection, Gaussian splats/3DGS PLY",
    "slam": "SLAM and multi-view geometry: odometry, pose graph, IMU, GTSAM/Ceres backends",
    "embodied": "embodied navigation: occupancy grid, A* planner",
    "gis": "geospatial data and retrieval: geohash, WGS84/ECEF, spatial index backends",
}

TOOLS: list[dict[str, Any]] = [
    {
        "name": "search_knowledge",
        "description": "Search the SpatialAI docs/knowledge base/skills/rules with offline BM25 RAG; when config.json enables an optional embedding backend (e.g. hashed_ngram) the index fuses BM25 with sparse feature-hash cosine. Returns ranked chunks with path, heading, line range, snippet and embedding_score.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 2000,
                    "pattern": "\\S",
                    "description": "Natural-language or API-keyword query",
                },
                "top_k": {"type": "integer", "minimum": 1, "maximum": 20, "default": 5},
            },
            "required": ["query"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_document",
        "description": "Read a Markdown/JSON deliverable inside the allowed knowledge/docs/skills/rules roots. Rejects path traversal and non-allowed files.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 512,
                    "pattern": "^[A-Za-z0-9._/-]+$",
                    "description": "Repo-relative path, e.g. docs/build.md",
                },
                "max_chars": {"type": "integer", "minimum": 1, "maximum": 24000, "default": 8000},
            },
            "required": ["path"],
            "additionalProperties": False,
        },
    },
    {
        "name": "list_modules",
        "description": "List SpatialAI modules, CMake targets and public headers discovered from modules/*/include.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "get_project_status",
        "description": "Return repository branch/head, module/doc counts and the current .csiv/state.json summary.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "list_skills",
        "description": "List project-local Skills under agent/skills with name, description and path.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "get_skill",
        "description": "Read one project-local Skill (agent/skills/<name>/SKILL.md).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 64,
                    "pattern": "^[a-z0-9][a-z0-9-]*$",
                    "description": "Skill directory name, e.g. spatial-ai-gis",
                }
            },
            "required": ["name"],
            "additionalProperties": False,
        },
    },
    {
        "name": "git_status",
        "description": "Read-only git status summary (branch, head, changed files) for the repository.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "run_project_check",
        "description": "Run a whitelisted local check: 'agent-tests' (Agent delivery tests) or 'ctest' (existing build directory).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "check": {"type": "string", "enum": ["agent-tests", "ctest"]},
                "build_dir": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 128,
                    "pattern": "^[A-Za-z0-9][A-Za-z0-9._/-]*$",
                    "default": "build",
                    "description": "Repo-relative build* directory for ctest",
                },
            },
            "required": ["check"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_value_ledger",
        "description": "Read the SpatialAI value ledger (docs/value-ledger.json): seam levels, criterion registration, measured evidence, gaps and next actions. Optionally filter by seam name.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "seam": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 128,
                    "pattern": "^[A-Za-z][A-Za-z0-9_]*$",
                    "description": "Optional exact seam name, e.g. ISpatialIndex",
                },
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "run_doc_audit",
        "description": "Run the fixed S59 documentation/manifest audit script (.csiv/s59/doc_audit.py) and return its exit code and output tail. Read-only for repository sources.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "check_rag_index",
        "description": "Check the saved agent/rag/index.json against a live offline BM25 build and report field-level mismatches without writing files.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "get_benchmark_summary",
        "description": "Read the machine-readable benchmark summary (agent/benchmark-summary.json) generated from committed public benchmark evidence. Optionally filter by exact suite name.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "suite": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 128,
                    "pattern": "^[a-z0-9][a-z0-9-]*$",
                    "description": "Optional exact suite name, e.g. ourairports-rstar-bulk-s25",
                }
            },
            "additionalProperties": False,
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

PROMPTS: list[dict[str, Any]] = [
    {
        "name": "project-onboarding",
        "description": "Guide an agent through SpatialAI architecture, build, tests and project-local tools.",
        "arguments": [],
    },
    {
        "name": "gis-change-checklist",
        "description": "Checklist for making a GIS/PostGIS or spatial-index change with validation and evidence.",
        "arguments": [
            {"name": "goal", "description": "Optional change goal", "required": False},
        ],
    },
]

PROMPT_ARGUMENT_TYPES: dict[str, dict[str, str]] = {
    "project-onboarding": {},
    "gis-change-checklist": {"goal": "string"},
}

_INDEX: KnowledgeIndex | None = None


def get_index() -> KnowledgeIndex:
    global _INDEX
    if _INDEX is None:
        _INDEX = build_index(REPO_ROOT)
    return _INDEX


def _json_text(payload: Any) -> str:
    return json.dumps(payload, ensure_ascii=False, indent=2)


def _tool_result(payload: Any, is_error: bool = False) -> dict[str, Any]:
    text = payload if isinstance(payload, str) else _json_text(payload)
    return {"content": [{"type": "text", "text": text}], "isError": is_error}


def _is_within(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False


class _SchemaError(ValueError):
    pass


_SCHEMA_TYPES = ("string", "integer", "number", "boolean", "object", "array", "null")


def _schema_type_ok(value: Any, expected: str) -> bool:
    if expected == "string":
        return isinstance(value, str)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "object":
        return isinstance(value, dict)
    if expected == "array":
        return isinstance(value, list)
    if expected == "null":
        return value is None
    return False


_ANCHOR_NAME_RE = re.compile(r"[A-Za-z_][-A-Za-z0-9._]*\Z")
_SCHEMA_MAP_KEYWORDS = ("properties", "patternProperties", "dependentSchemas", "$defs", "definitions")
_SCHEMA_LIST_KEYWORDS = ("allOf", "anyOf", "oneOf", "prefixItems")
_SCHEMA_SINGLE_KEYWORDS = (
    "additionalItems",
    "additionalProperties",
    "unevaluatedItems",
    "unevaluatedProperties",
    "contains",
    "propertyNames",
    "if",
    "then",
    "else",
    "not",
)

_SUPPORTED_FORMATS = (
    "email",
    "uri",
    "date",
    "date-time",
    "time",
    "ipv4",
    "ipv6",
    "hostname",
    "uuid",
    "regex",
)
_EMAIL_RE = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+\Z")
_URI_SCHEME_RE = re.compile(r"[A-Za-z][A-Za-z0-9+.-]*\Z")
_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}\Z")
_TIME_RE = re.compile(
    r"(?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d(?:\.\d+)?(?:[Zz]|[+-](?:[01]\d|2[0-3]):[0-5]\d)?\Z"
)
_DATETIME_RE = re.compile(
    r"\d{4}-\d{2}-\d{2}[Tt](?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d(?:\.\d+)?(?:[Zz]|[+-](?:[01]\d|2[0-3]):[0-5]\d)\Z"
)
_HOST_LABEL_RE = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\Z")
_UUID_RE = re.compile(
    r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\Z"
)


def _is_valid_string_format(fmt: str, value: str) -> bool:
    if fmt == "email":
        return _EMAIL_RE.fullmatch(value) is not None
    if fmt == "uri":
        if any(ch.isspace() or ord(ch) < 32 or ord(ch) == 127 for ch in value):
            return False
        parsed = urlparse(value)
        if _URI_SCHEME_RE.fullmatch(parsed.scheme or "") is None:
            return False
        if parsed.scheme.lower() in ("http", "https", "ftp") and not parsed.netloc:
            return False
        return True
    if fmt == "date":
        if _DATE_RE.fullmatch(value) is None:
            return False
        try:
            _datetime.date.fromisoformat(value)
        except ValueError:
            return False
        return True
    if fmt == "time":
        if _TIME_RE.fullmatch(value) is None:
            return False
        try:
            _datetime.time.fromisoformat(value.replace("Z", "+00:00").replace("z", "+00:00"))
        except ValueError:
            return False
        return True
    if fmt == "date-time":
        if _DATETIME_RE.fullmatch(value) is None:
            return False
        normalized = value.replace("T", "t").replace("z", "Z")
        try:
            _datetime.datetime.fromisoformat(normalized.replace("Z", "+00:00").replace("t", "T"))
        except ValueError:
            return False
        return True
    if fmt == "ipv4":
        try:
            _ipaddress.IPv4Address(value)
        except ValueError:
            return False
        return True
    if fmt == "ipv6":
        if "%" in value:
            return False
        try:
            _ipaddress.IPv6Address(value)
        except ValueError:
            return False
        return True
    if fmt == "hostname":
        if not value or len(value) > 253:
            return False
        labels = value.split(".")
        return all(_HOST_LABEL_RE.fullmatch(part) is not None for part in labels)
    if fmt == "uuid":
        return _UUID_RE.fullmatch(value) is not None
    if fmt == "regex":
        try:
            re.compile(value)
        except re.error:
            return False
        return True
    return False


def _collect_anchor_matches(spec: Any, anchor: str, out: list[dict[str, Any]]) -> None:
    """Walk schema positions (not data-value keywords) and collect matching $anchor nodes."""
    if not isinstance(spec, dict):
        return
    if spec.get("$anchor") == anchor:
        out.append(spec)
    for key in _SCHEMA_MAP_KEYWORDS:
        mapping = spec.get(key)
        if isinstance(mapping, dict):
            for child in mapping.values():
                _collect_anchor_matches(child, anchor, out)
    for key in _SCHEMA_LIST_KEYWORDS:
        sequence = spec.get(key)
        if isinstance(sequence, list):
            for child in sequence:
                _collect_anchor_matches(child, anchor, out)
    items_spec = spec.get("items")
    if isinstance(items_spec, dict):
        _collect_anchor_matches(items_spec, anchor, out)
    elif isinstance(items_spec, list):
        for child in items_spec:
            _collect_anchor_matches(child, anchor, out)
    for key in _SCHEMA_SINGLE_KEYWORDS:
        _collect_anchor_matches(spec.get(key), anchor, out)


def _resolve_local_ref(ref: str, root: dict[str, Any]) -> Any:
    if ref == "#":
        return root
    if ref.startswith("#/"):
        current: Any = root
        for raw in ref[2:].split("/"):
            token = raw.replace("~1", "/").replace("~0", "~")
            if isinstance(current, dict) and token in current:
                current = current[token]
            elif isinstance(current, list) and token.isdigit() and int(token) < len(current):
                current = current[int(token)]
            else:
                raise _SchemaError(f"unresolved schema reference: {ref}")
        return current
    if ref.startswith("#") and len(ref) > 1:
        anchor = ref[1:]
        if _ANCHOR_NAME_RE.fullmatch(anchor) is None:
            raise _SchemaError(f"unsupported schema reference: {ref}")
        matches: list[dict[str, Any]] = []
        _collect_anchor_matches(root, anchor, matches)
        if not matches:
            raise _SchemaError(f"unresolved schema reference: {ref}")
        if len(matches) > 1:
            raise _SchemaError(f"duplicate schema anchor: {anchor}")
        return matches[0]
    raise _SchemaError(f"unsupported schema reference: {ref}")


def _is_json_value(value: Any) -> bool:
    if value is None or isinstance(value, (bool, str)):
        return True
    if isinstance(value, int):
        return True
    if isinstance(value, float):
        return math.isfinite(value)
    if isinstance(value, list):
        return all(_is_json_value(item) for item in value)
    if isinstance(value, dict):
        return all(isinstance(key, str) and _is_json_value(item) for key, item in value.items())
    return False


def _json_values_equal(left: Any, right: Any) -> bool:
    if isinstance(left, bool) or isinstance(right, bool):
        return isinstance(left, bool) and isinstance(right, bool) and left == right
    if left is None or right is None:
        return left is None and right is None
    if isinstance(left, (int, float)) or isinstance(right, (int, float)):
        if not (isinstance(left, (int, float)) and isinstance(right, (int, float))):
            return False
        if isinstance(left, float) and math.isnan(left):
            return False
        if isinstance(right, float) and math.isnan(right):
            return False
        return left == right
    if isinstance(left, str) or isinstance(right, str):
        return isinstance(left, str) and isinstance(right, str) and left == right
    if isinstance(left, list) or isinstance(right, list):
        return (
            isinstance(left, list)
            and isinstance(right, list)
            and len(left) == len(right)
            and all(_json_values_equal(a, b) for a, b in zip(left, right))
        )
    if isinstance(left, dict) or isinstance(right, dict):
        if not (isinstance(left, dict) and isinstance(right, dict)):
            return False
        if set(left) != set(right):
            return False
        return all(_json_values_equal(left[key], right[key]) for key in left)
    return False


def _is_schema_error(error: str) -> bool:
    return error.startswith((
        "invalid schema for ",
        "unsupported schema reference: ",
        "unresolved schema reference: ",
        "duplicate schema anchor: ",
        "schema reference cycle: ",
    ))


def _collect_evaluated(
    spec: Any,
    value: Any,
    root: dict[str, Any],
    ref_stack: tuple[str, ...],
) -> tuple[set[str], set[int]]:
    """Collect property keys and array indices evaluated by a successful schema."""
    evaluated_keys: set[str] = set()
    evaluated_items: set[int] = set()
    if not isinstance(spec, dict):
        return evaluated_keys, evaluated_items

    def merge(subschema: Any) -> None:
        keys, items = _collect_evaluated(subschema, value, root, ref_stack)
        evaluated_keys.update(keys)
        evaluated_items.update(items)

    if "$ref" in spec and isinstance(spec["$ref"], str):
        ref = spec["$ref"]
        if ref not in ref_stack:
            try:
                target = _resolve_local_ref(ref, root)
            except _SchemaError:
                target = None
            if isinstance(target, dict):
                keys, items = _collect_evaluated(target, value, root, ref_stack + (ref,))
                evaluated_keys.update(keys)
                evaluated_items.update(items)

    if isinstance(spec.get("allOf"), list):
        for subschema in spec["allOf"]:
            if isinstance(subschema, dict):
                merge(subschema)

    if isinstance(spec.get("anyOf"), list):
        for subschema in spec["anyOf"]:
            if isinstance(subschema, dict) and _validate_value_against_schema(
                "", value, subschema, root, ref_stack
            ) is None:
                merge(subschema)

    if isinstance(spec.get("oneOf"), list):
        for subschema in spec["oneOf"]:
            if isinstance(subschema, dict) and _validate_value_against_schema(
                "", value, subschema, root, ref_stack
            ) is None:
                merge(subschema)

    if isinstance(spec.get("if"), dict):
        condition_error = _validate_value_against_schema("", value, spec["if"], root, ref_stack)
        if condition_error is None:
            merge(spec["if"])
            if isinstance(spec.get("then"), dict):
                merge(spec["then"])
        elif isinstance(spec.get("else"), dict):
            merge(spec["else"])

    if isinstance(spec.get("dependentSchemas"), dict) and isinstance(value, dict):
        for trigger in sorted(spec["dependentSchemas"]):
            subschema = spec["dependentSchemas"][trigger]
            if trigger in value and isinstance(subschema, dict) and _validate_value_against_schema(
                "", value, subschema, root, ref_stack
            ) is None:
                merge(subschema)

    if isinstance(value, dict):
        properties = spec.get("properties")
        declared = properties if isinstance(properties, dict) else {}
        matched: set[str] = set()
        for key in value:
            if key in declared:
                matched.add(key)
        pattern_properties = spec.get("patternProperties")
        if isinstance(pattern_properties, dict):
            for pattern in pattern_properties:
                if not isinstance(pattern, str):
                    continue
                try:
                    compiled = re.compile(pattern)
                except re.error:
                    continue
                for key in value:
                    if compiled.search(key) is not None:
                        matched.add(key)
        evaluated_keys.update(matched)
        if "additionalProperties" in spec:
            evaluated_keys.update(set(value) - matched)
        if "unevaluatedProperties" in spec:
            evaluated_keys.update(set(value))

    if isinstance(value, list):
        covered: set[int] = set()
        prefix_items = spec.get("prefixItems")
        prefix_len = len(prefix_items) if isinstance(prefix_items, list) else 0
        if prefix_len:
            covered.update(range(min(prefix_len, len(value))))
        items_spec = spec.get("items")
        if isinstance(items_spec, dict):
            covered.update(range(prefix_len if prefix_len else 0, len(value)))
        elif isinstance(items_spec, list):
            covered.update(range(min(len(items_spec), len(value))))
            if "additionalItems" in spec:
                covered.update(range(len(items_spec), len(value)))
        contains_schema = spec.get("contains")
        if isinstance(contains_schema, dict):
            for index, item in enumerate(value):
                if _validate_value_against_schema(
                    "", item, contains_schema, root, ref_stack
                ) is None:
                    covered.add(index)
        if "unevaluatedItems" in spec:
            covered.update(range(len(value)))
        evaluated_items.update(covered)

    return evaluated_keys, evaluated_items


def _validate_array_structure_keyword_shapes(label: str, spec: dict[str, Any]) -> str | None:
    if "items" in spec:
        items_spec = spec["items"]
        if isinstance(items_spec, dict):
            pass
        elif isinstance(items_spec, list):
            if not items_spec:
                return f"invalid schema for {label}: items tuple must be a non-empty list of schema objects"
            for subschema in items_spec:
                if not isinstance(subschema, dict):
                    return f"invalid schema for {label}: items tuple must contain schema objects"
        else:
            return f"invalid schema for {label}: items must be a schema object"
    if "prefixItems" in spec:
        prefix_items = spec["prefixItems"]
        if not isinstance(prefix_items, list) or not prefix_items:
            return f"invalid schema for {label}: prefixItems must be a non-empty list of schema objects"
        for subschema in prefix_items:
            if not isinstance(subschema, dict):
                return f"invalid schema for {label}: prefixItems must contain schema objects"
    if "prefixItems" in spec and isinstance(spec.get("items"), list):
        return f"invalid schema for {label}: prefixItems cannot be combined with tuple items"
    if "additionalItems" in spec:
        additional_items = spec["additionalItems"]
        if not isinstance(additional_items, (bool, dict)):
            return f"invalid schema for {label}: additionalItems must be a boolean or schema object"
    if "unevaluatedItems" in spec:
        unevaluated_items = spec["unevaluatedItems"]
        if not isinstance(unevaluated_items, (bool, dict)):
            return f"invalid schema for {label}: unevaluatedItems must be a boolean or schema object"
    if "contains" in spec and not isinstance(spec["contains"], dict):
        return f"invalid schema for {label}: contains must be a schema object"
    if "minContains" in spec:
        bound = spec["minContains"]
        if not isinstance(bound, int) or isinstance(bound, bool) or bound < 0:
            return f"invalid schema for {label}: minContains must be a non-negative integer"
    if "maxContains" in spec:
        bound = spec["maxContains"]
        if not isinstance(bound, int) or isinstance(bound, bool) or bound < 0:
            return f"invalid schema for {label}: maxContains must be a non-negative integer"
    if "minContains" in spec and "maxContains" in spec and spec["minContains"] > spec["maxContains"]:
        return f"invalid schema for {label}: minContains must not exceed maxContains"
    return None


def _validate_object_structure_keyword_shapes(label: str, spec: dict[str, Any]) -> str | None:
    if "patternProperties" in spec:
        pattern_properties = spec["patternProperties"]
        if not isinstance(pattern_properties, dict):
            return f"invalid schema for {label}: patternProperties must be an object"
        for pattern, subschema in pattern_properties.items():
            if not isinstance(pattern, str):
                return f"invalid schema for {label}: patternProperties pattern must be a valid regex"
            try:
                re.compile(pattern)
            except re.error:
                return f"invalid schema for {label}: patternProperties pattern must be a valid regex"
            if not isinstance(subschema, dict):
                return f"invalid schema for {label}: patternProperties values must be schema objects"
    if "additionalProperties" in spec:
        additional_properties = spec["additionalProperties"]
        if not isinstance(additional_properties, (bool, dict)):
            return f"invalid schema for {label}: additionalProperties must be a boolean or schema object"
    if "unevaluatedProperties" in spec:
        unevaluated_properties = spec["unevaluatedProperties"]
        if not isinstance(unevaluated_properties, (bool, dict)):
            return f"invalid schema for {label}: unevaluatedProperties must be a boolean or schema object"
    if "dependentRequired" in spec:
        dependent_required = spec["dependentRequired"]
        if not isinstance(dependent_required, dict):
            return f"invalid schema for {label}: dependentRequired must be an object"
        for dependencies in dependent_required.values():
            if not isinstance(dependencies, list) or any(
                not isinstance(dependency, str) for dependency in dependencies
            ):
                return f"invalid schema for {label}: dependentRequired values must be lists of strings"
    if "propertyNames" in spec and not isinstance(spec["propertyNames"], dict):
        return f"invalid schema for {label}: propertyNames must be a schema object"
    if "dependentSchemas" in spec:
        dependent_schemas = spec["dependentSchemas"]
        if not isinstance(dependent_schemas, dict):
            return f"invalid schema for {label}: dependentSchemas must be an object"
        for subschema in dependent_schemas.values():
            if not isinstance(subschema, dict):
                return f"invalid schema for {label}: dependentSchemas values must be schema objects"
    if "minProperties" in spec:
        min_properties = spec["minProperties"]
        if not isinstance(min_properties, int) or isinstance(min_properties, bool) or min_properties < 0:
            return f"invalid schema for {label}: minProperties must be a non-negative integer"
    if "maxProperties" in spec:
        max_properties = spec["maxProperties"]
        if not isinstance(max_properties, int) or isinstance(max_properties, bool) or max_properties < 0:
            return f"invalid schema for {label}: maxProperties must be a non-negative integer"
    if "patternRequired" in spec:
        pattern_required = spec["patternRequired"]
        if not isinstance(pattern_required, list) or not pattern_required:
            return f"invalid schema for {label}: patternRequired must be a non-empty list of regex strings"
        for pattern in pattern_required:
            if not isinstance(pattern, str):
                return f"invalid schema for {label}: patternRequired values must be regex strings"
            try:
                re.compile(pattern)
            except re.error:
                return f"invalid schema for {label}: patternRequired pattern must be a valid regex"
    return None


def _validate_combinator_keyword_shapes(label: str, spec: dict[str, Any]) -> str | None:
    if "allOf" in spec:
        subschemas = spec["allOf"]
        if not isinstance(subschemas, list):
            return f"invalid schema for {label}: allOf must be a list"
        for subschema in subschemas:
            if not isinstance(subschema, dict):
                return f"invalid schema for {label}: allOf values must be schema objects"
    if "anyOf" in spec:
        subschemas = spec["anyOf"]
        if not isinstance(subschemas, list) or not subschemas:
            return f"invalid schema for {label}: anyOf must be a non-empty list"
        for subschema in subschemas:
            if not isinstance(subschema, dict):
                return f"invalid schema for {label}: anyOf values must be schema objects"
    if "oneOf" in spec:
        subschemas = spec["oneOf"]
        if not isinstance(subschemas, list) or not subschemas:
            return f"invalid schema for {label}: oneOf must be a non-empty list"
        for subschema in subschemas:
            if not isinstance(subschema, dict):
                return f"invalid schema for {label}: oneOf values must be schema objects"
    if "not" in spec and not isinstance(spec["not"], dict):
        return f"invalid schema for {label}: not must be a schema object"
    if "if" in spec and not isinstance(spec["if"], dict):
        return f"invalid schema for {label}: if must be a schema object"
    if "then" in spec and not isinstance(spec["then"], dict):
        return f"invalid schema for {label}: then must be a schema object"
    if "else" in spec and not isinstance(spec["else"], dict):
        return f"invalid schema for {label}: else must be a schema object"
    return None


def _validate_schema_keyword_shapes(label: str, spec: dict[str, Any]) -> str | None:
    if "$anchor" in spec:
        anchor = spec["$anchor"]
        if not isinstance(anchor, str) or _ANCHOR_NAME_RE.fullmatch(anchor) is None:
            return f"invalid schema for {label}: $anchor must be a valid anchor name"

    if "$id" in spec and not isinstance(spec["$id"], str):
        return f"invalid schema for {label}: $id must be a string"
    if "$schema" in spec and not isinstance(spec["$schema"], str):
        return f"invalid schema for {label}: $schema must be a string"
    if "$dynamicRef" in spec and not isinstance(spec["$dynamicRef"], str):
        return f"invalid schema for {label}: $dynamicRef must be a string"
    if "$dynamicAnchor" in spec:
        dynamic_anchor = spec["$dynamicAnchor"]
        if not isinstance(dynamic_anchor, str) or _ANCHOR_NAME_RE.fullmatch(dynamic_anchor) is None:
            return f"invalid schema for {label}: $dynamicAnchor must be a valid anchor name"
    if "$vocabulary" in spec:
        vocabulary = spec["$vocabulary"]
        if not isinstance(vocabulary, dict):
            return f"invalid schema for {label}: $vocabulary must be an object"
        if any(not isinstance(flag, bool) for flag in vocabulary.values()):
            return f"invalid schema for {label}: $vocabulary values must be booleans"

    if "$defs" in spec:
        defs = spec["$defs"]
        if not isinstance(defs, dict):
            return f"invalid schema for {label}: $defs must be an object"
        for subschema in defs.values():
            if not isinstance(subschema, dict):
                return f"invalid schema for {label}: $defs values must be schema objects"

    if "definitions" in spec:
        definitions = spec["definitions"]
        if not isinstance(definitions, dict):
            return f"invalid schema for {label}: definitions must be an object"
        for subschema in definitions.values():
            if not isinstance(subschema, dict):
                return f"invalid schema for {label}: definitions values must be schema objects"

    for keyword in ("title", "description", "$comment"):
        if keyword in spec and not isinstance(spec[keyword], str):
            return f"invalid schema for {label}: {keyword} must be a string"

    for keyword in ("deprecated", "readOnly", "writeOnly"):
        if keyword in spec and not isinstance(spec[keyword], bool):
            return f"invalid schema for {label}: {keyword} must be a boolean"

    if "examples" in spec:
        examples = spec["examples"]
        if not isinstance(examples, list):
            return f"invalid schema for {label}: examples must be a list"
        if any(not _is_json_value(item) for item in examples):
            return f"invalid schema for {label}: examples values must be JSON values"

    if "default" in spec and not _is_json_value(spec["default"]):
        return f"invalid schema for {label}: default must be a JSON value"

    if "format" in spec:
        fmt_spec = spec["format"]
        if not isinstance(fmt_spec, str):
            return f"invalid schema for {label}: format must be a string"
        if fmt_spec not in _SUPPORTED_FORMATS:
            return f"invalid schema for {label}: unknown format: {fmt_spec}"

    for keyword in ("minLength", "maxLength"):
        if keyword in spec:
            bound = spec[keyword]
            if not isinstance(bound, int) or isinstance(bound, bool) or bound < 0:
                return f"invalid schema for {label}: {keyword} must be a non-negative integer"
    if "pattern" in spec:
        pattern_spec = spec["pattern"]
        if not isinstance(pattern_spec, str):
            return f"invalid schema for {label}: pattern must be a string"
        try:
            re.compile(pattern_spec)
        except re.error:
            return f"invalid schema for {label}: pattern must be a valid regex"

    if "properties" in spec:
        properties_spec = spec["properties"]
        if not isinstance(properties_spec, dict):
            return f"invalid schema for {label}: properties must be an object"
        for subschema in properties_spec.values():
            if not isinstance(subschema, dict):
                return f"invalid schema for {label}: properties values must be schema objects"
    if "required" in spec:
        required_spec = spec["required"]
        if not isinstance(required_spec, list) or any(
            not isinstance(item, str) for item in required_spec
        ):
            return f"invalid schema for {label}: required must be a list of strings"
        if len(set(required_spec)) != len(required_spec):
            return f"invalid schema for {label}: required must not contain duplicate entries"

    if "contentEncoding" in spec and not isinstance(spec["contentEncoding"], str):
        return f"invalid schema for {label}: contentEncoding must be a string"
    if "contentMediaType" in spec and not isinstance(spec["contentMediaType"], str):
        return f"invalid schema for {label}: contentMediaType must be a string"
    if "contentSchema" in spec and not isinstance(spec["contentSchema"], dict):
        return f"invalid schema for {label}: contentSchema must be a schema object"

    if "minItems" in spec:
        bound = spec["minItems"]
        if not isinstance(bound, int) or isinstance(bound, bool) or bound < 0:
            return f"invalid schema for {label}: minItems must be a non-negative integer"
    if "maxItems" in spec:
        bound = spec["maxItems"]
        if not isinstance(bound, int) or isinstance(bound, bool) or bound < 0:
            return f"invalid schema for {label}: maxItems must be a non-negative integer"
    if "uniqueItems" in spec and not isinstance(spec["uniqueItems"], bool):
        return f"invalid schema for {label}: uniqueItems must be a boolean"

    for keyword in ("minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum"):
        if keyword in spec:
            bound = spec[keyword]
            if (
                isinstance(bound, bool)
                or not isinstance(bound, (int, float))
                or (isinstance(bound, float) and not math.isfinite(bound))
            ):
                return f"invalid schema for {label}: {keyword} must be a number"
    if "multipleOf" in spec:
        candidate = spec["multipleOf"]
        if (
            isinstance(candidate, bool)
            or not isinstance(candidate, (int, float))
            or (isinstance(candidate, float) and not math.isfinite(candidate))
            or candidate <= 0
        ):
            return f"invalid schema for {label}: multipleOf must be a positive number"

    array_structure_error = _validate_array_structure_keyword_shapes(label, spec)
    if array_structure_error is not None:
        return array_structure_error

    object_structure_error = _validate_object_structure_keyword_shapes(label, spec)
    if object_structure_error is not None:
        return object_structure_error

    combinator_error = _validate_combinator_keyword_shapes(label, spec)
    if combinator_error is not None:
        return combinator_error

    return None


def _validate_schema_type_shape(label: str, expected: Any) -> str | None:
    if isinstance(expected, str):
        if expected not in _SCHEMA_TYPES:
            return f"invalid schema for {label}: unknown type: {expected}"
    elif isinstance(expected, list):
        if not expected:
            return f"invalid schema for {label}: type must be a non-empty list of valid JSON Schema types"
        for item in expected:
            if not isinstance(item, str):
                return f"invalid schema for {label}: type list must contain strings"
            if item not in _SCHEMA_TYPES:
                return f"invalid schema for {label}: unknown type: {item}"
    else:
        return f"invalid schema for {label}: type must be a string or list of strings"
    return None


def _validate_schema_const_shape(label: str, spec: dict[str, Any]) -> str | None:
    if "const" in spec and not _is_json_value(spec["const"]):
        return f"invalid schema for {label}: const must be a JSON value"
    return None


def _validate_schema_enum_shape(label: str, spec: dict[str, Any]) -> str | None:
    if "enum" in spec:
        raw_enum = spec["enum"]
        if not isinstance(raw_enum, list) or not raw_enum:
            return f"invalid schema for {label}: enum must be a non-empty list"
        if any(not _is_json_value(choice) for choice in raw_enum):
            return f"invalid schema for {label}: enum values must be JSON values"
    return None


def _validate_schema_node_shape(label: str, spec: Any) -> str | None:
    if not isinstance(spec, dict):
        return f"invalid schema for {label}: schema must be an object"
    if "$ref" in spec and not isinstance(spec["$ref"], str):
        return f"invalid schema for {label}: $ref must be a string"
    error = _validate_schema_keyword_shapes(label, spec)
    if error is not None:
        return error
    if "type" in spec:
        error = _validate_schema_type_shape(label, spec["type"])
        if error is not None:
            return error
    error = _validate_schema_const_shape(label, spec)
    if error is not None:
        return error
    return _validate_schema_enum_shape(label, spec)


def _validate_schema_shape_tree(
    label: str,
    spec: Any,
    seen: set[int] | None = None,
) -> str | None:
    if seen is None:
        seen = set()
    if isinstance(spec, dict):
        oid = id(spec)
        if oid in seen:
            return None
        seen.add(oid)
    error = _validate_schema_node_shape(label, spec)
    if error is not None:
        return error
    if not isinstance(spec, dict):
        return None
    for keyword in ("$defs", "definitions", "properties", "patternProperties", "dependentSchemas"):
        container = spec.get(keyword)
        if isinstance(container, dict):
            for key in sorted(container):
                error = _validate_schema_shape_tree(str(key), container[key], seen)
                if error is not None:
                    return error
    for keyword in ("additionalProperties", "unevaluatedProperties", "propertyNames"):
        if isinstance(spec.get(keyword), dict):
            error = _validate_schema_shape_tree(f"{label}.{keyword}", spec[keyword], seen)
            if error is not None:
                return error
    if "items" in spec:
        if isinstance(spec["items"], dict):
            error = _validate_schema_shape_tree(f"{label}[]", spec["items"], seen)
            if error is not None:
                return error
        elif isinstance(spec["items"], list):
            for index, subschema in enumerate(spec["items"]):
                error = _validate_schema_shape_tree(f"{label}[{index}]", subschema, seen)
                if error is not None:
                    return error
    if isinstance(spec.get("prefixItems"), list):
        for index, subschema in enumerate(spec["prefixItems"]):
            error = _validate_schema_shape_tree(f"{label}[{index}]", subschema, seen)
            if error is not None:
                return error
    for keyword in ("additionalItems", "unevaluatedItems", "contains", "contentSchema"):
        if isinstance(spec.get(keyword), dict):
            error = _validate_schema_shape_tree(f"{label}.{keyword}", spec[keyword], seen)
            if error is not None:
                return error
    for keyword in ("allOf", "anyOf", "oneOf"):
        if isinstance(spec.get(keyword), list):
            for index, subschema in enumerate(spec[keyword]):
                error = _validate_schema_shape_tree(f"{label}.{keyword}[{index}]", subschema, seen)
                if error is not None:
                    return error
    for keyword in ("not", "if", "then", "else"):
        if isinstance(spec.get(keyword), dict):
            error = _validate_schema_shape_tree(f"{label}.{keyword}", spec[keyword], seen)
            if error is not None:
                return error
    return None


def _validate_value_against_schema(
    label: str,
    value: Any,
    spec: Any,
    root: dict[str, Any],
    ref_stack: tuple[str, ...],
) -> str | None:
    if not isinstance(spec, dict):
        return f"invalid schema for {label}: schema must be an object"

    if "$ref" in spec:
        ref = spec["$ref"]
        if not isinstance(ref, str):
            return f"invalid schema for {label}: $ref must be a string"
        if ref in ref_stack:
            return f"schema reference cycle: {ref}"
        try:
            target = _resolve_local_ref(ref, root)
        except _SchemaError as exc:
            return str(exc)
        error = _validate_value_against_schema(label, value, target, root, ref_stack + (ref,))
        if error is not None:
            return error

    shape_error = _validate_schema_keyword_shapes(label, spec)
    if shape_error is not None:
        return shape_error

    if "allOf" in spec:
        for subschema in spec["allOf"]:
            error = _validate_value_against_schema(label, value, subschema, root, ref_stack)
            if error is not None:
                return error

    if "anyOf" in spec:
        if not any(
            _validate_value_against_schema(label, value, subschema, root, ref_stack) is None
            for subschema in spec["anyOf"]
        ):
            return f"{label} must match at least one anyOf schema"

    if "oneOf" in spec:
        matches = sum(
            _validate_value_against_schema(label, value, subschema, root, ref_stack) is None
            for subschema in spec["oneOf"]
        )
        if matches != 1:
            return f"{label} must match exactly one oneOf schema"

    if "not" in spec:
        error = _validate_value_against_schema(label, value, spec["not"], root, ref_stack)
        if error is None:
            return f"{label} must not match the not schema"
        if _is_schema_error(error):
            return error

    if "if" in spec:
        condition_error = _validate_value_against_schema(label, value, spec["if"], root, ref_stack)
        if condition_error is not None and _is_schema_error(condition_error):
            return condition_error
        if condition_error is None:
            if "then" in spec:
                error = _validate_value_against_schema(label, value, spec["then"], root, ref_stack)
                if error is not None:
                    return error
        elif "else" in spec:
            error = _validate_value_against_schema(label, value, spec["else"], root, ref_stack)
            if error is not None:
                return error

    expected = spec.get("type")
    if "type" in spec:
        type_shape_error = _validate_schema_type_shape(label, expected)
        if type_shape_error is not None:
            return type_shape_error
    expected_types: list[str] | None = None
    if isinstance(expected, str):
        expected_types = [expected]
    elif isinstance(expected, list):
        expected_types = list(expected)
    if expected_types is not None and not any(_schema_type_ok(value, item) for item in expected_types):
        if len(expected_types) == 1:
            return f"{label} must be {expected_types[0]}"
        return f"{label} must be one of: {', '.join(expected_types)}"

    if "const" in spec and not _is_json_value(spec["const"]):
        return f"invalid schema for {label}: const must be a JSON value"
    enum_values: list[Any] | None = None
    if "enum" in spec:
        enum_shape_error = _validate_schema_enum_shape(label, spec)
        if enum_shape_error is not None:
            return enum_shape_error
        enum_values = spec["enum"]

    if (
        expected == "object"
        or "properties" in spec
        or "required" in spec
        or "patternProperties" in spec
        or "additionalProperties" in spec
        or "dependentRequired" in spec
        or "dependentSchemas" in spec
        or "propertyNames" in spec
        or "patternRequired" in spec
        or "minProperties" in spec
        or "maxProperties" in spec
        or "unevaluatedProperties" in spec
    ):
        if isinstance(value, dict):
            properties = spec.get("properties") or {}
            pattern_properties = spec.get("patternProperties")
            compiled_patterns: list[tuple[str, dict[str, Any]]] = []
            if pattern_properties is not None:
                for pattern, subschema in pattern_properties.items():
                    compiled_patterns.append((pattern, subschema))
            additional_properties = spec.get("additionalProperties", True)
            additional_schema: dict[str, Any] | None = (
                additional_properties if isinstance(additional_properties, dict) else None
            )
            additional_allowed = (
                additional_properties if isinstance(additional_properties, bool) else True
            )
            unevaluated_properties = spec.get("unevaluatedProperties")
            unevaluated_properties_schema: dict[str, Any] | None = (
                unevaluated_properties if isinstance(unevaluated_properties, dict) else None
            )
            unevaluated_properties_allowed = (
                unevaluated_properties if isinstance(unevaluated_properties, bool) else True
            )
            dependent_required = spec.get("dependentRequired")
            property_names = spec.get("propertyNames")
            dependent_schemas = spec.get("dependentSchemas")
            min_properties = spec.get("minProperties")
            max_properties = spec.get("maxProperties")
            pattern_required_raw = spec.get("patternRequired")
            pattern_required: list[str] = (
                list(pattern_required_raw) if pattern_required_raw is not None else []
            )
            for required in spec.get("required", []):
                if required not in value:
                    return f"missing required argument: {required}"
            if isinstance(dependent_required, dict):
                for trigger in sorted(dependent_required):
                    if trigger in value:
                        for dependency in dependent_required[trigger]:
                            if dependency not in value:
                                return f"missing dependent required argument: {dependency}"
            if isinstance(dependent_schemas, dict):
                for trigger in sorted(dependent_schemas):
                    if trigger in value:
                        error = _validate_value_against_schema(
                            label, value, dependent_schemas[trigger], root, ref_stack
                        )
                        if error is not None:
                            return error
            if "minProperties" in spec and len(value) < min_properties:
                return f"{label} must have at least {min_properties} properties"
            if "maxProperties" in spec and len(value) > max_properties:
                return f"{label} must have at most {max_properties} properties"
            for key in sorted(value):
                if property_names is not None:
                    error = _validate_value_against_schema(
                        f"property name {key!r}", key, property_names, root, ref_stack
                    )
                    if error is not None:
                        return error
                matched = False
                if key in properties:
                    matched = True
                    error = _validate_value_against_schema(
                        key, value[key], properties.get(key) or {}, root, ref_stack
                    )
                    if error is not None:
                        return error
                for pattern, subschema in compiled_patterns:
                    if re.search(pattern, key) is not None:
                        matched = True
                        error = _validate_value_against_schema(
                            key, value[key], subschema, root, ref_stack
                        )
                        if error is not None:
                            return error
                if not matched:
                    if additional_schema is not None:
                        error = _validate_value_against_schema(
                            key, value[key], additional_schema, root, ref_stack
                        )
                        if error is not None:
                            return error
                    elif not additional_allowed:
                        return f"unknown argument: {key}"
            for pattern in pattern_required:
                if not any(re.search(pattern, key) is not None for key in value):
                    return f"{label} must contain a property matching pattern: {pattern}"
            if "unevaluatedProperties" in spec:
                sibling_spec = {key: item for key, item in spec.items() if key != "unevaluatedProperties"}
                evaluated_keys, _ = _collect_evaluated(sibling_spec, value, root, ref_stack)
                for key in sorted(value):
                    if key in evaluated_keys:
                        continue
                    if unevaluated_properties_schema is not None:
                        error = _validate_value_against_schema(
                            key, value[key], unevaluated_properties_schema, root, ref_stack
                        )
                        if error is not None:
                            return error
                    elif not unevaluated_properties_allowed:
                        return f"unknown argument: {key}"

    if isinstance(value, list):
        items_spec = spec.get("items")
        tuple_items: list[dict[str, Any]] | None = items_spec if isinstance(items_spec, list) else None
        prefix_items: list[dict[str, Any]] | None = spec.get("prefixItems")
        additional_items_schema: dict[str, Any] | None = None
        additional_items_allowed = True
        if tuple_items is not None and "additionalItems" in spec:
            additional_items = spec["additionalItems"]
            if isinstance(additional_items, bool):
                additional_items_allowed = additional_items
            else:
                additional_items_schema = additional_items
        unevaluated_items_schema: dict[str, Any] | None = None
        unevaluated_items_allowed = True
        if "unevaluatedItems" in spec:
            unevaluated_items = spec["unevaluatedItems"]
            if isinstance(unevaluated_items, bool):
                unevaluated_items_allowed = unevaluated_items
            else:
                unevaluated_items_schema = unevaluated_items
        contains_schema: dict[str, Any] | None = spec.get("contains")
        min_contains = 1
        max_contains: int | None = None
        if contains_schema is not None:
            min_contains = spec.get("minContains", 1)
            max_contains = spec.get("maxContains")
        if "minItems" in spec and len(value) < spec["minItems"]:
            return f"{label} must have at least {spec['minItems']} items"
        if "maxItems" in spec and len(value) > spec["maxItems"]:
            return f"{label} must have at most {spec['maxItems']} items"
        if prefix_items is not None:
            for index, subschema in enumerate(prefix_items):
                if index >= len(value):
                    break
                error = _validate_value_against_schema(
                    f"{label}[{index}]", value[index], subschema, root, ref_stack
                )
                if error is not None:
                    return error
            if isinstance(items_spec, dict):
                for index in range(len(prefix_items), len(value)):
                    error = _validate_value_against_schema(
                        f"{label}[{index}]", value[index], items_spec, root, ref_stack
                    )
                    if error is not None:
                        return error
        elif isinstance(items_spec, dict):
            for index, item in enumerate(value):
                error = _validate_value_against_schema(
                    f"{label}[{index}]", item, items_spec, root, ref_stack
                )
                if error is not None:
                    return error
        elif tuple_items is not None:
            for index, subschema in enumerate(tuple_items):
                if index >= len(value):
                    break
                error = _validate_value_against_schema(
                    f"{label}[{index}]", value[index], subschema, root, ref_stack
                )
                if error is not None:
                    return error
            for index in range(len(tuple_items), len(value)):
                if additional_items_schema is not None:
                    error = _validate_value_against_schema(
                        f"{label}[{index}]", value[index], additional_items_schema, root, ref_stack
                    )
                    if error is not None:
                        return error
                elif not additional_items_allowed:
                    return f"{label} must not contain additional items"
        if contains_schema is not None:
            contains_matched = 0
            for index, item in enumerate(value):
                error = _validate_value_against_schema(
                    f"{label}[{index}]", item, contains_schema, root, ref_stack
                )
                if error is None:
                    contains_matched += 1
                elif _is_schema_error(error):
                    return error
            if contains_matched < min_contains:
                if min_contains == 1:
                    return f"{label} must contain at least one matching item"
                return f"{label} must contain at least {min_contains} matching items"
            if max_contains is not None and contains_matched > max_contains:
                return f"{label} must contain at most {max_contains} matching items"
        if spec.get("uniqueItems") is True:
            seen: set[str] = set()
            for item in value:
                token = json.dumps(item, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
                if token in seen:
                    return f"{label} must contain unique items"
                seen.add(token)
        if "unevaluatedItems" in spec:
            sibling_spec = {key: item for key, item in spec.items() if key != "unevaluatedItems"}
            _, evaluated_items = _collect_evaluated(sibling_spec, value, root, ref_stack)
            for index in range(len(value)):
                if index in evaluated_items:
                    continue
                if unevaluated_items_schema is not None:
                    error = _validate_value_against_schema(
                        f"{label}[{index}]", value[index], unevaluated_items_schema, root, ref_stack
                    )
                    if error is not None:
                        return error
                elif not unevaluated_items_allowed:
                    return f"{label} must not contain unevaluated items"

    if "const" in spec and not _json_values_equal(value, spec["const"]):
        return f"{label} must equal {spec['const']}"
    if enum_values is not None and not any(_json_values_equal(value, choice) for choice in enum_values):
        choices = ", ".join(str(choice) for choice in enum_values)
        return f"{label} must be one of: {choices}"

    if isinstance(value, (int, float)) and not isinstance(value, bool):
        numeric_bounds: dict[str, int | float] = {}
        for keyword in ("minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum"):
            if keyword in spec:
                bound = spec[keyword]
                if (
                    isinstance(bound, bool)
                    or not isinstance(bound, (int, float))
                    or (isinstance(bound, float) and not math.isfinite(bound))
                ):
                    return f"invalid schema for {label}: {keyword} must be a number"
                numeric_bounds[keyword] = bound
        multiple_of: int | float | None = None
        if "multipleOf" in spec:
            candidate = spec["multipleOf"]
            if (
                isinstance(candidate, bool)
                or not isinstance(candidate, (int, float))
                or (isinstance(candidate, float) and not math.isfinite(candidate))
                or candidate <= 0
            ):
                return f"invalid schema for {label}: multipleOf must be a positive number"
            multiple_of = candidate
            numeric_bounds["multipleOf"] = candidate
        if "minimum" in numeric_bounds and value < numeric_bounds["minimum"]:
            return f"{label} must be >= {numeric_bounds['minimum']}"
        if "maximum" in numeric_bounds and value > numeric_bounds["maximum"]:
            return f"{label} must be <= {numeric_bounds['maximum']}"
        if "exclusiveMinimum" in numeric_bounds and value <= numeric_bounds["exclusiveMinimum"]:
            return f"{label} must be > {numeric_bounds['exclusiveMinimum']}"
        if "exclusiveMaximum" in numeric_bounds and value >= numeric_bounds["exclusiveMaximum"]:
            return f"{label} must be < {numeric_bounds['exclusiveMaximum']}"
        if multiple_of is not None:
            try:
                quotient = value / multiple_of
                if math.isfinite(quotient):
                    multiple_ok = math.isclose(quotient, round(quotient), rel_tol=1e-9, abs_tol=1e-9)
                else:
                    multiple_ok = math.fmod(value, multiple_of) == 0.0
            except OverflowError:
                multiple_ok = (
                    isinstance(value, int)
                    and isinstance(multiple_of, int)
                    and value % multiple_of == 0
                )
            if not multiple_ok:
                return f"{label} must be a multiple of {multiple_of}"

    if isinstance(value, str):
        if "minLength" in spec and len(value) < spec["minLength"]:
            return f"{label} must be at least {spec['minLength']} characters"
        if "maxLength" in spec and len(value) > spec["maxLength"]:
            return f"{label} must be at most {spec['maxLength']} characters"
        pattern = spec.get("pattern")
        if isinstance(pattern, str) and re.search(pattern, value) is None:
            return f"{label} must match pattern: {pattern}"
        fmt_spec = spec.get("format")
        if isinstance(fmt_spec, str) and fmt_spec in _SUPPORTED_FORMATS:
            if not _is_valid_string_format(fmt_spec, value):
                return f"{label} must be a valid {fmt_spec}"

    return None



def _validate_tool_arguments(tool: dict[str, Any], arguments: dict[str, Any]) -> str | None:
    schema = tool.get("inputSchema") or {}
    if not isinstance(schema, dict):
        return "invalid tool schema: inputSchema must be an object"
    error = _validate_value_against_schema("arguments", arguments, schema, schema, ())
    if error is not None:
        return error
    return _validate_schema_shape_tree("arguments", schema)


def _validate_prompt_arguments(name: str, arguments: dict[str, Any]) -> str | None:
    allowed = PROMPT_ARGUMENT_TYPES.get(name)
    if allowed is None:
        return f"unknown prompt: {name}"
    for key in sorted(arguments):
        if key not in allowed:
            return f"unknown prompt argument: {key}"
    for key, expected in allowed.items():
        if key in arguments and expected == "string" and not isinstance(arguments[key], str):
            return f"prompt argument {key} must be a string"
    return None


def _strict_resource_path(parsed: Any) -> str:
    if parsed.query or parsed.fragment or parsed.params or ";" in parsed.path:
        raise ValueError("resource URI must not include query, fragment or params")
    path = parsed.path
    if "%" in path:
        raise ValueError("resource URI must not contain percent escapes")
    if (
        not path.startswith("/")
        or path.startswith("//")
        or path.endswith("/")
        or "\\" in path
        or any(ord(ch) < 32 or ord(ch) == 127 for ch in path)
    ):
        raise ValueError("invalid resource URI path")
    return path[1:]


def _resolve_allowed_path(raw_path: str) -> Path:
    if not isinstance(raw_path, str) or not raw_path.strip():
        raise ValueError("path must be a non-empty string")
    candidate = raw_path.strip().replace("\\", "/")
    if candidate.startswith("/") or re.match(r"^[A-Za-z]:", candidate):
        raise ValueError("absolute paths are not allowed")
    path = (REPO_ROOT / candidate).resolve()
    if not _is_within(path, REPO_ROOT.resolve()):
        raise ValueError("path escapes repository root")
    if path.suffix.lower() not in ALLOWED_SUFFIXES:
        raise ValueError(f"file suffix not allowed: {path.suffix or '<none>'}")
    allowed = any(_is_within(path, root.resolve()) for root in ALLOWED_READ_ROOTS)
    allowed = allowed or any(path == f.resolve() for f in ALLOWED_ROOT_FILES)
    if not allowed:
        raise ValueError("path is outside allowed knowledge/docs/skills/rules roots")
    if not path.is_file():
        raise FileNotFoundError(f"file not found: {raw_path}")
    return path


def _read_text_limited(path: Path, max_chars: int) -> str:
    text = path.read_text(encoding="utf-8", errors="replace")
    if max_chars <= 0:
        max_chars = 8000
    max_chars = min(max_chars, MAX_READ_CHARS)
    if len(text) > max_chars:
        return text[:max_chars] + f"\n\n…[truncated at {max_chars} chars]"
    return text


def _run_git(args: list[str], timeout: int = 10) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=str(REPO_ROOT),
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        timeout=timeout,
    )


def _parse_frontmatter(text: str) -> dict[str, str]:
    meta: dict[str, str] = {}
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return meta
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if ":" in line:
            key, value = line.split(":", 1)
            meta[key.strip()] = value.strip().strip("\"'")
    return meta


def _list_skills() -> list[dict[str, Any]]:
    skills: list[dict[str, Any]] = []
    skills_dir = AGENT_ROOT / "skills"
    if not skills_dir.exists():
        return skills
    for skill_md in sorted(skills_dir.glob("*/SKILL.md")):
        text = skill_md.read_text(encoding="utf-8", errors="replace")
        meta = _parse_frontmatter(text)
        skills.append(
            {
                "name": meta.get("name", skill_md.parent.name),
                "description": meta.get("description", ""),
                "path": skill_md.relative_to(REPO_ROOT).as_posix(),
            }
        )
    return skills


def _knowledge_resources() -> list[dict[str, Any]]:
    resources: list[dict[str, Any]] = []
    manifest_path = AGENT_ROOT / "knowledge" / "manifest.json"
    entries: list[dict[str, Any]] = []
    if manifest_path.exists():
        try:
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
            entries = data.get("documents", [])
        except json.JSONDecodeError:
            entries = []
    if entries:
        for entry in entries:
            file_name = entry.get("file", "")
            resources.append(
                {
                    "uri": f"spatialai://knowledge/{file_name}",
                    "name": entry.get("title", file_name),
                    "description": entry.get("description", ""),
                    "mimeType": "text/markdown",
                }
            )
    else:
        for path in sorted((AGENT_ROOT / "knowledge").glob("*.md")):
            resources.append(
                {
                    "uri": f"spatialai://knowledge/{path.name}",
                    "name": path.stem,
                    "description": "SpatialAI knowledge base document",
                    "mimeType": "text/markdown",
                }
            )
    for skill in _list_skills():
        resources.append(
            {
                "uri": f"spatialai://skill/{skill['name']}",
                "name": f"Skill: {skill['name']}",
                "description": skill["description"],
                "mimeType": "text/markdown",
            }
        )
    resources.append(
        {
            "uri": "spatialai://knowledge/manifest.json",
            "name": "Knowledge base manifest",
            "description": "Structured manifest of agent/knowledge documents",
            "mimeType": "application/json",
        }
    )
    resources.append(
        {
            "uri": "spatialai://rules/README.md",
            "name": "Rules catalog",
            "description": "Complete agent rules catalog R1-R12",
            "mimeType": "text/markdown",
        }
    )
    resources.append(
        {
            "uri": "spatialai://rules/rules.json",
            "name": "Machine-readable rules",
            "description": "Machine-readable R1-R12 rule list",
            "mimeType": "application/json",
        }
    )
    resources.append(
        {
            "uri": "spatialai://ledger/value-ledger.json",
            "name": "Value ledger",
            "description": "Seam capability levels, criteria, measured evidence and gaps",
            "mimeType": "application/json",
        }
    )
    resources.append(
        {
            "uri": "spatialai://agent/manifest.json",
            "name": "Agent delivery manifest",
            "description": "Structured manifest for MCP tools, skills, RAG, rules and knowledge",
            "mimeType": "application/json",
        }
    )
    resources.append(
        {
            "uri": "spatialai://agent/README.md",
            "name": "Agent delivery README",
            "description": "Agent delivery package usage and component guide",
            "mimeType": "text/markdown",
        }
    )
    resources.append(
        {
            "uri": "spatialai://rag/config.json",
            "name": "RAG configuration",
            "description": "Offline BM25 RAG corpus sources, weights and chunking parameters",
            "mimeType": "application/json",
        }
    )
    resources.append(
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
    return resources


def _resource_mime(name: str) -> str:
    return "application/json" if name.lower().endswith(".json") else "text/markdown"


def _resource_read(uri: str) -> dict[str, Any]:
    if not isinstance(uri, str) or not uri.strip():
        raise ValueError("resource uri must be a non-empty string")
    parsed = urlparse(uri)
    if parsed.scheme != "spatialai":
        raise ValueError(f"unsupported resource URI: {uri}")
    name = _strict_resource_path(parsed)
    if parsed.netloc == "knowledge":
        if "/" in name or "\\" in name or name in {"", ".", ".."}:
            raise ValueError("invalid knowledge resource name")
        path = AGENT_ROOT / "knowledge" / name
    elif parsed.netloc == "skill":
        if not re.match(r"^[a-z0-9][a-z0-9-]*$", name):
            raise ValueError("invalid skill name")
        path = AGENT_ROOT / "skills" / name / "SKILL.md"
    elif parsed.netloc == "rules":
        if name not in {"README.md", "rules.json"}:
            raise ValueError("invalid rules resource name")
        path = AGENT_ROOT / "rules" / name
    elif parsed.netloc == "ledger":
        if name != "value-ledger.json":
            raise ValueError("invalid ledger resource name")
        path = REPO_ROOT / "docs" / name
    elif parsed.netloc == "agent":
        if name not in {"manifest.json", "README.md"}:
            raise ValueError("invalid agent resource name")
        path = AGENT_ROOT / name
    elif parsed.netloc == "rag":
        if name not in {"config.json", "eval-summary.json"}:
            raise ValueError("invalid rag resource name")
        path = AGENT_ROOT / "rag" / name
    elif parsed.netloc == "benchmarks":
        if name != "summary.json":
            raise ValueError("invalid benchmarks resource name")
        path = AGENT_ROOT / "benchmark-summary.json"
    else:
        raise ValueError(f"unsupported resource namespace: {parsed.netloc}")
    if not path.is_file():
        raise FileNotFoundError(f"resource not found: {uri}")
    return {
        "contents": [
            {
                "uri": uri,
                "mimeType": _resource_mime(path.name),
                "text": path.read_text(encoding="utf-8", errors="replace"),
            }
        ]
    }


def call_tool(name: str, arguments: dict[str, Any] | None) -> dict[str, Any]:
    if arguments is None:
        args: dict[str, Any] = {}
    elif isinstance(arguments, dict):
        args = arguments
    else:
        return _tool_result("arguments must be an object", is_error=True)
    tool = next((item for item in TOOLS if item["name"] == name), None)
    if tool is None:
        raise KeyError(name)
    argument_error = _validate_tool_arguments(tool, args)
    if argument_error is not None:
        return _tool_result(f"invalid arguments for {name}: {argument_error}", is_error=True)
    if name == "search_knowledge":
        query = args.get("query", "")
        top_k = args.get("top_k", 5)
        try:
            top_k = max(1, min(int(top_k), 20))
        except (TypeError, ValueError):
            return _tool_result("top_k must be an integer", is_error=True)
        hits = [h.to_dict() for h in get_index().search(query, top_k)]
        return _tool_result({"query": query, "count": len(hits), "results": hits})

    if name == "get_document":
        raw_path = args.get("path", "")
        try:
            max_chars = int(args.get("max_chars", 8000))
            path = _resolve_allowed_path(raw_path)
            content = _read_text_limited(path, max_chars)
        except (ValueError, FileNotFoundError, OSError) as exc:
            return _tool_result(str(exc), is_error=True)
        return _tool_result(
            {
                "path": path.relative_to(REPO_ROOT).as_posix(),
                "chars": len(content),
                "content": content,
            }
        )

    if name == "list_modules":
        modules: list[dict[str, Any]] = []
        modules_dir = REPO_ROOT / "modules"
        if modules_dir.exists():
            for module_dir in sorted(p for p in modules_dir.iterdir() if p.is_dir()):
                name_key = module_dir.name
                include_dir = module_dir / "include"
                headers = []
                if include_dir.exists():
                    headers = [
                        p.relative_to(REPO_ROOT).as_posix()
                        for p in sorted(include_dir.rglob("*.hpp"))
                    ]
                modules.append(
                    {
                        "name": name_key,
                        "target": f"SpatialAI::{name_key}",
                        "description": MODULE_DESCRIPTIONS.get(name_key, ""),
                        "headers": headers,
                        "header_count": len(headers),
                    }
                )
        return _tool_result({"root": str(REPO_ROOT), "count": len(modules), "modules": modules})

    if name == "get_project_status":
        state_path = REPO_ROOT / ".csiv" / "state.json"
        state_summary: dict[str, Any] = {}
        if state_path.exists():
            try:
                state = json.loads(state_path.read_text(encoding="utf-8"))
                remote_ci = state.get("remote_ci", {})
                retro = state.get("retro", {})
                state_summary = {
                    "task_id": state.get("task_id"),
                    "tier": state.get("tier"),
                    "stage": state.get("stage"),
                    "status": state.get("status"),
                    "base_commit": state.get("base_commit"),
                    "head": state.get("head"),
                    "started_at": state.get("started_at"),
                    "finished_at": state.get("finished_at"),
                    "remote_ci_status": remote_ci.get("status"),
                    "remote_ci_two_green": remote_ci.get("two_green"),
                    "issues_closed": retro.get("issues_closed"),
                    "issues_total": retro.get("issues_total"),
                }
            except (json.JSONDecodeError, OSError):
                state_summary = {"error": "failed to parse .csiv/state.json"}
        branch = head = ""
        try:
            branch = _run_git(["rev-parse", "--abbrev-ref", "HEAD"]).stdout.strip()
            head = _run_git(["rev-parse", "HEAD"]).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            pass
        return _tool_result(
            {
                "repo_root": str(REPO_ROOT),
                "branch": branch,
                "git_head": head,
                "module_count": len([p for p in (REPO_ROOT / "modules").glob("*") if p.is_dir()]),
                "doc_count": len(list((REPO_ROOT / "docs").glob("*.md"))),
                "skill_count": len(_list_skills()),
                "csiv_state": state_summary,
            }
        )

    if name == "list_skills":
        skills = _list_skills()
        return _tool_result({"count": len(skills), "skills": skills})

    if name == "get_skill":
        skill_name = args.get("name", "")
        skill_md = AGENT_ROOT / "skills" / skill_name / "SKILL.md"
        if not skill_md.is_file():
            return _tool_result(f"skill not found: {skill_name}", is_error=True)
        text = skill_md.read_text(encoding="utf-8", errors="replace")
        return _tool_result(
            {
                "name": skill_name,
                "path": skill_md.relative_to(REPO_ROOT).as_posix(),
                "content": text,
            }
        )

    if name == "git_status":
        try:
            branch = _run_git(["rev-parse", "--abbrev-ref", "HEAD"]).stdout.strip()
            head = _run_git(["rev-parse", "HEAD"]).stdout.strip()
            status = _run_git(["status", "--porcelain"]).stdout.splitlines()
        except (OSError, subprocess.SubprocessError) as exc:
            return _tool_result(f"git status failed: {exc}", is_error=True)
        return _tool_result(
            {
                "branch": branch,
                "head": head,
                "changed_count": len(status),
                "changed_files": status[:200],
            }
        )

    if name == "get_value_ledger":
        seam_filter = args.get("seam")
        ledger_path = REPO_ROOT / "docs" / "value-ledger.json"
        if not ledger_path.is_file():
            return _tool_result(f"value ledger not found: {ledger_path}", is_error=True)
        try:
            data = json.loads(ledger_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as exc:
            return _tool_result(f"failed to parse value ledger: {exc}", is_error=True)
        seams = data.get("seams", [])
        if seam_filter is not None:
            selected = [s for s in seams if s.get("seam") == seam_filter]
            if not selected:
                return _tool_result(f"seam not found: {seam_filter}", is_error=True)
        else:
            selected = seams
        summary = []
        for seam in selected:
            summary.append(
                {
                    "seam": seam.get("seam"),
                    "module": seam.get("module"),
                    "level": seam.get("level"),
                    "criterion_id": seam.get("criterion_id"),
                    "criterion_met": seam.get("criterion_met"),
                    "measured": seam.get("measured"),
                    "gap": seam.get("gap"),
                    "next_action": seam.get("next_action"),
                    "evidence_count": len(seam.get("evidence", [])),
                }
            )
        return _tool_result(
            {
                "updated": data.get("updated"),
                "sprint": data.get("sprint"),
                "count": len(summary),
                "seams": summary,
            }
        )

    if name == "run_doc_audit":
        script = REPO_ROOT / ".csiv" / "s59" / "doc_audit.py"
        if not script.is_file():
            return _tool_result(f"doc audit script not found: {script}", is_error=True)
        cmd = [sys.executable, str(script)]
        try:
            proc = subprocess.run(
                cmd,
                cwd=str(REPO_ROOT),
                text=True,
                encoding="utf-8",
                errors="replace",
                capture_output=True,
                timeout=120,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            return _tool_result(f"doc audit failed to start: {exc}", is_error=True)
        output = (proc.stdout or "") + (proc.stderr or "")
        return _tool_result(
            {
                "check": "doc-audit",
                "returncode": proc.returncode,
                "passed": proc.returncode == 0,
                "output_tail": output[-12000:],
            },
            is_error=proc.returncode != 0,
        )

    if name == "check_rag_index":
        result = check_saved_index(AGENT_ROOT / "rag" / "index.json", repo_root=REPO_ROOT)
        return _tool_result(result, is_error=not result["passed"])

    if name == "get_benchmark_summary":
        suite_filter = args.get("suite")
        summary_path = AGENT_ROOT / "benchmark-summary.json"
        if not summary_path.is_file():
            return _tool_result("benchmark summary not found: agent/benchmark-summary.json", is_error=True)
        try:
            data = json.loads(summary_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as exc:
            return _tool_result(f"failed to parse benchmark summary: {exc}", is_error=True)
        suites = data.get("suites", [])
        if suite_filter is not None:
            suites = [suite for suite in suites if suite.get("suite") == suite_filter]
            if not suites:
                return _tool_result(f"suite not found: {suite_filter}", is_error=True)
        return _tool_result(
            {
                "summary_path": summary_path.relative_to(REPO_ROOT).as_posix(),
                "schema_version": data.get("schema_version"),
                "sprint": data.get("sprint"),
                "generated_by": data.get("generated_by"),
                "sources": data.get("sources", []),
                "count": len(suites),
                "suites": suites,
            }
        )

    if name == "get_rag_eval_summary":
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

    if name == "run_project_check":
        check = args.get("check", "")
        if check == "agent-tests":
            cmd = [sys.executable, str(AGENT_ROOT / "tests" / "test_agent_delivery.py")]
        elif check == "ctest":
            build_dir_raw = str(args.get("build_dir", "build"))
            if ".." in Path(build_dir_raw).parts:
                return _tool_result("invalid build_dir", is_error=True)
            build_dir = (REPO_ROOT / build_dir_raw).resolve()
            if not _is_within(build_dir, REPO_ROOT.resolve()) or not build_dir.name.startswith("build"):
                return _tool_result("build_dir must be a repo-relative build* directory", is_error=True)
            if not build_dir.is_dir():
                return _tool_result(f"build directory not found: {build_dir_raw}", is_error=True)
            cmd = ["ctest", "--test-dir", str(build_dir), "--output-on-failure"]
        else:
            return _tool_result("unsupported check; use 'agent-tests' or 'ctest'", is_error=True)
        try:
            proc = subprocess.run(
                cmd,
                cwd=str(REPO_ROOT),
                text=True,
                encoding="utf-8",
                errors="replace",
                capture_output=True,
                timeout=180,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            return _tool_result(f"check failed to start: {exc}", is_error=True)
        output = (proc.stdout or "") + (proc.stderr or "")
        tail = output[-12000:]
        return _tool_result(
            {
                "check": check,
                "command": cmd,
                "returncode": proc.returncode,
                "passed": proc.returncode == 0,
                "output_tail": tail,
            },
            is_error=proc.returncode != 0,
        )

    raise KeyError(name)


def handle_request(message: dict[str, Any]) -> dict[str, Any] | None:
    msg_id = message.get("id")
    method = message.get("method")
    params = message.get("params")
    if params is None:
        params = {}

    # notifications (no id) get no response
    if msg_id is None:
        return None

    def ok(result: Any) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": msg_id, "result": result}

    def err(code: int, text: str) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": code, "message": text}}

    if not isinstance(params, dict):
        return err(-32602, "params must be an object")

    if method == "initialize":
        protocol = params.get("protocolVersion") or DEFAULT_PROTOCOL_VERSION
        return ok(
            {
                "protocolVersion": protocol,
                "capabilities": {
                    "tools": {"listChanged": False},
                    "resources": {"subscribe": False, "listChanged": False},
                    "prompts": {"listChanged": False},
                },
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
                "instructions": (
                    "SpatialAI project agent server. Use search_knowledge for docs/RAG, "
                    "list_modules/get_project_status/get_value_ledger for repository facts, "
                    "run_doc_audit for documentation gates, and read skills/rules before making changes."
                ),
            }
        )
    if method == "ping":
        return ok({})
    if method == "tools/list":
        return ok({"tools": TOOLS})
    if method == "tools/call":
        name = params.get("name", "")
        if not isinstance(name, str) or not name.strip():
            return err(-32602, "tool name must be a non-empty string")
        arguments = params.get("arguments")
        if arguments is None:
            arguments = {}
        if not isinstance(arguments, dict):
            return err(-32602, "arguments must be an object")
        if name not in {tool["name"] for tool in TOOLS}:
            return err(-32602, f"unknown tool: {name}")
        try:
            result = call_tool(name, arguments)
        except Exception as exc:  # defensive boundary for tool execution
            return err(-32603, f"tool execution failed: {exc}")
        return ok(result)
    if method == "resources/list":
        return ok({"resources": _knowledge_resources()})
    if method == "resources/templates/list":
        return ok({"resourceTemplates": []})
    if method == "resources/read":
        uri = params.get("uri")
        if not isinstance(uri, str) or not uri.strip():
            return err(-32602, "uri must be a non-empty string")
        try:
            return ok(_resource_read(uri))
        except (ValueError, FileNotFoundError, OSError) as exc:
            return err(-32602, str(exc))
    if method == "prompts/list":
        return ok({"prompts": PROMPTS})
    if method == "prompts/get":
        name = params.get("name", "")
        if not isinstance(name, str) or not name.strip():
            return err(-32602, "prompt name must be a non-empty string")
        prompt_args = params.get("arguments")
        if prompt_args is None:
            prompt_args = {}
        if not isinstance(prompt_args, dict):
            return err(-32602, "prompt arguments must be an object")
        if name not in PROMPT_ARGUMENT_TYPES:
            return err(-32602, f"unknown prompt: {name}")
        argument_error = _validate_prompt_arguments(name, prompt_args)
        if argument_error is not None:
            return err(-32602, argument_error)
        if name == "project-onboarding":
            text = (
                "You are working in the SpatialAI C++17 repository. First call "
                "get_project_status, list_modules and search_knowledge for the task. "
                "Read agent/skills/spatial-ai/SKILL.md and AGENTS.md, keep the zero-dependency "
                "build green, add tests for public API changes, and verify with the commands in "
                "the skill before claiming completion."
            )
            return ok(
                {
                    "description": "SpatialAI project onboarding prompt",
                    "messages": [{"role": "user", "content": {"type": "text", "text": text}}],
                }
            )
        if name == "gis-change-checklist":
            goal = str(prompt_args.get("goal", "")).strip()
            text = (
                "Use agent/skills/spatial-ai-gis/SKILL.md. "
                + (f"Goal: {goal}. " if goal else "")
                + "Inspect the explicit backend/API, check zero-dependency behavior, run the "
                "relevant C++ tests and public benchmark, verify parity/reopen/availability "
                "tokens, and record evidence without adding unstable speed thresholds."
            )
            return ok(
                {
                    "description": "GIS/PostGIS change checklist prompt",
                    "messages": [{"role": "user", "content": {"type": "text", "text": text}}],
                }
            )
        return err(-32602, f"unknown prompt: {name}")
    return err(-32601, f"method not found: {method}")


def serve() -> int:
    stdin = sys.stdin.buffer
    stdout = sys.stdout.buffer
    while True:
        line = stdin.readline()
        if not line:
            break
        line = line.strip()
        if not line:
            continue
        try:
            message = json.loads(line.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            response = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": f"parse error: {exc}"},
            }
            stdout.write((json.dumps(response, ensure_ascii=False) + "\n").encode("utf-8"))
            stdout.flush()
            continue
        if not isinstance(message, dict):
            response = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32600, "message": "invalid request"},
            }
            stdout.write((json.dumps(response, ensure_ascii=False) + "\n").encode("utf-8"))
            stdout.flush()
            continue
        response = handle_request(message)
        if response is not None:
            stdout.write((json.dumps(response, ensure_ascii=False) + "\n").encode("utf-8"))
            stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(serve())