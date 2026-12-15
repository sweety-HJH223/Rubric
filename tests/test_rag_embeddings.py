import json

import httpx
import pytest

from app.rag.embeddings import EmbeddingError, embed_texts


def make_client(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_vectors_returned_in_input_order_and_prefix_applied():
    seen = {}

    def handler(request):
        seen["body"] = json.loads(request.content)
        return httpx.Response(
            200,
            json={"data": [{"index": 1, "embedding": [0, 1]}, {"index": 0, "embedding": [1, 0]}]},
        )

    out = embed_texts(
        ["a", "b"], "query", model="nomic-embed-text", base_url="http://x/v1", client=make_client(handler)
    )
    assert out == [[1, 0], [0, 1]]
    assert seen["body"]["input"] == ["search_query: a", "search_query: b"]


def test_no_prefix_for_other_models():
    seen = {}

    def handler(request):
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json={"data": [{"index": 0, "embedding": [1]}]})

    embed_texts(["a"], "document", model="bge-m3", base_url="http://x/v1", client=make_client(handler))
    assert seen["body"]["input"] == ["a"]


def test_http_error_becomes_embedding_error():
    client = make_client(lambda r: httpx.Response(404, text="model not found"))
    with pytest.raises(EmbeddingError):
        embed_texts(["a"], "query", model="m", base_url="http://x/v1", client=client)


def test_bad_kind_rejected():
    with pytest.raises(ValueError):
        embed_texts(["a"], "other", model="m", base_url="http://x/v1")
