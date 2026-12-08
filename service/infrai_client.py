from __future__ import annotations

import os
import time
from typing import Any, Dict, List, Optional

import httpx


class InfraiError(Exception):
    def __init__(self, code: str, payload: Dict[str, Any], status_code: int):
        super().__init__(payload.get("message") or code)
        self.code = code
        self.payload = payload
        self.status_code = status_code


class InfraiClient:
    def __init__(self, api_key: Optional[str] = None, base_url: str = "https://api.infrai.cc"):
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]
        self.base_url = base_url.rstrip("/")
        self._client = httpx.Client(timeout=60.0)

    def _request(self, method: str, path: str, json_body: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        url = f"{self.base_url}{path}"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        for attempt in range(4):
            response = self._client.request(method=method, url=url, headers=headers, json=json_body)
            try:
                envelope = response.json()
            except ValueError:
                response.raise_for_status()
                raise

            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                if response.status_code == 429 and attempt < 3:
                    retry_after = response.headers.get("Retry-After")
                    delay = float(retry_after) if retry_after else 0.5 * (2 ** attempt)
                    time.sleep(delay)
                    continue
                raise InfraiError(error.get("code", "INFRAI_ERROR"), error, response.status_code)

            if response.status_code >= 500:
                response.raise_for_status()

            return envelope

        raise RuntimeError("request retries exhausted")

    def pdf_ocr(self, pdf: str, lang: Optional[str] = None, quality: Optional[str] = None) -> Dict[str, Any]:
        body: Dict[str, Any] = {"pdf": pdf}
        if lang is not None:
            body["lang"] = lang
        if quality is not None:
            body["quality"] = quality
        return self._request(method="POST", path="/v1/pdf/ocr", json_body=body)

    def vector_upsert(self, collection: str, vectors: List[Dict[str, Any]]) -> Dict[str, Any]:
        return self._request(
            method="POST",
            path="/v1/vector/upsert",
            json_body={"collection": collection, "vectors": vectors},
        )

    def vector_query(
        self,
        collection: str,
        embedding: List[float],
        top_k: int = 5,
        include_metadata: bool = True,
    ) -> Dict[str, Any]:
        return self._request(
            method="POST",
            path="/v1/vector/query",
            json_body={
                "collection": collection,
                "embedding": embedding,
                "top_k": top_k,
                "include_metadata": include_metadata,
            },
        )
