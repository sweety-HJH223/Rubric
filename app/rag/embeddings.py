"""Embeddings through an OpenAI-compatible /embeddings endpoint, e.g. Ollama (Phase 3, step D)."""

from __future__ import annotations

import os
from typing import Callable

import httpx

Embedder = Callable[[list[str], str], list[list[float]]]  # (texts, kind) -> vectors

# nomic-embed-text needs task prefixes; bge-m3 does not.
PREFIXES = {"nomic-embed-text": ("search_document: ", "search_query: ")}


class EmbeddingError(RuntimeError):
    """Any failure while embedding (network, HTTP status, bad payload)."""


def default_model() -> str:
    return os.environ.get("RUBRIC_EMBED_MODEL") or "nomic-embed-text"


def default_base_url() -> str:
    return (
        os.environ.get("RUBRIC_EMBED_BASE_URL")
        or os.environ.get("RUBRIC_LLM_BASE_URL")
        or "http://localhost:11434/v1"
    )


def _with_prefix(model: str, kind: str, texts: list[str]) -> list[str]:
    pair = PREFIXES.get(model.split(":")[0])
    if not pair:
        return texts
    prefix = pair[0] if kind == "document" else pair[1]
    return [prefix + t for t in texts]


def embed_texts(
    texts: list[str],
    kind: str,
    *,
    model: str | None = None,
    base_url: str | None = None,
    batch_size: int = 32,
    timeout: float = 120.0,
    client: httpx.Client | None = None,
) -> list[list[float]]:
    if kind not in ("document", "query"):
        raise ValueError("kind must be 'document' or 'query'")
    model = model or default_model()
    url = (base_url or default_base_url()).rstrip("/") + "/embeddings"
    prepared = _with_prefix(model, kind, texts)
    own_client = client is None
    http = client or httpx.Client(timeout=timeout)
    vectors: list[list[float]] = []
    try:
        for start in range(0, len(prepared), batch_size):
            batch = prepared[start : start + batch_size]
            try:
                resp = http.post(url, json={"model": model, "input": batch})
            except httpx.HTTPError as exc:
                raise EmbeddingError(f"embedding request failed: {exc}") from exc
            if resp.status_code >= 400:
                raise EmbeddingError(
                    f"embedding endpoint returned {resp.status_code}: {resp.text[:200]}"
                )
            try:
                data = sorted(resp.json()["data"], key=lambda d: d["index"])
                batch_vectors = [d["embedding"] for d in data]
            except (KeyError, TypeError, ValueError) as exc:
                raise EmbeddingError(f"unexpected embedding payload: {exc}") from exc
            if len(batch_vectors) != len(batch):
                raise EmbeddingError("embedding count does not match input count")
            vectors.extend(batch_vectors)
    finally:
        if own_client:
            http.close()
    return vectors


def make_embedder(model: str | None = None, base_url: str | None = None) -> Embedder:
    def embed(texts: list[str], kind: str) -> list[list[float]]:
        return embed_texts(texts, kind, model=model, base_url=base_url)

    return embed
