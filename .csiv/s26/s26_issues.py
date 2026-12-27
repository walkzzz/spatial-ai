import json
import subprocess
import sys
from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')
SKILL = ROOT / '.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts'
EV = ROOT / '.csiv/s26/evidence'
issues_jsonl = ROOT / '.csiv/issues.jsonl'


def run(cmd):
    r = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)
    print(r.returncode, (r.stdout + r.stderr).strip()[:400])
    return r


existing_text = issues_jsonl.read_text(encoding='utf-8') if issues_jsonl.exists() else ''
records = [
    ("minor", "GREEN", "S26: 知识库 GIS 头文件名与模块实际头文件不一致",
     "知识库 GIS 头文件名",
     "agent-knowledge-header-mismatch.txt",
     "agent/knowledge/02-architecture-and-modules.md 与 04-gis-postgis-and-datasets.md 初稿把 GIS 头文件写成 geohash.hpp/coordinates.hpp/spatial_index.hpp，但实际 modules/gis/include/spatialai/gis 为 geo.hpp/geonames.hpp/index.hpp/ourairports.hpp/spherical_index.hpp；对照 modules 实际目录后修正。",
     "已修复知识库 02/04 头文件名为实际 geo.hpp/geonames.hpp/index.hpp/ourairports.hpp/spherical_index.hpp；规则 R1/R4 要求先核对实际头文件再同步文档；门禁用例 test_knowledge_manifest_matches_files 与 test_mcp_stdio_protocol_roundtrip 钉住 index.hpp 断言，阈值=6/6 通过 0 失败。"),
    ("minor", "VERIFY", "S26: MCP 单测误断言 spatial_index.hpp 导致失败",
     "MCP 单测误断言",
     "agent-test-header-assertion.txt",
     "agent/tests/test_agent_delivery.py 首次运行时 test_mcp_stdio_protocol_roundtrip 断言 any(h.endswith('spatial_index.hpp')) 失败，实际 GIS 头文件为 index.hpp；修改断言为 index.hpp 后 6/6 通过。",
     "已修复 test_agent_delivery.py 断言为 index.hpp 并在 Windows/WSL 均运行通过；规则 R4/R10 要求公开资产以测试钉住；门禁用例 test_mcp_stdio_protocol_roundtrip 与 test_manifest_entrypoints_exist；阈值=交付测试 6/6、RAG 9/9 全部通过。"),
    ("minor", "VERIFY", "S26: doc_audit.py 硬编码 WSL 路径导致 Windows Python 失败",
     "doc_audit.py 硬编码",
     "s26-doc-audit-path.txt",
     "python .csiv/s26/doc_audit.py 初始把 ROOT 写死 /mnt/d/forWorkbuddy/spatial-ai，在 Windows Python 下读取 manifest 为空并 JSONDecodeError；改为 Path(__file__).resolve().parents[2] 后跨平台通过。",
     "doc_audit.py 改为相对仓库根路径并移除硬编码 /mnt/d 引用；规则 R11 要求验证命令真实可跑；门禁 S26 DOC AUDIT OK；阈值=错误数 0、跨 Windows/WSL 均 rc=0。"),
    ("minor", "VERIFY", "S26: CI 作业审计把矩阵展开数当成 YAML 定义数",
     "CI 作业审计",
     "s26-ci-job-count.txt",
     "doc_audit.py 初版要求 ci.yml YAML 中 12 个顶层 job，但实际是 11 个 job 定义（build-and-test 含 g++/clang++ matrix 展开为 2 个运行 job，共 12 个 GitHub Actions job）；改为核对 11 个定义 + matrix + 12 运行 job。",
     "doc_audit.py 改为校验 11 个 CI job 定义、build-and-test matrix 展开 12 个运行 job，并校验 format 作业含 Agent/RAG 测试步骤；规则 R11；门禁 doc_audit.py 与 ci-config-check.log 断言 workflow_jobs=11 runtime_jobs=12 has_agent_step=True；阈值=0 失败。"),
]
for severity, stage, summary, match_key, detail_name, detail, resolution in records:
    if summary not in existing_text:
        detail_path = EV / detail_name
        detail_path.write_text(detail + "\n", encoding='utf-8')
        r = run([sys.executable, str(SKILL / '记录问题.py'), str(ROOT), severity, stage, summary, 'project', str(detail_path)])
        if r.returncode != 0:
            raise SystemExit(r.returncode)
        existing_text = issues_jsonl.read_text(encoding='utf-8')
    # close using a unique summary substring (matches issues.jsonl norm ids)
    r = run([sys.executable, str(SKILL / '关闭问题.py'), str(ROOT), '--match', match_key, '--resolution', resolution, '--strict'])
    if r.returncode not in (0, 3):
        raise SystemExit(r.returncode)

print('S26 issue helper done')