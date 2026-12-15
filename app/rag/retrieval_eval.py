"""Retrieval evaluation: hit@k and MRR on gold pairs (Phase 4).

CLI:
  python -m app.rag.retrieval_eval --validate
  python -m app.rag.retrieval_eval --config 400:50 --config 800:100
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import yaml
from pydantic import BaseModel, Field, model_validator

from app.rag.chunker import Chunk, chunk_corpus
from app.rag.corpus import Document, load_corpus
from app.rag.embeddings import Embedder, default_model, make_embedder
from app.rag.ingest import build_index
from app.rag.store import VectorStore

MAX_DEPTH = 10  # ranks beyond this count as a miss


class GoldPair(BaseModel):
    id: str
    question: str
    doc: str  # doc_id (file name without .md)
    evidence: list[str] = Field(min_length=1)  # any one phrase inside a chunk = relevant


class GoldSet(BaseModel):
    pairs: list[GoldPair] = Field(min_length=1)

    @model_validator(mode="after")
    def _unique_ids(self) -> "GoldSet":
        ids = [p.id for p in self.pairs]
        if len(ids) != len(set(ids)):
            raise ValueError("gold pair ids must be unique")
        return self


class QuestionResult(BaseModel):
    id: str
    question: str
    rank: int | None
    top_chunks: list[str]


class RetrievalReport(BaseModel):
    n: int
    hit_at: dict[str, float]
    mrr: float
    misses: list[str]
    questions: list[QuestionResult]


def load_gold(path: str | Path) -> list[GoldPair]:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    return GoldSet.model_validate(raw).pairs


def _norm(text: str) -> str:
    return " ".join(text.split()).lower()


def is_relevant(chunk: Chunk, pair: GoldPair) -> bool:
    if chunk.doc_id != pair.doc:
        return False
    searchable = _norm(f"{chunk.section}\n{chunk.text}")
    return any(_norm(e) in searchable for e in pair.evidence)


def validate_gold(pairs: list[GoldPair], docs: list[Document]) -> list[str]:
    """Return problems: unknown doc or evidence that never appears in that doc."""
    by_id = {d.doc_id: _norm(d.text) for d in docs}
    problems = []
    for pair in pairs:
        if pair.doc not in by_id:
            problems.append(f"{pair.id}: unknown doc '{pair.doc}'")
            continue
        if not any(_norm(e) in by_id[pair.doc] for e in pair.evidence):
            problems.append(f"{pair.id}: no evidence phrase found in {pair.doc}")
    return problems


def unreachable_pairs(chunks: list[Chunk], pairs: list[GoldPair]) -> list[str]:
    """Gold pair ids that no chunk can ever match (a guaranteed miss)."""
    return [p.id for p in pairs if not any(is_relevant(c, p) for c in chunks)]


def evaluate(
    store: VectorStore,
    pairs: list[GoldPair],
    embed: Embedder,
    ks: tuple[int, ...] = (1, 3, 5),
) -> RetrievalReport:
    depth = max(MAX_DEPTH, *ks)
    query_vectors = embed([p.question for p in pairs], "query")
    results: list[QuestionResult] = []
    for pair, vector in zip(pairs, query_vectors):
        hits = store.search(vector, depth)
        rank = next((i for i, (c, _) in enumerate(hits, 1) if is_relevant(c, pair)), None)
        results.append(
            QuestionResult(
                id=pair.id,
                question=pair.question,
                rank=rank,
                top_chunks=[c.chunk_id for c, _ in hits[:3]],
            )
        )
    n = len(results)
    hit_at = {f"hit@{k}": sum(1 for r in results if r.rank is not None and r.rank <= k) / n for k in ks}
    mrr = sum(1 / r.rank for r in results if r.rank) / n
    return RetrievalReport(
        n=n,
        hit_at=hit_at,
        mrr=mrr,
        misses=[r.id for r in results if r.rank is None],
        questions=results,
    )


def run_config(
    docs: list[Document],
    pairs: list[GoldPair],
    *,
    chunk_size: int,
    overlap: int,
    embed: Embedder,
    embed_model: str = "unknown",
) -> RetrievalReport:
    store = build_index(docs, chunk_size=chunk_size, overlap=overlap, embed=embed, embed_model=embed_model)
    return evaluate(store, pairs, embed)


def _table(rows: list[tuple[str, RetrievalReport]]) -> str:
    lines = ["| config | n | hit@1 | hit@3 | hit@5 | MRR |", "|---|---|---|---|---|---|"]
    for name, rep in rows:
        h = rep.hit_at
        lines.append(f"| {name} | {rep.n} | {h['hit@1']:.2f} | {h['hit@3']:.2f} | {h['hit@5']:.2f} | {rep.mrr:.3f} |")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Rubric retrieval evaluation")
    parser.add_argument("--corpus", default="data/corpus")
    parser.add_argument("--gold", default="data/gold/fastapi.yaml")
    parser.add_argument("--model", default=None)
    parser.add_argument("--base-url", default=None)
    parser.add_argument("--config", action="append", default=[], help="chunk_size:overlap")
    parser.add_argument("--out", default="results/retrieval.json")
    parser.add_argument("--validate", action="store_true", help="check gold evidence only")
    parser.add_argument("--check-reachable", action="store_true", help="list gold pairs no chunk can match")
    args = parser.parse_args()

    docs = load_corpus(args.corpus)
    pairs = load_gold(args.gold)
    problems = validate_gold(pairs, docs)
    for problem in problems:
        print("PROBLEM:", problem)
    if args.validate or problems:
        print(f"{len(pairs)} gold pairs, {len(problems)} problems")
        raise SystemExit(1 if problems else 0)

    if args.check_reachable:
        for spec in args.config or ["400:50", "800:100", "1200:150"]:
            size, overlap = (int(x) for x in spec.split(":"))
            missing = unreachable_pairs(chunk_corpus(docs, size, overlap), pairs)
            print(f"size={size} overlap={overlap}: unreachable = {missing or 'none'}")
        raise SystemExit(0)

    model = args.model or default_model()
    embed = make_embedder(model, args.base_url)
    configs = args.config or ["800:100"]
    rows: list[tuple[str, RetrievalReport]] = []
    for spec in configs:
        size, overlap = (int(x) for x in spec.split(":"))
        report = run_config(docs, pairs, chunk_size=size, overlap=overlap, embed=embed, embed_model=model)
        rows.append((f"{model} size={size} overlap={overlap}", report))

    print(_table(rows))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps({name: rep.model_dump() for name, rep in rows}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"saved {out}")


if __name__ == "__main__":
    main()
