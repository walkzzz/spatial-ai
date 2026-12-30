首次 GREEN 目标失败：AssertionError: 'arguments must match pattern: a{' != 'invalid schema for arguments: pattern must be a valid regex' : a{
原因：Python re 把 "a{" 当作合法字面量模式，不是无效正则反例。
修正：从无效正则列表移除 "a{"，保留 "[", "(", "\\", "(?P<"。
