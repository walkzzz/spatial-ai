批量替换 agent/manifest.json description 时多出一个引号，python -m json.tool 报 json.decoder.JSONDecodeError；修正为合法 JSON 后 doc_audit.py 通过。
