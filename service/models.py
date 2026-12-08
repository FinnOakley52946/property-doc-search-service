from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class DocumentType(str, Enum):
    maintenance_request = "maintenance_request"
    tenant_document = "tenant_document"
    inspection_reminder = "inspection_reminder"


class IngestPropertyDocumentRequest(BaseModel):
    collection: str = Field(..., min_length=1)
    document_id: str = Field(..., min_length=1)
    document_type: DocumentType
    property_id: str = Field(..., min_length=1)
    tenant_id: Optional[str] = None
    pdf_base64: str = Field(..., min_length=1)


class IngestPropertyDocumentResponse(BaseModel):
    document_id: str
    document_type: DocumentType
    chunk_count: int
    status: str


class AnswerPropertyQuestionRequest(BaseModel):
    collection: str = Field(..., min_length=1)
    question: str = Field(..., min_length=3)


class SearchMatch(BaseModel):
    document_id: str
    document_type: DocumentType
    score: float
    snippet: str


class AnswerDecision(str, Enum):
    dispatch_now = "dispatch_now"
    schedule_reminder = "schedule_reminder"
    answer_from_policy = "answer_from_policy"
    review_manually = "review_manually"


class AnswerPropertyQuestionResponse(BaseModel):
    decision: AnswerDecision
    answer: str
    matches: List[SearchMatch]


class VectorRecord(BaseModel):
    id: str
    values: List[float]
    metadata: Dict[str, Any]
