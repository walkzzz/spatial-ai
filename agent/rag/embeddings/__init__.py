"""Optional embedding backend plugin seam for the offline RAG (stdlib only).

Backends are plain single-file Python plugins under this package. A plugin must
expose ``INFO`` (metadata dict) and ``build(options)`` returning an object with
``info()``, ``embed(text) -> dict[int, float]`` and ``cosine(a, b) -> float``.
The default configuration keeps ``enabled=false`` and ``backend="none"`` so the
offline BM25 path remains unchanged.
"""
from __future__ import annotations

import importlib
import re
from pathlib import Path
from typing import Any

BACKEND_NAME_RE = re.compile(r"^[a-z][a-z0-9_]*$")
_PACKAGE_DIR = Path(__file__).resolve().parent


def _validate_name(name: Any) -> str:
    if not isinstance(name, str) or not name.strip():
        raise ValueError("embedding.backend must be a non-empty string")
    candidate = name.strip()
    if not BACKEND_NAME_RE.match(candidate):
        raise ValueError(f"invalid embedding backend name: {candidate!r}")
    return candidate


def _load_plugin_module(name: str) -> Any:
    plugin_path = _PACKAGE_DIR / f"{name}.py"
    if not plugin_path.is_file():
        raise ValueError(f"unknown embedding backend: {name}")
    return importlib.import_module(f"{__name__}.{name}")


def list_embedding_backends() -> list[dict[str, Any]]:
    """Return metadata for every loadable plugin in this package (sorted)."""
    plugins: list[dict[str, Any]] = []
    for path in sorted(_PACKAGE_DIR.glob("*.py")):
        stem = path.stem
        if stem.startswith("_") or not BACKEND_NAME_RE.match(stem):
            continue
        module = importlib.import_module(f"{__name__}.{stem}")
        if not hasattr(module, "build"):
            continue
        info = dict(getattr(module, "INFO", {"name": stem}))
        info.setdefault("name", stem)
        info.setdefault("builtin", True)
        plugins.append(info)
    return plugins


def get_embedding_backend(name: str, options: dict[str, Any] | None = None) -> Any:
    """Instantiate the named embedding backend plugin with validated options."""
    candidate = _validate_name(name)
    module = _load_plugin_module(candidate)
    if not hasattr(module, "build"):
        raise ValueError(f"unknown embedding backend: {candidate}")
    return module.build(dict(options or {}))