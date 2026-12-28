from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
path = ROOT / "agent/tests/test_agent_delivery.py"
text = path.read_text(encoding="utf-8")
marker = "    def _tools(self):\n"
if "def test_mcp_schema_combinator_validation" in text:
    raise SystemExit("test already exists")
new_test = '''    def test_mcp_schema_combinator_validation(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location("spatialai_mcp_server_s33", AGENT_DIR / "mcp" / "server.py")
        server_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(server_mod)
        validate = server_mod._validate_tool_arguments

        def check(schema, arguments):
            return validate({"name": "fixture", "inputSchema": schema}, arguments)

        ref_schema = {
            "type": "object",
            "$defs": {
                "base": {"type": "string", "minLength": 1, "pattern": "^[a-z]+$"},
                "alias": {"$ref": "#/$defs/base"},
                "a/b": {"type": "string", "pattern": "^x$"},
            },
            "properties": {
                "name": {"$ref": "#/$defs/alias", "maxLength": 3},
                "slash": {"$ref": "#/$defs/a~1b"},
            },
            "required": ["name"],
            "additionalProperties": False,
        }
        self.assertIsNone(check(ref_schema, {"name": "abc"}))
        self.assertIsNone(check(ref_schema, {"name": "abc", "slash": "x"}))
        self.assertIn("name must be at most 3 characters", check(ref_schema, {"name": "abcd"}) or "")
        self.assertIn("name must match pattern", check(ref_schema, {"name": "A"}) or "")
        self.assertIn("name must be at least 1 characters", check(ref_schema, {"name": ""}) or "")
        self.assertIn("slash must match pattern", check(ref_schema, {"name": "abc", "slash": "y"}) or "")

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
            "required": ["value"],
            "additionalProperties": False,
        }
        self.assertIsNone(check(allof_schema, {"value": "abc"}))
        self.assertIn("value must be at least 2 characters", check(allof_schema, {"value": "a"}) or "")
        self.assertIn("value must be at most 4 characters", check(allof_schema, {"value": "abcde"}) or "")
        self.assertIn("value must match pattern", check(allof_schema, {"value": "AB"}) or "")
        self.assertIn("invalid schema for value: allOf must be a list", check({"type": "object", "properties": {"value": {"allOf": "string"}}}, {"value": "abc"}) or "")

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
            "required": ["value"],
            "additionalProperties": False,
        }
        self.assertIsNone(check(anyof_schema, {"value": "abc"}))
        self.assertIsNone(check(anyof_schema, {"value": 3}))
        for bad in ("xyz", 0, True):
            self.assertIn("value must match at least one anyOf schema", check(anyof_schema, {"value": bad}) or "")
        self.assertIn("invalid schema for value: anyOf must be a non-empty list", check({"type": "object", "properties": {"value": {"anyOf": []}}}, {"value": "a"}) or "")
        self.assertIn("invalid schema for value: anyOf must be a non-empty list", check({"type": "object", "properties": {"value": {"anyOf": "string"}}}, {"value": "a"}) or "")

        root_ref = {
            "$ref": "#/$defs/Args",
            "$defs": {
                "Args": {
                    "type": "object",
                    "properties": {"count": {"type": "integer", "minimum": 1}},
                    "required": ["count"],
                    "additionalProperties": False,
                }
            },
        }
        self.assertIsNone(check(root_ref, {"count": 2}))
        self.assertIn("missing required argument: count", check(root_ref, {}) or "")
        self.assertIn("unknown argument: extra", check(root_ref, {"count": 2, "extra": 1}) or "")
        self.assertIn("count must be >= 1", check(root_ref, {"count": 0}) or "")

        self.assertIn(
            "unsupported schema reference: https://example.com/schema.json",
            check({"type": "object", "properties": {"value": {"$ref": "https://example.com/schema.json"}}}, {"value": "x"}) or "",
        )
        self.assertIn(
            "unresolved schema reference: #/$defs/missing",
            check({"type": "object", "properties": {"value": {"$ref": "#/$defs/missing"}}}, {"value": "x"}) or "",
        )
        cycle_schema = {
            "type": "object",
            "$defs": {
                "a": {"$ref": "#/$defs/b"},
                "b": {"$ref": "#/$defs/a"},
            },
            "properties": {"value": {"$ref": "#/$defs/a"}},
        }
        self.assertIn("schema reference cycle", check(cycle_schema, {"value": "x"}) or "")

        tools = {tool["name"]: tool for tool in server_mod.TOOLS}
        description = tools["run_doc_audit"]["description"]
        self.assertIn(".csiv/s33/doc_audit.py", description)
        self.assertNotIn("s31", description.lower())

'''
if marker not in text:
    raise SystemExit("marker not found")
text = text.replace(marker, new_test + marker, 1)
path.write_text(text, encoding="utf-8")
print("inserted test_mcp_schema_combinator_validation")