import json

import httpx
import pytest

from service.infrai_client import InfraiClient, InfraiError


class DummyResponse:
    def __init__(self, status_code: int, payload: dict, headers: dict | None = None):
        self.status_code = status_code
        self._payload = payload
        self.headers = headers or {}

    def json(self):
        return self._payload

    def raise_for_status(self):
        raise httpx.HTTPStatusError("error", request=httpx.Request("POST", "https://api.infrai.cc"), response=httpx.Response(self.status_code))


def test_infrai_client_reads_envelope_before_status(monkeypatch: pytest.MonkeyPatch) -> None:
    client = InfraiClient(api_key="test-key")

    def fake_request(method: str, url: str, headers: dict, json: dict):
        assert method == "POST"
        assert url.endswith("/v1/vector/query")
        return DummyResponse(
            400,
            {
                "ok": False,
                "error": {"code": "INVALID_ARGUMENT", "message": "bad input"},
                "data": None,
                "metadata": {},
            },
        )

    monkeypatch.setattr(client._client, "request", fake_request)

    with pytest.raises(InfraiError) as exc:
        client.vector_query(collection="property-files", embedding=[0.1, 0.2])

    assert exc.value.code == "INVALID_ARGUMENT"
    assert exc.value.status_code == 400
