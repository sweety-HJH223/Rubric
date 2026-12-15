"""On-disk vector index: numpy matrix + JSON (Phase 3, step E). Cosine similarity."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from app.rag.chunker import Chunk


class VectorStore:
    def __init__(self, chunks: list[Chunk], vectors: np.ndarray, meta: dict | None = None):
        if len(chunks) != len(vectors):
            raise ValueError("chunks and vectors must have the same length")
        if len(chunks) == 0:
            raise ValueError("cannot build an empty index")
        matrix = np.asarray(vectors, dtype=np.float32)
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        self.chunks = chunks
        self.vectors = matrix / norms
        self.meta = meta or {}

    @classmethod
    def build(cls, chunks: list[Chunk], vectors: list[list[float]], meta: dict | None = None):
        return cls(chunks, np.asarray(vectors, dtype=np.float32), meta)

    def search(self, query_vector: list[float], k: int = 5) -> list[tuple[Chunk, float]]:
        q = np.asarray(query_vector, dtype=np.float32)
        norm = np.linalg.norm(q)
        if norm == 0:
            raise ValueError("query vector is all zeros")
        scores = self.vectors @ (q / norm)
        order = np.argsort(-scores)[:k]
        return [(self.chunks[i], float(scores[i])) for i in order]

    def save(self, directory: str | Path) -> None:
        out = Path(directory)
        out.mkdir(parents=True, exist_ok=True)
        np.save(out / "vectors.npy", self.vectors)
        (out / "chunks.json").write_text(
            json.dumps([c.model_dump() for c in self.chunks], ensure_ascii=False),
            encoding="utf-8",
        )
        (out / "meta.json").write_text(json.dumps(self.meta), encoding="utf-8")

    @classmethod
    def load(cls, directory: str | Path) -> "VectorStore":
        src = Path(directory)
        vectors = np.load(src / "vectors.npy")
        raw = json.loads((src / "chunks.json").read_text(encoding="utf-8"))
        meta = json.loads((src / "meta.json").read_text(encoding="utf-8"))
        return cls([Chunk(**c) for c in raw], vectors, meta)
