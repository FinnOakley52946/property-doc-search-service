from __future__ import annotations

import argparse
import base64
import json
import math
from pathlib import Path
from typing import Any

from service.infrai_client import InfraiClient
from service.models import AnswerPropertyQuestionRequest, IngestPropertyDocumentRequest
from service.search_pipeline import PropertyDocumentService


class DemoClient(InfraiClient):
    """Use live OCR and keep demo vectors in this process only."""

    def __init__(self) -> None:
        super().__init__()
        self.collections: dict[str, dict[str, dict[str, Any]]] = {}

    def vector_upsert(self, collection: str, vectors: list[dict[str, Any]]) -> dict[str, Any]:
        records = self.collections.setdefault(collection, {})
        records.update({vector["id"]: vector for vector in vectors})
        return {"ok": True, "data": {"upserted_count": len(vectors)}}

    def vector_query(
        self, collection: str, embedding: list[float], top_k: int = 5,
        include_metadata: bool = True,
    ) -> dict[str, Any]:
        matches = []
        for record in self.collections.get(collection, {}).values():
            values = record["values"]
            denominator = math.sqrt(sum(x * x for x in values) * sum(x * x for x in embedding))
            score = sum(x * y for x, y in zip(values, embedding, strict=True)) / denominator if denominator else 0.0
            match = {"id": record["id"], "score": score}
            if include_metadata:
                match["metadata"] = record["metadata"]
            matches.append(match)
        matches.sort(key=lambda match: match["score"], reverse=True)
        return {"ok": True, "data": {"matches": matches[:top_k]}}


def main() -> None:
    parser = argparse.ArgumentParser(description="Live OCR and embeddings with temporary, in-memory vector search.")
    parser.add_argument("pdf", type=Path, help="Path to a valid PDF maintenance form")
    args = parser.parse_args()
    try:
        pdf = args.pdf.read_bytes()
    except OSError as error:
        parser.error(str(error))
    if not pdf.startswith(b"%PDF-"):
        parser.error("Input must be a PDF file (missing %PDF- header).")

    service = PropertyDocumentService(infrai=DemoClient())
    ingest_request = IngestPropertyDocumentRequest(
        collection="property-files",
        document_id="demo-doc-1",
        document_type="maintenance_request",
        property_id="prop-22",
        tenant_id="tenant-8",
        pdf_base64=base64.b64encode(pdf).decode("ascii"),
    )
    ingest_response = service.ingest_document(ingest_request)
    print(json.dumps(ingest_response.model_dump(), indent=2))

    answer_request = AnswerPropertyQuestionRequest(
        collection="property-files",
        question="Is the leaking ceiling urgent, and what unit is it in?",
    )
    answer_response = service.answer_question(answer_request)
    print(json.dumps(answer_response.model_dump(), indent=2))


if __name__ == "__main__":
    main()
