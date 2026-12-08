from __future__ import annotations

from fastapi import FastAPI, HTTPException

from .infrai_client import InfraiError
from .models import (
    AnswerPropertyQuestionRequest,
    AnswerPropertyQuestionResponse,
    IngestPropertyDocumentRequest,
    IngestPropertyDocumentResponse,
)
from .search_pipeline import PropertyDocumentService

app = FastAPI(title="Property document search service")
service = PropertyDocumentService()


@app.post("/property-documents/ingest", response_model=IngestPropertyDocumentResponse)
def ingest_property_document(request: IngestPropertyDocumentRequest) -> IngestPropertyDocumentResponse:
    try:
        return service.ingest_document(request)
    except InfraiError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.payload)


@app.post("/property-documents/answer", response_model=AnswerPropertyQuestionResponse)
def answer_property_question(request: AnswerPropertyQuestionRequest) -> AnswerPropertyQuestionResponse:
    try:
        return service.answer_question(request)
    except InfraiError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.payload)
