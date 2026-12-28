#!/usr/bin/env python3
"""SpatialAI 离线 RAG / 知识检索核心（仅使用 Python 标准库）。

特性：
- 递归收集 agent/knowledge、agent/skills、agent/rules、docs 与根级文档；
- 按 Markdown 标题分节，再按段落切块（带行号区间）；
- BM25 + 标题/路径加权 + 短语命中加权；
- 支持从仓库实时构建，也支持保存/加载紧凑的 index.json；
- 支持固定评测集检索质量门禁（Recall@k / MRR@k / nDCG@k）；
- 中英文混合 tokenizer：ASCII 标识符保留完整词与下划线子词，中文按 bigram；
- 不依赖网络、第三方包或向量数据库，离线可复现。
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

RAG_DIR = Path(__file__).resolve().parent
if str(RAG_DIR) not in sys.path:
    sys.path.insert(0, str(RAG_DIR))

from embeddings import get_embedding_backend, list_embedding_backends  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = Path(__file__).resolve().parent / "config.json"
DEFAULT_EVAL = Path(__file__).resolve().parent / "eval_queries.json"
INDEX_VERSION = 2
EVAL_VERSION = 1
EVAL_THRESHOLD_KEYS = ("recall_at_k", "mrr_at_k", "ndcg_at_k")

ASCII_TOKEN_RE = re.compile(r"[a-z0-9_]+")
CJK_RUN_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]+")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
FENCE_RE = re.compile(r"^\s*(```|~~~)")

ASCII_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has",
    "have", "in", "is", "it", "its", "of", "on", "or", "that", "the", "this",
    "to", "was", "were", "with", "will", "can", "not", "no", "yes", "we",
    "you", "your", "our", "if", "then", "than", "but", "into", "how", "what",
    "why", "when", "where", "which", "who", "all", "any", "each", "per",
}


@dataclass
class Chunk:
    id: str
    path: str
    title: str
    heading: str
    line_start: int
    line_end: int
    text: str
    weight: float = 1.0


@dataclass
class SearchHit:
    path: str
    title: str
    heading: str
    line_start: int
    line_end: int
    score: float
    snippet: str
    weight: float
    embedding_score: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "title": self.title,
            "heading": self.heading,
            "line_start": self.line_start,
            "line_end": self.line_end,
            "score": round(self.score, 6),
            "snippet": self.snippet,
            "weight": self.weight,
            "embedding_score": round(self.embedding_score, 6),
        }


def normalize_text(text: str) -> str:
    return unicodedata.normalize("NFKC", text).lower()


def tokenize(text: str) -> list[str]:
    """Mixed Chinese/English tokenizer used for indexing and querying."""
    normalized = normalize_text(text)
    tokens: list[str] = []
    for match in ASCII_TOKEN_RE.finditer(normalized):
        token = match.group(0)
        if token in ASCII_STOPWORDS:
            continue
        tokens.append(token)
        if "_" in token and len(token) > 3:
            for part in token.split("_"):
                if part and part not in ASCII_STOPWORDS and part != token:
                    tokens.append(part)
    for run in CJK_RUN_RE.findall(normalized):
        if len(run) == 1:
            tokens.append(run)
        else:
            for i in range(len(run) - 1):
                tokens.append(run[i : i + 2])
    return tokens


def _strip_frontmatter(lines: list[str]) -> tuple[list[str], int]:
    """Return lines after optional YAML frontmatter and the 0-based start index."""
    if not lines or lines[0].strip() != "---":
        return lines, 0
    for i in range(1, min(len(lines), 80)):
        if lines[i].strip() == "---":
            return lines[i + 1 :], i + 1
    return lines, 0


def _slice_long_text(text: str, max_chars: int, overlap: int) -> list[str]:
    text = text.strip()
    if not text:
        return []
    if len(text) <= max_chars:
        return [text]
    pieces: list[str] = []
    start = 0
    step = max(1, max_chars - overlap)
    while start < len(text):
        end = min(len(text), start + max_chars)
        piece = text[start:end].strip()
        if piece:
            pieces.append(piece)
        if end >= len(text):
            break
        start += step
    return pieces


def _split_block(
    block_text: str,
    max_chars: int,
    overlap: int,
) -> list[tuple[str, int, int]]:
    """Split a section body into chunks with approximate relative line spans."""
    lines = block_text.splitlines()
    chunks: list[tuple[str, int, int]] = []
    buf: list[str] = []
    buf_start = 0
    buf_len = 0

    def flush(end_line: int) -> None:
        nonlocal buf, buf_len
        if not buf:
            return
        text = "\n".join(buf).strip()
        if text:
            chunks.append((text, buf_start, end_line))
        buf = []
        buf_len = 0

    for idx, line in enumerate(lines):
        stripped = line.strip()
        if not stripped:
            if buf:
                buf.append("")
            continue
        if len(line) > max_chars:
            flush(idx)
            for piece in _slice_long_text(line, max_chars, overlap):
                chunks.append((piece, idx, idx))
            continue
        addition = len(line) + 1
        if buf and buf_len + addition > max_chars:
            flush(idx - 1)
            buf_start = idx
        if not buf:
            buf_start = idx
        buf.append(line)
        buf_len += addition
    flush(len(lines) - 1)
    return chunks


def chunk_markdown(
    text: str,
    path: str,
    weight: float,
    max_chars: int = 1200,
    overlap: int = 120,
) -> list[Chunk]:
    raw_lines = text.splitlines()
    lines, offset = _strip_frontmatter(raw_lines)
    title = Path(path).stem
    for line in lines:
        m = HEADING_RE.match(line)
        if m and len(m.group(1)) == 1:
            title = m.group(2).strip()
            break

    # group by heading while ignoring headings inside fenced code blocks
    sections: list[tuple[str, str, int, list[str]]] = []
    current_heading = ""
    current_lines: list[str] = []
    current_start = 0
    in_fence = False

    def flush_section(end_idx: int) -> None:
        nonlocal current_lines
        body = "\n".join(current_lines).strip()
        if body:
            sections.append((current_heading, body, current_start, current_lines[:]))
        current_lines = []

    for idx, line in enumerate(lines):
        abs_line = idx + 1 + offset
        if FENCE_RE.match(line):
            in_fence = not in_fence
            current_lines.append(line)
            continue
        m = None if in_fence else HEADING_RE.match(line)
        if m:
            flush_section(abs_line - 1)
            current_heading = m.group(2).strip()
            current_start = abs_line
            continue
        if not current_lines:
            current_start = abs_line
        current_lines.append(line)
    flush_section(len(lines) + offset)

    chunks: list[Chunk] = []
    seq = 0
    for heading, body, start_line, body_lines in sections:
        for piece, rel_start, rel_end in _split_block(body, max_chars, overlap):
            line_start = start_line + rel_start
            line_end = max(line_start, start_line + rel_end)
            full_heading = heading or title
            seq += 1
            chunks.append(
                Chunk(
                    id=f"{path}#{seq}",
                    path=path,
                    title=title,
                    heading=full_heading,
                    line_start=line_start,
                    line_end=line_end,
                    text=piece,
                    weight=weight,
                )
            )
    return chunks


def load_config(path: Path = DEFAULT_CONFIG) -> dict[str, Any]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"invalid RAG config: {path}: expected JSON object")
    validate_rag_config(data)
    return data


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _is_finite_number(value: Any) -> bool:
    return _is_number(value) and math.isfinite(float(value))


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def validate_rag_config(config: dict[str, Any]) -> None:
    """Validate RAG chunking/BM25/source structure and name the failing field."""
    if not isinstance(config, dict):
        raise ValueError("invalid RAG config: expected JSON object")
    chunk_chars = config.get("chunk_chars", 1200)
    if not _is_int(chunk_chars) or not (1 <= chunk_chars <= 100000):
        raise ValueError("chunk_chars must be an integer between 1 and 100000")
    chunk_overlap = config.get("chunk_overlap", 120)
    if not _is_int(chunk_overlap) or chunk_overlap < 0:
        raise ValueError("chunk_overlap must be a non-negative integer")
    if chunk_overlap >= chunk_chars:
        raise ValueError("chunk_overlap must be smaller than chunk_chars")
    bm25 = config.get("bm25", {})
    if not isinstance(bm25, dict):
        raise ValueError("bm25 must be a JSON object")
    k1 = bm25.get("k1", 1.5)
    if not _is_finite_number(k1) or float(k1) < 0.0:
        raise ValueError("bm25.k1 must be a finite number greater than or equal to 0")
    b = bm25.get("b", 0.75)
    if not _is_finite_number(b) or not (0.0 <= float(b) <= 1.0):
        raise ValueError("bm25.b must be a finite number between 0 and 1")
    if "sources" in config:
        sources = config["sources"]
        if not isinstance(sources, list):
            raise ValueError("sources must be a list")
        for i, source in enumerate(sources):
            if not isinstance(source, dict):
                raise ValueError(f"sources[{i}] must be a JSON object")
            root = source.get("root")
            if not isinstance(root, str):
                raise ValueError(f"sources[{i}].root must be a string")
            patterns = source.get("patterns")
            if not isinstance(patterns, list):
                raise ValueError(f"sources[{i}].patterns must be a list")
            for j, pattern in enumerate(patterns):
                if not isinstance(pattern, str) or not pattern.strip():
                    raise ValueError(f"sources[{i}].patterns[{j}] must be a non-empty string")
            if "weight" in source:
                weight = source["weight"]
                if not _is_finite_number(weight) or float(weight) <= 0.0:
                    raise ValueError(f"sources[{i}].weight must be a finite number greater than 0")


CHUNK_REQUIRED_FIELDS = {"id", "path", "title", "heading", "line_start", "line_end", "text"}
CHUNK_ALLOWED_FIELDS = CHUNK_REQUIRED_FIELDS | {"weight"}


def validate_index_payload(payload: Any) -> None:
    """Validate a saved RAG index payload before constructing Chunk objects."""
    if not isinstance(payload, dict):
        raise ValueError("invalid RAG index: expected JSON object")
    chunks = payload.get("chunks", [])
    if not isinstance(chunks, list):
        raise ValueError("invalid RAG index: chunks must be a list")
    for i, item in enumerate(chunks):
        prefix = f"invalid RAG index chunks[{i}]"
        if not isinstance(item, dict):
            raise ValueError(f"{prefix}: expected JSON object")
        missing = sorted(CHUNK_REQUIRED_FIELDS - set(item))
        if missing:
            raise ValueError(f"{prefix}: missing field: {missing[0]}")
        extra = sorted(set(item) - CHUNK_ALLOWED_FIELDS)
        if extra:
            raise ValueError(f"{prefix}: unexpected field: {extra[0]}")
        for field in ("id", "path", "title", "heading", "text"):
            value = item[field]
            if not isinstance(value, str):
                raise ValueError(f"{prefix}.{field}: must be a string")
            if not value.strip():
                raise ValueError(f"{prefix}.{field}: must be a non-empty string")
        for field in ("line_start", "line_end"):
            value = item[field]
            if not _is_int(value) or value < 0:
                raise ValueError(f"{prefix}.{field}: must be a non-negative integer")
        if item["line_end"] < item["line_start"]:
            raise ValueError(f"{prefix}.line_start: must be <= line_end")
        weight = item.get("weight", 1.0)
        if not _is_finite_number(weight) or float(weight) <= 0.0:
            raise ValueError(f"{prefix}.weight: must be a finite number greater than 0")


def build_embedding_runtime(config: dict[str, Any] | None) -> dict[str, Any]:
    """Validate embedding configuration and instantiate its backend plugin."""
    config = config or {}
    raw = config.get("embedding")
    if raw is None:
        raw = {"enabled": False, "backend": "none", "weight": 0.0, "min_similarity": 0.0}
    if not isinstance(raw, dict):
        raise ValueError("embedding must be a JSON object")
    enabled = raw.get("enabled", False)
    if not isinstance(enabled, bool):
        raise ValueError("embedding.enabled must be a boolean")
    backend_name = raw.get("backend", "none")
    if not isinstance(backend_name, str) or not backend_name.strip():
        raise ValueError("embedding.backend must be a non-empty string")
    backend_name = backend_name.strip()
    weight = raw.get("weight", 0.5)
    if not _is_number(weight) or not (0.0 <= float(weight) <= 5.0):
        raise ValueError("embedding.weight must be a number between 0 and 5")
    min_similarity = raw.get("min_similarity", 0.15)
    if not _is_number(min_similarity) or not (0.0 <= float(min_similarity) <= 1.0):
        raise ValueError("embedding.min_similarity must be a number between 0 and 1")
    if enabled and backend_name == "none":
        raise ValueError("embedding.backend must not be none when embedding.enabled is true")
    backend = get_embedding_backend(backend_name, raw)
    active = bool(enabled) and backend_name != "none" and float(weight) > 0.0
    return {
        "enabled": bool(enabled),
        "active": active,
        "backend": backend_name,
        "weight": float(weight),
        "min_similarity": float(min_similarity),
        "info": backend.info(),
        "impl": backend,
    }


def embedding_info(config: dict[str, Any]) -> dict[str, Any]:
    runtime = build_embedding_runtime(config)
    return {
        "enabled": runtime["enabled"],
        "active": runtime["active"],
        "backend": runtime["backend"],
        "weight": runtime["weight"],
        "min_similarity": runtime["min_similarity"],
        "info": runtime["info"],
        "backends": list_embedding_backends(),
    }


def discover_files(repo_root: Path, config: dict[str, Any]) -> list[tuple[Path, str, float]]:
    files: dict[str, tuple[Path, float]] = {}
    for source in config.get("sources", []):
        root = repo_root / source["root"] if source["root"] else repo_root
        if not root.exists():
            continue
        weight = float(source.get("weight", 1.0))
        for pattern in source.get("patterns", []):
            for path in sorted(root.glob(pattern)):
                if not path.is_file():
                    continue
                rel = path.relative_to(repo_root).as_posix()
                if rel not in files:
                    files[rel] = (path, weight)
                else:
                    files[rel] = (path, max(files[rel][1], weight))
    return [(p, rel, w) for rel, (p, w) in sorted(files.items())]


class KnowledgeIndex:
    def __init__(
        self,
        chunks: Iterable[Chunk],
        config: dict[str, Any] | None = None,
        repo_root: Path = REPO_ROOT,
    ) -> None:
        self.repo_root = Path(repo_root)
        self.config = config or {"bm25": {"k1": 1.5, "b": 0.75}}
        validate_rag_config(self.config)
        self.chunks: list[Chunk] = list(chunks)
        self.embedding_runtime = build_embedding_runtime(self.config)
        self.embedding_backend = (
            self.embedding_runtime["impl"] if self.embedding_runtime["active"] else None
        )
        self.embedding_weight = float(self.embedding_runtime["weight"])
        self.embedding_min_similarity = float(self.embedding_runtime["min_similarity"])
        self.chunk_tokens: list[list[str]] = []
        self.doc_sources: list[str] = sorted({c.path for c in self.chunks})
        self.df: dict[str, int] = {}
        total_len = 0
        for c in self.chunks:
            heading_tokens = tokenize(c.title + " " + c.heading)
            path_tokens = tokenize(c.path.replace("/", " ").replace(".", " ").replace("-", " "))
            body_tokens = tokenize(c.text)
            tokens = body_tokens + heading_tokens * 2 + path_tokens
            self.chunk_tokens.append(tokens)
            total_len += len(tokens)
            for term in set(tokens):
                self.df[term] = self.df.get(term, 0) + 1
        self.avgdl = (total_len / len(self.chunks)) if self.chunks else 0.0
        bm25 = self.config.get("bm25", {})
        self.k1 = float(bm25.get("k1", 1.5))
        self.b = float(bm25.get("b", 0.75))
        self.chunk_vectors: list[dict[int, float]] = []
        if self.embedding_backend is not None:
            self.chunk_vectors = [
                self.embedding_backend.embed(c.title + "\n" + c.heading + "\n" + c.text)
                for c in self.chunks
            ]

    def stats(self) -> dict[str, Any]:
        return {
            "repo_root": str(self.repo_root),
            "sources": len(self.doc_sources),
            "chunks": len(self.chunks),
            "vocabulary": len(self.df),
            "avg_tokens": round(self.avgdl, 3),
            "files": self.doc_sources,
        }

    def search(self, query: str, top_k: int = 5) -> list[SearchHit]:
        query = (query or "").strip()
        if not query or not self.chunks:
            return []
        top_k = max(1, min(int(top_k), 20))
        q_tokens = tokenize(query)
        embed_active = self.embedding_backend is not None
        q_vec = self.embedding_backend.embed(query) if embed_active else {}
        if not q_tokens and not (embed_active and q_vec):
            return []
        q_counts: dict[str, int] = {}
        for t in q_tokens:
            q_counts[t] = q_counts.get(t, 0) + 1
        n_docs = len(self.chunks)
        q_norm = normalize_text(query)
        q_compact = re.sub(r"\s+", "", q_norm)

        scored: list[tuple[float, int, SearchHit]] = []
        for idx, (chunk, tokens) in enumerate(zip(self.chunks, self.chunk_tokens)):
            tf: dict[str, int] = {}
            if q_tokens and tokens:
                for t in tokens:
                    tf[t] = tf.get(t, 0) + 1
            dl = len(tokens)
            score = 0.0
            matched = 0
            for term, qf in q_counts.items():
                f = tf.get(term, 0)
                if f <= 0:
                    continue
                matched += 1
                df = self.df.get(term, 0)
                idf = math.log(1.0 + (n_docs - df + 0.5) / (df + 0.5))
                denom = f + self.k1 * (1.0 - self.b + self.b * dl / max(self.avgdl, 1e-9))
                score += idf * (f * (self.k1 + 1.0) / denom) * (1.0 + 0.15 * (qf - 1))
            if matched > 0:
                # phrase bonuses make exact API / concept queries rank higher
                haystack = normalize_text(chunk.heading + "\n" + chunk.text)
                hay_compact = re.sub(r"\s+", "", haystack)
                if q_compact and q_compact in hay_compact:
                    score += 2.2
                elif q_norm in haystack:
                    score += 1.6
                if not any(term in normalize_text(chunk.heading) for term in q_counts):
                    score *= 0.94
                score *= chunk.weight

            embedding_score = 0.0
            if embed_active:
                if q_vec and idx < len(self.chunk_vectors):
                    embedding_score = self.embedding_backend.cosine(q_vec, self.chunk_vectors[idx])
                if matched == 0 and embedding_score < self.embedding_min_similarity:
                    continue
                score += self.embedding_weight * embedding_score * 10.0 * chunk.weight
                if score <= 0.0:
                    continue
            elif matched == 0:
                continue
            hit = SearchHit(
                path=chunk.path,
                title=chunk.title,
                heading=chunk.heading,
                line_start=chunk.line_start,
                line_end=chunk.line_end,
                score=score,
                snippet=make_snippet(chunk.text, q_tokens),
                weight=chunk.weight,
                embedding_score=embedding_score if embed_active else 0.0,
            )
            scored.append((score, idx, hit))
        scored.sort(key=lambda item: (-item[0], item[1]))
        return [item[2] for item in scored[:top_k]]

    def to_payload(self) -> dict[str, Any]:
        return {
            "version": INDEX_VERSION,
            "repo_root": ".",
            "config": self.config,
            "stats": {k: v for k, v in self.stats().items() if k not in ("files", "repo_root")},
            "chunks": [
                {
                    "id": c.id,
                    "path": c.path,
                    "title": c.title,
                    "heading": c.heading,
                    "line_start": c.line_start,
                    "line_end": c.line_end,
                    "text": c.text,
                    "weight": c.weight,
                }
                for c in self.chunks
            ],
        }

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(self.to_payload(), ensure_ascii=False, separators=(",", ":")) + "\n",
            encoding="utf-8",
        )

    @classmethod
    def from_payload(
        cls,
        payload: dict[str, Any],
        repo_root: Path = REPO_ROOT,
    ) -> "KnowledgeIndex":
        validate_index_payload(payload)
        chunks = [
            Chunk(**{**item, "weight": item.get("weight", 1.0)})
            for item in payload.get("chunks", [])
        ]
        config = payload.get("config")
        if config is None:
            config = {"bm25": {"k1": 1.5, "b": 0.75}}
        elif not isinstance(config, dict):
            raise ValueError("invalid RAG index: config must be a JSON object")
        return cls(chunks, config, repo_root=repo_root)

    @classmethod
    def load(cls, path: Path, repo_root: Path = REPO_ROOT) -> "KnowledgeIndex":
        payload = json.loads(path.read_text(encoding="utf-8"))
        return cls.from_payload(payload, repo_root=repo_root)


def make_snippet(text: str, query_tokens: list[str], width: int = 320) -> str:
    collapsed = re.sub(r"\s+", " ", text).strip()
    if len(collapsed) <= width:
        return collapsed
    lowered = collapsed.lower()
    pos = -1
    for token in query_tokens:
        if len(token) < 2:
            continue
        found = lowered.find(token)
        if found >= 0:
            pos = found
            break
    if pos < 0:
        return collapsed[:width].rstrip() + "…"
    start = max(0, pos - 90)
    end = min(len(collapsed), start + width)
    snippet = collapsed[start:end].strip()
    if start > 0:
        snippet = "…" + snippet
    if end < len(collapsed):
        snippet = snippet + "…"
    return snippet


def build_index(
    repo_root: Path = REPO_ROOT,
    config_path: Path = DEFAULT_CONFIG,
) -> KnowledgeIndex:
    config = load_config(config_path)
    max_chars = int(config.get("chunk_chars", 1200))
    overlap = int(config.get("chunk_overlap", 120))
    chunks: list[Chunk] = []
    for path, rel, weight in discover_files(repo_root, config):
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            text = path.read_text(encoding="utf-8", errors="replace")
        chunks.extend(chunk_markdown(text, rel, weight, max_chars, overlap))
    return KnowledgeIndex(chunks, config=config, repo_root=repo_root)


def _display_path(path: Path, repo_root: Path) -> str:
    try:
        return Path(path).resolve().relative_to(Path(repo_root).resolve()).as_posix()
    except (OSError, ValueError):
        return str(path)


def compare_payloads(
    expected: Any,
    actual: Any,
    *,
    path: str = "",
    max_diffs: int = 50,
) -> list[str]:
    """Return deterministic dotted-path differences between two JSON payloads."""
    diffs: list[str] = []

    def walk(exp: Any, act: Any, where: str) -> None:
        if len(diffs) >= max_diffs:
            return
        label = where or "<root>"
        if type(exp) is not type(act):
            diffs.append(f"{label}: type {type(exp).__name__} != {type(act).__name__}")
            return
        if isinstance(exp, dict):
            exp_keys = sorted(exp.keys())
            act_keys = sorted(act.keys())
            for key in exp_keys:
                if key not in act:
                    diffs.append(f"{where + '.' if where else ''}{key}: missing key")
                else:
                    walk(exp[key], act[key], f"{where + '.' if where else ''}{key}")
            for key in act_keys:
                if key not in exp:
                    diffs.append(f"{where + '.' if where else ''}{key}: unexpected key")
            return
        if isinstance(exp, list):
            if len(exp) != len(act):
                diffs.append(f"{label}: length {len(exp)} != {len(act)}")
            for i in range(min(len(exp), len(act))):
                walk(exp[i], act[i], f"{label}[{i}]")
            return
        if exp != act:
            exp_s = repr(exp)
            act_s = repr(act)
            if len(exp_s) > 120:
                exp_s = exp_s[:117] + "..."
            if len(act_s) > 120:
                act_s = act_s[:117] + "..."
            diffs.append(f"{label}: {exp_s} != {act_s}")

    walk(expected, actual, path)
    return diffs[:max_diffs]


def check_saved_index(
    index_path: Path,
    repo_root: Path = REPO_ROOT,
    config_path: Path = DEFAULT_CONFIG,
    *,
    max_diffs: int = 50,
) -> dict[str, Any]:
    """Compare a saved RAG index payload with a live build (read-only)."""
    display = _display_path(index_path, repo_root)
    result: dict[str, Any] = {
        "check": "rag-index",
        "passed": False,
        "index": display,
        "stats": {},
        "mismatches": [],
        "error": None,
    }
    try:
        raw = Path(index_path).read_text(encoding="utf-8")
    except FileNotFoundError:
        result["error"] = f"RAG index not found: {display}"
        return result
    except OSError as exc:
        result["error"] = f"cannot read RAG index: {display}: {exc}"
        return result
    try:
        saved = json.loads(raw)
    except json.JSONDecodeError as exc:
        result["error"] = f"invalid RAG index JSON: {display}: {exc}"
        return result
    if not isinstance(saved, dict):
        result["error"] = f"invalid RAG index JSON: {display}: expected JSON object"
        return result
    try:
        live_payload = build_index(repo_root, config_path).to_payload()
    except (ValueError, OSError) as exc:
        result["error"] = f"invalid RAG config: {exc}"
        return result
    diffs = compare_payloads(live_payload, saved, max_diffs=max_diffs)
    result["stats"] = live_payload["stats"]
    result["mismatches"] = diffs
    result["passed"] = not diffs
    return result


def load_eval_dataset(path: Path = DEFAULT_EVAL, repo_root: Path = REPO_ROOT) -> dict[str, Any]:
    """Load and validate a RAG retrieval evaluation dataset."""
    dataset_path = Path(path)
    display = _display_path(dataset_path, repo_root)
    try:
        raw_text = dataset_path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise ValueError(f"RAG eval dataset not found: {display}") from exc
    except OSError as exc:
        raise ValueError(f"cannot read RAG eval dataset: {display}: {exc}") from exc
    try:
        raw = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid RAG eval dataset JSON: {display}: {exc}") from exc
    if not isinstance(raw, dict):
        raise ValueError(f"invalid RAG eval dataset {display}: expected a JSON object")
    version = raw.get("version")
    if isinstance(version, bool) or not isinstance(version, int) or version != EVAL_VERSION:
        raise ValueError(f"invalid RAG eval dataset {display}: version must be {EVAL_VERSION}")
    k = raw.get("k")
    if isinstance(k, bool) or not isinstance(k, int) or not (1 <= k <= 20):
        raise ValueError(f"invalid RAG eval dataset {display}: k must be between 1 and 20")
    thresholds = raw.get("thresholds")
    if not isinstance(thresholds, dict):
        raise ValueError(f"invalid RAG eval dataset {display}: thresholds must be a JSON object")
    normalized_thresholds: dict[str, float] = {}
    for name in EVAL_THRESHOLD_KEYS:
        value = thresholds.get(name)
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(float(value))
            or not (0.0 <= float(value) <= 1.0)
        ):
            raise ValueError(
                f"invalid RAG eval dataset {display}: thresholds.{name} must be a number in [0, 1]"
            )
        normalized_thresholds[name] = float(value)
    for name in sorted(thresholds):
        if name not in EVAL_THRESHOLD_KEYS:
            raise ValueError(
                f"invalid RAG eval dataset {display}: unexpected threshold key: {name}"
            )
    queries_raw = raw.get("queries")
    if not isinstance(queries_raw, list):
        raise ValueError(f"invalid RAG eval dataset {display}: queries must be a JSON array")
    if len(queries_raw) < 10:
        raise ValueError(f"invalid RAG eval dataset {display}: queries must contain at least 10 queries")
    if len(queries_raw) > 100:
        raise ValueError(f"invalid RAG eval dataset {display}: queries must contain at most 100 queries")
    queries: list[dict[str, str]] = []
    seen_ids: set[str] = set()
    for idx, item in enumerate(queries_raw):
        if not isinstance(item, dict):
            raise ValueError(
                f"invalid RAG eval dataset {display}: queries[{idx}] must be a JSON object"
            )
        qid = item.get("id")
        if not isinstance(qid, str) or not qid.strip():
            raise ValueError(
                f"invalid RAG eval dataset {display}: queries[{idx}].id must be a non-empty string"
            )
        qid = qid.strip()
        if qid in seen_ids:
            raise ValueError(f"invalid RAG eval dataset {display}: duplicate query id: {qid}")
        seen_ids.add(qid)
        query_text = item.get("query")
        if not isinstance(query_text, str) or not query_text.strip():
            raise ValueError(
                f"invalid RAG eval dataset {display}: queries[{idx}].query must be a non-empty string"
            )
        source = item.get("expected_source")
        posix = source.strip().replace("\\", "/") if isinstance(source, str) else ""
        parts = posix.split("/") if posix else []
        if (
            not posix
            or not posix.endswith(".md")
            or len(posix) <= 3
            or posix.startswith("/")
            or ":" in posix
            or any(part in ("", ".", "..") for part in parts)
        ):
            raise ValueError(
                f"invalid RAG eval dataset {display}: queries[{idx}].expected_source "
                "must be a repo-relative .md path"
            )
        queries.append({"id": qid, "query": query_text.strip(), "expected_source": posix})
    return {
        "version": version,
        "k": k,
        "thresholds": normalized_thresholds,
        "queries": queries,
    }


def evaluate_retrieval(index: KnowledgeIndex, dataset: dict[str, Any]) -> dict[str, Any]:
    """Evaluate retrieval quality with Recall@k, MRR@k and nDCG@k."""
    k = int(dataset["k"])
    thresholds = {name: float(dataset["thresholds"][name]) for name in EVAL_THRESHOLD_KEYS}
    query_rows: list[dict[str, Any]] = []
    recall_sum = 0.0
    mrr_sum = 0.0
    ndcg_sum = 0.0
    for item in dataset["queries"]:
        query = item["query"]
        expected = item["expected_source"]
        hits = index.search(query, k)
        top_sources: list[str] = []
        for hit in hits:
            if hit.path not in top_sources:
                top_sources.append(hit.path)
        hit_rank = next((i for i, hit in enumerate(hits, 1) if hit.path == expected), 0)
        recall = 1.0 if hit_rank else 0.0
        mrr = (1.0 / hit_rank) if hit_rank else 0.0
        ndcg = (1.0 / math.log2(hit_rank + 1)) if hit_rank else 0.0
        recall_sum += recall
        mrr_sum += mrr
        ndcg_sum += ndcg
        query_rows.append(
            {
                "id": item["id"],
                "query": query,
                "expected_source": expected,
                "hit_rank": hit_rank,
                "recall": round(recall, 6),
                "mrr": round(mrr, 6),
                "ndcg": round(ndcg, 6),
                "top_sources": top_sources,
            }
        )
    total = len(query_rows)
    metrics = {
        "recall_at_k": (recall_sum / total) if total else 0.0,
        "mrr_at_k": (mrr_sum / total) if total else 0.0,
        "ndcg_at_k": (ndcg_sum / total) if total else 0.0,
    }
    failures = [
        f"{name}={metrics[name]:.4f} < {thresholds[name]:.4f}"
        for name in EVAL_THRESHOLD_KEYS
        if metrics[name] < thresholds[name]
    ]
    return {
        "eval_version": EVAL_VERSION,
        "k": k,
        "query_count": total,
        "thresholds": thresholds,
        "metrics": {name: round(metrics[name], 6) for name in EVAL_THRESHOLD_KEYS},
        "passed": not failures,
        "failures": failures,
        "queries": query_rows,
    }


def _print_hits(hits: list[SearchHit]) -> None:
    if not hits:
        print("no results")
        return
    for i, hit in enumerate(hits, 1):
        print(f"{i}. [{hit.score:.4f}] {hit.path}:{hit.line_start}-{hit.line_end} — {hit.heading}")
        print(f"   {hit.snippet}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="SpatialAI offline RAG / knowledge search")
    parser.add_argument("--repo-root", type=Path, default=REPO_ROOT)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    sub = parser.add_subparsers(dest="command", required=True)

    q = sub.add_parser("query", help="query the knowledge base")
    q.add_argument("query")
    q.add_argument("--top-k", type=int, default=5)
    q.add_argument("--json", action="store_true")
    q.add_argument("--index", type=Path, default=None)

    b = sub.add_parser("build", help="build and write index.json")
    b.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "index.json")

    s = sub.add_parser("stats", help="show corpus stats")
    s.add_argument("--json", action="store_true")
    s.add_argument("--index", type=Path, default=None)

    c = sub.add_parser("check", help="check saved index.json against a live build")
    c.add_argument("--index", type=Path, default=Path(__file__).resolve().parent / "index.json")

    e = sub.add_parser("embedding-info", help="show configured embedding backend and plugins")
    e.add_argument("--json", action="store_true")

    ev = sub.add_parser("eval", help="evaluate retrieval quality against a fixed query set")
    ev.add_argument("--dataset", type=Path, default=DEFAULT_EVAL)
    ev.add_argument("--index", type=Path, default=None)
    ev.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)
    try:
        return _execute(args)
    except (ValueError, OSError) as exc:
        print(f"RAG ERROR: {exc}")
        return 2


def _execute(args: argparse.Namespace) -> int:
    if args.command == "query":
        index = (
            KnowledgeIndex.load(args.index, repo_root=args.repo_root)
            if args.index
            else build_index(args.repo_root, args.config)
        )
        hits = index.search(args.query, args.top_k)
        if args.json:
            print(json.dumps([h.to_dict() for h in hits], ensure_ascii=False, indent=2))
        else:
            _print_hits(hits)
        return 0 if hits else 1
    if args.command == "build":
        index = build_index(args.repo_root, args.config)
        index.save(args.out)
        stats = index.stats()
        print(
            f"index written: {args.out} sources={stats['sources']} chunks={stats['chunks']} "
            f"vocabulary={stats['vocabulary']}"
        )
        return 0
    if args.command == "stats":
        index = (
            KnowledgeIndex.load(args.index, repo_root=args.repo_root)
            if args.index
            else build_index(args.repo_root, args.config)
        )
        stats = index.stats()
        if args.json:
            print(json.dumps(stats, ensure_ascii=False, indent=2))
        else:
            print(
                f"sources={stats['sources']} chunks={stats['chunks']} "
                f"vocabulary={stats['vocabulary']} avg_tokens={stats['avg_tokens']}"
            )
        return 0
    if args.command == "check":
        result = check_saved_index(args.index, repo_root=args.repo_root, config_path=args.config)
        if result["passed"]:
            stats = result["stats"]
            print(
                f"RAG INDEX CHECK OK index={result['index']} sources={stats['sources']} "
                f"chunks={stats['chunks']} vocabulary={stats['vocabulary']}"
            )
            return 0
        if result["error"]:
            print(f"RAG INDEX CHECK FAIL: {result['error']}")
            return 2
        print(f"RAG INDEX CHECK FAIL index={result['index']} mismatches={len(result['mismatches'])}")
        for diff in result["mismatches"]:
            print(f" - {diff}")
        return 1
    if args.command == "embedding-info":
        info = embedding_info(load_config(args.config))
        if args.json:
            print(json.dumps(info, ensure_ascii=False, indent=2))
        else:
            plugin = info["info"]
            print(
                f"embedding enabled={str(info['enabled']).lower()} active={str(info['active']).lower()} "
                f"backend={info['backend']} weight={info['weight']} "
                f"min_similarity={info['min_similarity']} kind={plugin.get('kind', 'unknown')}"
            )
            print("available=" + ",".join(b["name"] for b in info["backends"]))
        return 0
    if args.command == "eval":
        dataset = load_eval_dataset(args.dataset, repo_root=args.repo_root)
        index = (
            KnowledgeIndex.load(args.index, repo_root=args.repo_root)
            if args.index
            else build_index(args.repo_root, args.config)
        )
        result = evaluate_retrieval(index, dataset)
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            metrics = result["metrics"]
            summary = (
                f"queries={result['query_count']} k={result['k']} "
                f"recall_at_k={metrics['recall_at_k']:.4f} "
                f"mrr_at_k={metrics['mrr_at_k']:.4f} "
                f"ndcg_at_k={metrics['ndcg_at_k']:.4f}"
            )
            if result["passed"]:
                print(f"RAG EVAL OK {summary}")
            else:
                print(f"RAG EVAL FAIL {summary} failures={len(result['failures'])}")
                for failure in result["failures"]:
                    print(f" - {failure}")
        return 0 if result["passed"] else 1
    return 2


if __name__ == "__main__":
    raise SystemExit(main())