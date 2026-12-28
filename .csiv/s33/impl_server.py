from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
path = ROOT / "agent/mcp/server.py"
text = path.read_text(encoding="utf-8")

text = text.replace('SERVER_VERSION = "1.6.0"', 'SERVER_VERSION = "1.7.0"', 1)
text = text.replace(
    '"description": "Run the fixed S31 documentation/manifest audit script (.csiv/s31/doc_audit.py) and return its exit code and output tail. Read-only for repository sources.",',
    '"description": "Run the fixed S33 documentation/manifest audit script (.csiv/s33/doc_audit.py) and return its exit code and output tail. Read-only for repository sources.",',
    1,
)
text = text.replace('script = REPO_ROOT / ".csiv" / "s32" / "doc_audit.py"', 'script = REPO_ROOT / ".csiv" / "s33" / "doc_audit.py"', 1)

start = text.index("def _schema_type_ok")
end = text.index("def _validate_prompt_arguments")
new_block = '''class _SchemaError(ValueError):
    pass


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
    return True


def _resolve_local_ref(ref: str, root: dict[str, Any]) -> Any:
    if ref == "#":
        return root
    if not ref.startswith("#/"):
        raise _SchemaError(f"unsupported schema reference: {ref}")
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

    if "allOf" in spec:
        subschemas = spec["allOf"]
        if not isinstance(subschemas, list):
            return f"invalid schema for {label}: allOf must be a list"
        for subschema in subschemas:
            error = _validate_value_against_schema(label, value, subschema, root, ref_stack)
            if error is not None:
                return error

    if "anyOf" in spec:
        subschemas = spec["anyOf"]
        if not isinstance(subschemas, list) or not subschemas:
            return f"invalid schema for {label}: anyOf must be a non-empty list"
        if not any(
            _validate_value_against_schema(label, value, subschema, root, ref_stack) is None
            for subschema in subschemas
        ):
            return f"{label} must match at least one anyOf schema"

    expected = spec.get("type")
    if isinstance(expected, str) and not _schema_type_ok(value, expected):
        return f"{label} must be {expected}"

    if expected == "object" or "properties" in spec or "required" in spec:
        if isinstance(value, dict):
            properties = spec.get("properties") or {}
            if not isinstance(properties, dict):
                return f"invalid schema for {label}: properties must be an object"
            for required in spec.get("required", []):
                if required not in value:
                    return f"missing required argument: {required}"
            for key in sorted(value):
                if key not in properties:
                    if spec.get("additionalProperties") is False:
                        return f"unknown argument: {key}"
                    continue
                error = _validate_value_against_schema(
                    key, value[key], properties.get(key) or {}, root, ref_stack
                )
                if error is not None:
                    return error

    if "enum" in spec and value not in spec["enum"]:
        choices = ", ".join(str(choice) for choice in spec["enum"])
        return f"{label} must be one of: {choices}"

    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in spec and value < spec["minimum"]:
            return f"{label} must be >= {spec['minimum']}"
        if "maximum" in spec and value > spec["maximum"]:
            return f"{label} must be <= {spec['maximum']}"

    if isinstance(value, str):
        if "minLength" in spec and len(value) < spec["minLength"]:
            return f"{label} must be at least {spec['minLength']} characters"
        if "maxLength" in spec and len(value) > spec["maxLength"]:
            return f"{label} must be at most {spec['maxLength']} characters"
        pattern = spec.get("pattern")
        if isinstance(pattern, str) and re.search(pattern, value) is None:
            return f"{label} must match pattern: {pattern}"

    return None


def _validate_tool_arguments(tool: dict[str, Any], arguments: dict[str, Any]) -> str | None:
    schema = tool.get("inputSchema") or {}
    if not isinstance(schema, dict):
        return "invalid tool schema: inputSchema must be an object"
    return _validate_value_against_schema("arguments", arguments, schema, schema, ())


'''
text = text[:start] + new_block + text[end:]
path.write_text(text, encoding="utf-8")
print("updated server.py")
for token in ['SERVER_VERSION = "1.7.0"', "def _resolve_local_ref", "allOf must be a list", "anyOf must be a non-empty list", '.csiv" / "s33" / "doc_audit.py"']:
    if token not in text:
        raise SystemExit(f"missing token after update: {token}")