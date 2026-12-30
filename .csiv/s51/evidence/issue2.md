负向证明 96 首次运行失败：mcp_schema_string_keyword_values_guard 的合法样例 "a@example.com" 与 maxLength=3 冲突，返回 "arguments must be at most 3 characters"。
修正：改为 minLength=2、maxLength=20、pattern="^a+@"，使合法样例同时满足长度、正则与 email 格式。
