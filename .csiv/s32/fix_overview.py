from pathlib import Path

p = Path(r'D:\forWorkbuddy\spatial-ai\docs\design-development-process-overview.md')
s = p.read_text(encoding='utf-8')
fence = chr(96) * 3
old = '## 8. 参考文档\n\n' + fence + 'bash\n# 11) S32'
new = '### S32 复现命令（Windows 或 WSL）\n\n' + fence + 'bash\n# 11) S32'
assert old in s, 'anchor not found'
s = s.replace(old, new, 1)
p.write_text(s, encoding='utf-8')
print('fixed')