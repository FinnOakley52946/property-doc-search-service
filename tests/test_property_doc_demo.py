import pytest

from scripts.property_doc_demo import DemoClient


def test_demo_vectors_are_local_ranked_and_not_shared(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("INFRAI_API_KEY", "test-key")
    client = DemoClient()

    def unexpected_request(*args, **kwargs):
        pytest.fail("Demo vector operations must never write to the API")

    monkeypatch.setattr(client, "_request", unexpected_request)
    client.vector_upsert("demo", [
        {"id": "other", "values": [0.0, 1.0], "metadata": {"text": "other"}},
        {"id": "match", "values": [1.0, 0.0], "metadata": {"text": "leak"}},
    ])
    matches = client.vector_query("demo", [1.0, 0.0], top_k=1)["data"]["matches"]
    assert matches == [{"id": "match", "score": 1.0, "metadata": {"text": "leak"}}]
    assert "metadata" not in client.vector_query("demo", [1.0, 0.0], include_metadata=False)["data"]["matches"][0]
    assert DemoClient().vector_query("demo", [1.0, 0.0])["data"]["matches"] == []
