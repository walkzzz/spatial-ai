from pathlib import Path

path = Path('agent/tests/test_agent_delivery.py')
text = path.read_text(encoding='utf-8')
repls = [
    ('"S37-MCP-SCHEMA-CONDITIONAL-NEGATION-VALIDATION"', '"S38-MCP-SCHEMA-TUPLE-ITEMS-PATTERN-PROPERTIES-VALIDATION"'),
    ('"1.11.0"', '"1.12.0"'),
    ('"1.10.0"', '"1.11.0"'),
    ('".csiv/s37/doc_audit.py"', '".csiv/s38/doc_audit.py"'),
]
for old, new in repls:
    text = text.replace(old, new)

method = '''    def test_mcp_schema_tuple_items_and_pattern_properties(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location("spatialai_mcp_server_s38", AGENT_DIR / "mcp" / "server.py")
        server_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(server_mod)
        validate = server_mod._validate_tool_arguments

        def check(schema, arguments):
            return validate({"name": "fixture", "inputSchema": schema}, arguments)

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
        self.assertIsNone(check(tuple_schema, {"pair": ["id", 2]}))
        self.assertIsNone(check(tuple_schema, {"pair": ["id", 2, "extra"]}))
        self.assertIn("pair[0] must be at least 2 characters", check(tuple_schema, {"pair": ["x", 2]}) or "")
        self.assertIn("pair[1] must be >= 1", check(tuple_schema, {"pair": ["id", 0]}) or "")
        self.assertIn("pair[0] must be string", check(tuple_schema, {"pair": [1, 2]}) or "")
        self.assertIn(
            "invalid schema for pair: items tuple must be a non-empty list of schema objects",
            check({"type": "object", "properties": {"pair": {"type": "array", "items": []}}}, {"pair": []}) or "",
        )
        self.assertIn(
            "invalid schema for pair: items tuple must contain schema objects",
            check({"type": "object", "properties": {"pair": {"type": "array", "items": [{"type": "string"}, "bad"]}}}, {"pair": ["ok"]}) or "",
        )
        self.assertIn(
            "unsupported schema reference: https://example.com/schema.json",
            check(
                {
                    "type": "object",
                    "properties": {
                        "pair": {"type": "array", "items": [{"$ref": "https://example.com/schema.json"}]}
                    },
                },
                {"pair": ["a"]},
            ) or "",
        )
        self.assertIn(
            "invalid schema for pair: items must be a schema object",
            check({"type": "object", "properties": {"pair": {"type": "array", "items": "string"}}}, {"pair": ["a"]}) or "",
        )

        pattern_schema = {
            "type": "object",
            "properties": {"name": {"type": "string"}},
            "patternProperties": {
                "^x_": {"type": "string", "minLength": 2},
                "^n_": {"type": "integer", "minimum": 1},
            },
            "additionalProperties": False,
        }
        self.assertIsNone(check(pattern_schema, {"name": "ok", "x_a": "ab", "n_b": 2}))
        self.assertIn("x_a must be at least 2 characters", check(pattern_schema, {"x_a": "a"}) or "")
        self.assertIn("n_b must be >= 1", check(pattern_schema, {"n_b": 0}) or "")
        self.assertIn("n_b must be integer", check(pattern_schema, {"n_b": "2"}) or "")
        self.assertIn("unknown argument: other", check(pattern_schema, {"other": 1}) or "")

        overlap_schema = {
            "type": "object",
            "properties": {"x_a": {"type": "string"}},
            "patternProperties": {"^x_": {"minLength": 2}, "a$": {"minLength": 3}},
            "additionalProperties": False,
        }
        self.assertIsNone(check(overlap_schema, {"x_a": "abc"}))
        self.assertIn("x_a must be at least 3 characters", check(overlap_schema, {"x_a": "ab"}) or "")
        self.assertIn("x_a must be string", check(overlap_schema, {"x_a": 1}) or "")
        self.assertIn(
            "invalid schema for obj: patternProperties must be an object",
            check({"type": "object", "properties": {"obj": {"patternProperties": []}}}, {"obj": {}}) or "",
        )
        self.assertIn(
            "invalid schema for obj: patternProperties pattern must be a valid regex",
            check({"type": "object", "properties": {"obj": {"patternProperties": {"[": {"type": "string"}}}}}, {"obj": {"x": "a"}}) or "",
        )
        self.assertIn(
            "invalid schema for obj: patternProperties values must be schema objects",
            check({"type": "object", "properties": {"obj": {"patternProperties": {"^x": "string"}}}}, {"obj": {"x": "a"}}) or "",
        )
        self.assertIn(
            "unsupported schema reference: https://example.com/schema.json",
            check(
                {
                    "type": "object",
                    "properties": {
                        "obj": {
                            "patternProperties": {
                                "^x": {"$ref": "https://example.com/schema.json"}
                            }
                        }
                    },
                },
                {"obj": {"x": "a"}},
            ) or "",
        )

        tools = {tool["name"]: tool for tool in server_mod.TOOLS}
        description = tools["run_doc_audit"]["description"]
        self.assertIn(".csiv/s38/doc_audit.py", description)
        self.assertNotIn("s37", description.lower())
        self.assertEqual(server_mod.SERVER_VERSION, "1.11.0")

'''
anchor = '    def _tools(self):'
assert anchor in text
assert 'test_mcp_schema_tuple_items_and_pattern_properties' not in text
text = text.replace(anchor, method + anchor, 1)
path.write_text(text, encoding='utf-8')
print('updated', path, 'tests=', text.count('    def test_'))