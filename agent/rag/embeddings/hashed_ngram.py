"""Deterministic sparse feature-hash embedding backend (stdlib only).

This is an offline lexical-subword feature embedding, not a learned semantic
model: ASCII identifiers are split into character n-grams (with token features)
and CJK runs into bigram/trigram features, each hashed with ``hashlib.blake2b``
into signed sparse buckets and L2-normalized. It is deterministic across
processes and provides typo-tolerant/fuzzy lexical recall without network,
model files or third-party packages.
"""
from __future__ import annotations

import hashlib
import math
import re
import unicodedata
from typing import Any

NAME = "hashed_ngram"
INFO: dict[str, Any] = {
    "name": NAME,
    "description": "Deterministic sparse feature-hash n-gram embedding (offline, stdlib; lexical-subword, not a learned semantic model).",
    "kind": "feature-hash",
    "builtin": True,
    "dimensions": 256,
    "ngram_min": 3,
    "ngram_max": 4,
    "include_tokens": True,
}

_ASCII_TOKEN_RE = re.compile(r"[a-z0-9_]+")
_CJK_RUN_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]+")


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _validate_options(options: dict[str, Any]) -> dict[str, Any]:
    dimensions = options.get("dimensions", 256)
    if not _is_int(dimensions) or not (8 <= dimensions <= 4096):
        raise ValueError("embedding.dimensions must be an integer between 8 and 4096")
    ngram_min = options.get("ngram_min", 3)
    if not _is_int(ngram_min) or not (1 <= ngram_min <= 8):
        raise ValueError("embedding.ngram_min must be an integer between 1 and 8")
    ngram_max = options.get("ngram_max", 4)
    if not _is_int(ngram_max) or not (1 <= ngram_max <= 8):
        raise ValueError("embedding.ngram_max must be an integer between 1 and 8")
    if ngram_min > ngram_max:
        raise ValueError("embedding.ngram_min must be <= embedding.ngram_max")
    include_tokens = options.get("include_tokens", True)
    if not isinstance(include_tokens, bool):
        raise ValueError("embedding.include_tokens must be a boolean")
    return {
        "dimensions": dimensions,
        "ngram_min": ngram_min,
        "ngram_max": ngram_max,
        "include_tokens": include_tokens,
    }


def _features(text: str, ngram_min: int, ngram_max: int, include_tokens: bool) -> list[str]:
    normalized = unicodedata.normalize("NFKC", text).lower()
    features: list[str] = []
    for match in _ASCII_TOKEN_RE.finditer(normalized):
        token = match.group(0)
        parts = [token]
        if "_" in token:
            parts.extend(part for part in token.split("_") if part and part != token)
        for part in parts:
            if include_tokens:
                features.append("t:" + part)
            if len(part) < ngram_min:
                continue
            padded = f"^{part}$"
            for size in range(ngram_min, ngram_max + 1):
                if len(padded) < size:
                    continue
                for i in range(len(padded) - size + 1):
                    features.append("a:" + padded[i : i + size])
    for run in _CJK_RUN_RE.findall(normalized):
        if len(run) == 1:
            features.append("c:" + run)
            continue
        for size in (2, 3):
            if len(run) < size or size > ngram_max:
                continue
            for i in range(len(run) - size + 1):
                features.append("c:" + run[i : i + size])
    return features


class HashedNgramEmbeddingBackend:
    def __init__(self, options: dict[str, Any] | None = None) -> None:
        validated = _validate_options(dict(options or {}))
        self.dimensions: int = validated["dimensions"]
        self.ngram_min: int = validated["ngram_min"]
        self.ngram_max: int = validated["ngram_max"]
        self.include_tokens: bool = validated["include_tokens"]

    def info(self) -> dict[str, Any]:
        info = dict(INFO)
        info.update(
            {
                "dimensions": self.dimensions,
                "ngram_min": self.ngram_min,
                "ngram_max": self.ngram_max,
                "include_tokens": self.include_tokens,
            }
        )
        return info

    def embed(self, text: str) -> dict[int, float]:
        if not isinstance(text, str) or not text.strip():
            return {}
        vec: dict[int, float] = {}
        for feature in _features(text, self.ngram_min, self.ngram_max, self.include_tokens):
            digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
            value = int.from_bytes(digest, "big")
            index = value % self.dimensions
            sign = 1.0 if (value >> 63) == 0 else -1.0
            vec[index] = vec.get(index, 0.0) + sign
        norm = math.sqrt(sum(v * v for v in vec.values()))
        if norm <= 0.0:
            return {}
        return {index: v / norm for index, v in vec.items() if abs(v) > 1e-15}

    def cosine(self, a: dict[int, float], b: dict[int, float]) -> float:
        if not a or not b:
            return 0.0
        if len(a) > len(b):
            a, b = b, a
        score = sum(v * b.get(index, 0.0) for index, v in a.items())
        return max(-1.0, min(1.0, score))


def build(options: dict[str, Any] | None = None) -> HashedNgramEmbeddingBackend:
    return HashedNgramEmbeddingBackend(options)