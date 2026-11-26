# Grounded

[![CI](https://github.com/Aru-0504/grounded/actions/workflows/ci.yml/badge.svg)](https://github.com/Aru-0504/grounded/actions/workflows/ci.yml)

A production-oriented RAG system for answering questions over private
company documentation, using hybrid retrieval (dense + BM25), reciprocal
rank fusion, cross-encoder reranking, grounded generation, and citation
verification.

## Architecture

```
Documents -> Ingestion (parse + chunk) -> Qdrant + BM25 index
Query -> Dense search + BM25 search -> RRF fusion -> Reranker
      -> Abstention check -> LLM (grounded generation) -> Citation verification
      -> Answer + verified citations
```

See the full design writeup for the reasoning behind each stage.

## Getting started

1. Copy `.env.example` to `.env` and fill in `ANTHROPIC_API_KEY`.
2. Start everything:
   ```bash
   docker compose up --build
   ```
3. Upload a document:
   ```bash
   curl -F "file=@company_docs/leave_policy.pdf" http://localhost:8000/documents/upload
   ```
4. Ask a question:
   ```bash
   curl -X POST http://localhost:8000/query \
     -H "Content-Type: application/json" \
     -d '{"question": "How many weeks of parental leave are available?"}'
   ```
5. Open the frontend at http://localhost:5173.

Uploads accept PDF, DOCX, and HTML files up to 25 MB by default. The
frontend's document library shows indexed chunk counts and lets you reindex
or remove uploaded documents. Set `MAX_UPLOAD_SIZE_MB` to change the limit.

## Production configuration

The default settings are for local development. Before deploying, set
`APP_ENV=production`, configure `CORS_ORIGINS` to the exact frontend origins
(comma-separated, without `*`), and set `ENABLE_AUTH=true` with one or more
strong API keys in `API_KEYS`. The API refuses to start in production if
authentication or an explicit CORS allowlist is missing. Keep `.env` private
and configure these values through your deployment platform's secret manager.

Generate a strong API key with:

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

## Running locally without Docker

```bash
cd backend
pip install -r requirements.txt
# start Qdrant separately, e.g.:
docker run -p 6333:6333 qdrant/qdrant:v1.11.3
uvicorn app.main:app --reload
```

```bash
cd frontend
npm install
npm run dev
```

## Running tests

```bash
cd backend
pytest
```

GitHub Actions runs the backend tests and frontend production build on pushes
and pull requests.

## Running the evaluation harness

Compares dense-only, BM25-only, hybrid, and hybrid+reranked retrieval
on answerable questions in `evaluation/datasets/qa_pairs.json`. It also
includes synthetic unanswerable examples, which should remain absent from
the indexed evaluation corpus:

```bash
cd backend
python -m evaluation.run_eval
```

To additionally measure abstention accuracy, citation correctness, and
citation completeness using the configured generator and verifier:

```bash
python -m evaluation.run_eval --generation
```

This generation pass requires the evaluation documents, configured API
credentials, and may incur LLM API costs. Add verified question/expected
document pairs as you index more documents; mark genuinely unanswerable
examples with `"expected_abstain": true`.

## Project layout

See `backend/app/` for the pipeline stages (ingestion, retrieval,
generation, verification, storage), `backend/evaluation/` for the
metrics and comparison harness, and `frontend/` for the React UI.

## What's stubbed vs. real here

This scaffold is fully wired end-to-end (real RRF math, real BM25,
real cross-encoder reranking, real Qdrant calls, real Anthropic calls),
but a few pieces are intentionally simple starting points to build on:

- **Abstention** uses a single score threshold on the top reranked
  chunk. Worth calibrating against your own eval set.

These are exactly the kind of things worth measuring and improving in
the evaluation phase (Stage 6 of the plan) rather than guessing at.

## New Features

### Streaming Responses
- Added `/query/stream` endpoint for real-time text generation
- Uses Server-Sent Events (SSE) to stream LLM output
- Frontend automatically falls back to non-streaming if needed
- Citations sent in final event after generation completes

### LLM-Based Verification (Optional)
- **Citation Verification**: LLM-as-judge for more accurate claim support verification
  - Enable with `USE_LLM_VERIFICATION=true` in `.env`
  - Slower but more accurate than lexical overlap
- **Claim Extraction**: LLM-based splitting for compound sentences
  - Enable with `USE_LLM_CLAIM_EXTRACTION=true` in `.env`
  - Better handles sentences with multiple factual claims

### Caching
- Disk-based caching for embeddings and reranker scores
- Reduces latency for repeated queries
- Enable with `ENABLE_EMBEDDING_CACHE=true` (default: enabled)
- Cache directory: `.cache` (configurable via `CACHE_DIR`)

### Batch Document Upload
- Frontend supports uploading multiple documents at once
- Sequential processing with progress tracking
- Shows success count and total chunks indexed
- Toggle between single and batch mode in UI

### Authentication (Optional)
- API key authentication for protected endpoints
- Enable with `ENABLE_AUTH=true` in `.env`
- Set valid keys via `API_KEYS=key1,key2,key3`
- Frontend API key settings component for key management
- Keys stored in browser localStorage
