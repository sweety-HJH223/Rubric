from fastapi.testclient import TestClient

from app import llm_client
from app.main import app

client = TestClient(app)


def test_health():
    r = client.get("/")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_test_cases_endpoint():
    r = client.get("/test-cases")
    assert r.status_code == 200
    assert len(r.json()["test_cases"]) >= 7


def test_compare_with_mocked_llm(monkeypatch):
    outputs = {
        "good": '```json\n{"name": "t", "value": 1}\n```\n```python\nx = 1\n```',
        "bad": "I'm sorry, TODO later",
    }
    monkeypatch.setattr(llm_client, "generate", lambda prompt, **kw: outputs[prompt])
    r = client.post("/compare", json={"prompt_a": "good", "prompt_b": "bad"})
    assert r.status_code == 200
    body = r.json()
    assert body["summary_a"]["score_pct"] > body["summary_b"]["score_pct"]


def test_compare_surfaces_llm_errors_as_502(monkeypatch):
    def boom(*a, **kw):
        raise llm_client.LLMClientError("upstream down")

    monkeypatch.setattr(llm_client, "generate", boom)
    r = client.post("/compare", json={"prompt_a": "a", "prompt_b": "b"})
    assert r.status_code == 502
