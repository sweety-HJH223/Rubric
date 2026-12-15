"""Build and save an index: python -m app.rag.ingest (Phase 3, step F)."""

from __future__ import annotations

import argparse

from app.rag.chunker import chunk_corpus
from app.rag.corpus import Document, load_corpus
from app.rag.embeddings import Embedder, default_model, make_embedder
from app.rag.store import VectorStore


def build_index(
    docs: list[Document],
    *,
    chunk_size: int,
    overlap: int,
    embed: Embedder,
    embed_model: str = "unknown",
) -> VectorStore:
    chunks = chunk_corpus(docs, chunk_size, overlap)
    if not chunks:
        raise ValueError("corpus produced no chunks")
    vectors = embed([c.embedding_text for c in chunks], "document")
    meta = {
        "chunk_size": chunk_size,
        "overlap": overlap,
        "embed_model": embed_model,
        "n_docs": len(docs),
        "n_chunks": len(chunks),
    }
    return VectorStore.build(chunks, vectors, meta)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the Rubric retrieval index")
    parser.add_argument("--corpus", default="data/corpus")
    parser.add_argument("--out", default="data/index")
    parser.add_argument("--chunk-size", type=int, default=800)
    parser.add_argument("--overlap", type=int, default=100)
    parser.add_argument("--model", default=None)
    parser.add_argument("--base-url", default=None)
    args = parser.parse_args()

    docs = load_corpus(args.corpus)
    model = args.model or default_model()
    store = build_index(
        docs,
        chunk_size=args.chunk_size,
        overlap=args.overlap,
        embed=make_embedder(model, args.base_url),
        embed_model=model,
    )
    store.save(args.out)
    print(f"indexed {store.meta['n_docs']} docs -> {store.meta['n_chunks']} chunks in {args.out}")


if __name__ == "__main__":
    main()
