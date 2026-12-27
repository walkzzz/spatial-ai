"""No-op embedding backend: keeps the default RAG path pure BM25."""
from __future__ import annotations

from typing import Any

NAME = "none"
INFO: dict[str, Any] = {
    "name": NAME,
    "description": "Disabled embedding backend (default); BM25 lexical retrieval only.",
    "kind": "none",
    "builtin": True,
}


class NoneEmbeddingBackend:
    def info(self) -> dict[str, Any]:
        return dict(INFO)

    def embed(self, text: str) -> dict[int, float]:
        return {}

    def cosine(self, a: dict[int, float], b: dict[int, float]) -> float:
        return 0.0


def build(options: dict[str, Any] | None = None) -> NoneEmbeddingBackend:
    del options
    return NoneEmbeddingBackend()