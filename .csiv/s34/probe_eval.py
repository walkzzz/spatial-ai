from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "agent/rag"))
from rag import build_index  # noqa: E402

queries = [
    ("postgis_pool", "PostGIS 连接池 临时表 隔离 reused"),
    ("h3_spherical", "H3 球面索引 spherical index"),
    ("ourairports", "OurAirports airports.csv 86611 机场"),
    ("csiv_process", "CSIV 复盘 设计过程 预登记 门禁"),
    ("mcp_combinators", "MCP schema allOf anyOf $ref 组合校验"),
    ("mcp_string_constraints", "MCP schema minLength maxLength pattern 字符串约束"),
    ("rag_embedding", "RAG 可选嵌入 hashed_ngram 混合检索 typo"),
    ("benchmark_summary", "benchmark summary suites sources get_benchmark_summary"),
    ("postgis_geography", "PostGIS geography WGS84 spheroid 测地距离"),
    ("rstar_bulk_load", "R*-tree bulk load STR 批量装载"),
    ("rag_index_payload", "RAG 配置结构 索引载荷 校验 negative proof"),
    ("agent_negative", "Agent 负向证明 21 类 交付测试 19 项 S33"),
    ("csiv_issues", "CSIV 问题台账 strict 关闭 复盘 度量"),
    ("airports_dataset", "GeoNames cities1000 OurAirports 公开数据集 SHA-256"),
]
index = build_index(ROOT)
for qid, query in queries:
    hits = index.search(query, 5)
    print(f"## {qid}: {query}")
    for i, h in enumerate(hits, 1):
        print(f"  {i}. {h.score:.4f} {h.path} :: {h.heading[:50]}")
    print()