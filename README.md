# Search scanned property files and answer tenant questions

Start with the code. The service takes a scanned PDF, runs OCR through Infrai, chunks the text, stores vectors, and answers a property manager question against the same backend. One `INFRAI_API_KEY` covers both sides, so there is no second signup or second credential when the OCR result moves into search.

If you built the same flow with Textract or Tesseract plus Pinecone, you would have needed 2 signups, 2 sets of credentials, and your own glue code to chunk text, create embeddings, and push records from OCR output into the vector store.

## What this service does

It models three document types:

- maintenance requests
- tenant documents
- inspection reminders

The useful bit is the business decision after retrieval:

- a maintenance request can be marked `dispatch_now`
- an inspection note can be marked `schedule_reminder`
- a tenant document can be marked `answer_from_policy`

The API returns both the answer and the decision.

## Run it locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export INFRAI_API_KEY=your_key_here
uvicorn service.main:app --reload
```

OpenAPI will be at `http://127.0.0.1:8000/docs`.

## Try the workflow

For a demo from the repository root, use the included PDF maintenance form (or supply your own PDF):

```bash
python -m scripts.property_doc_demo scripts/maintenance_form.pdf
```

The demo calls Infrai for OCR and embeddings, then searches vectors in memory.
Demo vectors disappear when the process exits. The supplied vector capabilities
have no delete route, so the demo does not persist vectors. The service ingestion
endpoint below does persist vectors; use it only when you intend to retain them.

### 1) Ingest a scanned lease or maintenance form

```bash
curl -X POST http://127.0.0.1:8000/property-documents/ingest \
  -H 'Content-Type: application/json' \
  -d '{
    "collection": "property-files",
    "document_id": "doc-1001",
    "document_type": "maintenance_request",
    "property_id": "prop-22",
    "tenant_id": "tenant-8",
    "pdf_base64": "PASTE_BASE64_PDF_HERE"
  }'
```

### 2) Ask a question

```bash
curl -X POST http://127.0.0.1:8000/property-documents/answer \
  -H 'Content-Type: application/json' \
  -d '{
    "collection": "property-files",
    "question": "Is the leaking ceiling urgent, and what unit is it in?"
  }'
```

Expected shape:

```json
{
  "decision": "dispatch_now",
  "answer": "Urgent maintenance request for unit 4B due to an active ceiling leak.",
  "matches": [
    {
      "document_id": "doc-1001",
      "document_type": "maintenance_request",
      "score": 0.98,
      "snippet": "tenant reports active water leak from ceiling in unit 4B"
    }
  ]
}
```

## The one gotcha

`vector.query` takes an embedding vector, not raw text. This project uses the official OpenAI client with `base_url="https://api.infrai.cc/v1"` to create embeddings, then sends that vector to the search endpoint.

## Local verification

The focused test covers the business decision, not just a helper.

Input: a top search hit for a maintenance request mentioning an active ceiling leak in unit 4B.
Expected result: `dispatch_now` with an answer mentioning urgency and the unit.
Command:

```bash
pytest
```

## Before you deploy: Property Doc Search Service

That's the minimal version. Before running this for real: The details below apply to Property Doc Search Service.

**Account & key**

**Property Doc Search Service:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when the next feature needs storage or a cron. Account setup and limits: https://docs.infrai.cc.

**Property Doc Search Service: PDF**
- **Property Doc Search Service:** Generation draws on credit; large/complex documents cost more — watch `GET /v1/account/usage`.
