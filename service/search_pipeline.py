from __future__ import annotations

import hashlib
import os
from typing import Any, Dict, List

from openai import OpenAI

from .infrai_client import InfraiClient
from .models import (
    AnswerDecision,
    AnswerPropertyQuestionRequest,
    AnswerPropertyQuestionResponse,
    IngestPropertyDocumentRequest,
    IngestPropertyDocumentResponse,
    SearchMatch,
)


class PropertyDocumentService:
    def __init__(self, infrai: InfraiClient | None = None, embedding_model: str = "text-embedding-3-small"):
        self.infrai = infrai or InfraiClient()
        self.embedding_model = embedding_model
        self.openai = OpenAI(api_key=os.environ["INFRAI_API_KEY"], base_url="https://api.infrai.cc/v1")

    def ingest_document(self, request: IngestPropertyDocumentRequest) -> IngestPropertyDocumentResponse:
        ocr_env = self.infrai.pdf_ocr(pdf=request.pdf_base64)
        text = self._extract_text(ocr_env.get("data"))
        chunks = self._chunk_text(text)
        vectors = []

        for index, chunk in enumerate(chunks):
            embedding = self._embed(chunk)
            stable_id = self._stable_chunk_id(request.document_id, index, chunk)
            vectors.append(
                {
                    "id": stable_id,
                    "values": embedding,
                    "metadata": {
                        "document_id": request.document_id,
                        "document_type": request.document_type.value,
                        "property_id": request.property_id,
                        "tenant_id": request.tenant_id or "",
                        "chunk_text": chunk,
                    },
                }
            )

        self.infrai.vector_upsert(collection=request.collection, vectors=vectors)
        return IngestPropertyDocumentResponse(
            document_id=request.document_id,
            document_type=request.document_type,
            chunk_count=len(vectors),
            status="indexed",
        )

    def answer_question(self, request: AnswerPropertyQuestionRequest) -> AnswerPropertyQuestionResponse:
        query_embedding = self._embed(request.question)
        query_env = self.infrai.vector_query(
            collection=request.collection,
            embedding=query_embedding,
            top_k=3,
            include_metadata=True,
        )
        matches = self._to_matches(query_env.get("data"))
        decision, answer = decide_property_action(request.question, matches)
        return AnswerPropertyQuestionResponse(decision=decision, answer=answer, matches=matches)

    def _embed(self, text: str) -> List[float]:
        response = self.openai.embeddings.create(model=self.embedding_model, input=text)
        return list(response.data[0].embedding)

    @staticmethod
    def _extract_text(data: Any) -> str:
        if isinstance(data, dict):
            for key in ("text", "content", "markdown"):
                value = data.get(key)
                if isinstance(value, str) and value.strip():
                    return value
        if isinstance(data, list):
            parts = [part for part in data if isinstance(part, str)]
            if parts:
                return "\n".join(parts)
        return str(data or "")

    @staticmethod
    def _chunk_text(text: str, chunk_size: int = 500) -> List[str]:
        normalized = " ".join(text.split())
        if not normalized:
            return [""]
        return [normalized[i:i + chunk_size] for i in range(0, len(normalized), chunk_size)]

    @staticmethod
    def _stable_chunk_id(document_id: str, index: int, chunk: str) -> str:
        digest = hashlib.sha256(f"{document_id}:{index}:{chunk}".encode("utf-8")).hexdigest()[:16]
        return f"{document_id}-chunk-{index}-{digest}"

    @staticmethod
    def _to_matches(data: Any) -> List[SearchMatch]:
        if isinstance(data, dict):
            raw_matches = data.get("matches") or data.get("results") or []
        elif isinstance(data, list):
            raw_matches = data
        else:
            raw_matches = []

        matches: List[SearchMatch] = []
        for item in raw_matches:
            metadata: Dict[str, Any] = item.get("metadata") or {}
            matches.append(
                SearchMatch(
                    document_id=str(metadata.get("document_id", "unknown")),
                    document_type=metadata.get("document_type", "tenant_document"),
                    score=float(item.get("score", 0.0)),
                    snippet=str(metadata.get("chunk_text", ""))[:220],
                )
            )
        return matches


def decide_property_action(question: str, matches: List[SearchMatch]) -> tuple[AnswerDecision, str]:
    if not matches:
        return AnswerDecision.review_manually, "No matching property document was found. Review manually."

    top = matches[0]
    snippet = top.snippet.lower()
    question_text = question.lower()

    if top.document_type.value == "maintenance_request":
        if any(word in snippet for word in ["leak", "flood", "smoke", "no heat", "sparking", "urgent"]):
            unit = _extract_unit(top.snippet)
            unit_text = f" for {unit}" if unit else ""
            return (
                AnswerDecision.dispatch_now,
                f"Urgent maintenance request{unit_text} due to an active issue.",
            )
        return AnswerDecision.review_manually, "Maintenance request found, but it should be reviewed before dispatch."

    if top.document_type.value == "inspection_reminder":
        return (
            AnswerDecision.schedule_reminder,
            "Inspection record found. Schedule the reminder and notify the tenant.",
        )

    if top.document_type.value == "tenant_document":
        if "pet" in question_text and "pet" in snippet:
            return AnswerDecision.answer_from_policy, "The tenant document includes the pet policy in the indexed text."
        return AnswerDecision.answer_from_policy, "Answer from the tenant document that matched the question."

    return AnswerDecision.review_manually, "A matching document was found, but it needs manual review."


def _extract_unit(text: str) -> str:
    lowered = text.lower()
    marker = "unit "
    idx = lowered.find(marker)
    if idx == -1:
        return ""
    remainder = text[idx + len(marker):].strip()
    return remainder.split()[0] if remainder else ""
