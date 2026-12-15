import pytest

from app.rag.chunker import Chunk
from app.rag.store import VectorStore


def chunk(i):
    return Chunk(chunk_id=f"d:{i}", doc_id="d", doc_title="D", section="S", text=f"t{i}")


def test_search_ranks_by_cosine():
    store = VectorStore.build([chunk(0), chunk(1)], [[1, 0], [0, 1]])
    top = store.search([0.9, 0.1], k=2)
    assert [c.chunk_id for c, _ in top] == ["d:0", "d:1"]
    assert top[0][1] > top[1][1]


def test_save_and_load_roundtrip(tmp_path):
    store = VectorStore.build([chunk(0), chunk(1)], [[1, 0], [0, 1]], {"embed_model": "m"})
    store.save(tmp_path)
    loaded = VectorStore.load(tmp_path)
    assert loaded.meta == {"embed_model": "m"}
    assert loaded.search([0, 1], k=1)[0][0].chunk_id == "d:1"


def test_empty_index_rejected():
    with pytest.raises(ValueError):
        VectorStore.build([], [])
