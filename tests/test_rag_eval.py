import hashlib

import pytest
from pydantic import ValidationError

from app.rag.chunker import Chunk, chunk_document
from app.rag.corpus import Document
from app.rag.retrieval_eval import (
    GoldPair,
    GoldSet,
    evaluate,
    is_relevant,
    run_config,
    unreachable_pairs,
    validate_gold,
)


def test_heading_evidence_matches_chunk_in_that_section():
    chunk = Chunk(
        chunk_id="query-params:3",
        doc_id="query-params",
        doc_title="Query Parameters",
        section="Optional parameters",
        text="You can set a default value so the parameter can be left out.",
    )
    pair = GoldPair(
        id="t1",
        question="How do I make a parameter optional?",
        doc="query-params",
        evidence=["Optional parameters"],
    )
    assert is_relevant(chunk, pair)


def test_heading_evidence_does_not_match_other_doc():
    chunk = Chunk(
        chunk_id="body:1",
        doc_id="body",
        doc_title="Request Body",
        section="Optional parameters",
        text="Some text.",
    )
    pair = GoldPair(
        id="t2",
        question="q",
        doc="query-params",
        evidence=["Optional parameters"],
    )
    assert not is_relevant(chunk, pair)


def fake_embed(texts, kind):
    """Bag-of-words hashing into 64 dims: deterministic, no network."""
    vectors = []
    for text in texts:
        v = [0.0] * 64
        for word in text.lower().split():
            word = word.strip(".,?:|")
            v[int(hashlib.md5(word.encode()).hexdigest(), 16) % 64] += 1
        vectors.append(v)
    return vectors


DOCS = [
    Document(doc_id="cats", title="Cats", text="# Cats\n\n## Food\n\nCats eat salmon and tuna every day."),
    Document(doc_id="cars", title="Cars", text="# Cars\n\n## Engine\n\nThe engine burns petrol inside cylinders."),
]
PAIRS = [
    GoldPair(id="a", question="What fish do cats eat?", doc="cats", evidence=["salmon"]),
    GoldPair(id="b", question="What does the engine burn?", doc="cars", evidence=["petrol"]),
]


def test_run_config_finds_both_gold_chunks():
    report = run_config(DOCS, PAIRS, chunk_size=200, overlap=20, embed=fake_embed)
    assert report.n == 2
    assert report.hit_at["hit@1"] == 1.0
    assert report.mrr == 1.0
    assert report.misses == []


def test_miss_lowers_metrics():
    bad = PAIRS + [GoldPair(id="c", question="What fish do cats eat?", doc="cars", evidence=["petrol"])]
    report = run_config(DOCS, bad, chunk_size=200, overlap=20, embed=fake_embed)
    assert report.hit_at["hit@1"] < 1.0
    assert report.n == 3


def test_validate_gold_flags_bad_evidence_and_unknown_doc():
    pairs = [
        GoldPair(id="ok", question="q", doc="cats", evidence=["salmon"]),
        GoldPair(id="bad", question="q", doc="cats", evidence=["petrol"]),
        GoldPair(id="gone", question="q", doc="nope", evidence=["x"]),
    ]
    problems = validate_gold(pairs, DOCS)
    assert len(problems) == 2
    assert any("bad" in p for p in problems)
    assert any("unknown doc" in p for p in problems)


def test_duplicate_gold_ids_rejected():
    with pytest.raises(ValidationError):
        GoldSet(pairs=[PAIRS[0], PAIRS[0]])


def test_evaluate_reports_rank_two():
    from app.rag.ingest import build_index

    store = build_index(DOCS, chunk_size=200, overlap=20, embed=fake_embed)
    pair = GoldPair(id="z", question="What fish do cats eat?", doc="cats", evidence=["salmon"])
    report = evaluate(store, [pair], fake_embed)
    assert report.questions[0].rank == 1


def test_unreachable_pairs_flags_phrase_split_across_chunks():
    doc = Document(doc_id="d", title="D", text="## S\n\n" + "x" * 95 + "needle phrase" + "y" * 95)
    chunks = chunk_document(doc, chunk_size=100, overlap=0)
    split = GoldPair(id="split", question="q", doc="d", evidence=["needle phrase"])
    fine = GoldPair(id="fine", question="q", doc="d", evidence=["xxxxx"])
    assert unreachable_pairs(chunks, [split, fine]) == ["split"]
