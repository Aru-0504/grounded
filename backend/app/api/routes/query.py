"""
The core /query endpoint: retrieval -> fusion -> rerank -> generation
-> verification, wired together exactly as in the architecture doc.
"""
import json

from fastapi import APIRouter, Security
from fastapi.responses import StreamingResponse

from app.api.schemas import (
    CitationResponse,
    QueryRequest,
    QueryResponse,
    RetrievalDebug,
)
from app.config import settings
from app.core.logging import get_logger
from app.generation.abstention import ABSTENTION_MESSAGE, is_answerable
from app.generation.llm_client import generate_answer, generate_answer_stream
from app.retrieval.bm25_retriever import bm25_search
from app.retrieval.dense_retriever import dense_search
from app.retrieval.fusion import reciprocal_rank_fusion
from app.retrieval.reranker import rerank
from app.verification.citation_verifier import verify_claims
from app.verification.llm_verifier import verify_claims_with_llm
from app.verification.claim_extractor import extract_claims
from app.verification.llm_claim_extractor import extract_claims_with_llm
from app.core.auth import verify_api_key

router = APIRouter()
logger = get_logger(__name__)


@router.post("/query", response_model=QueryResponse)
async def query(request: QueryRequest, api_key: str = Security(verify_api_key)) -> QueryResponse:
    question = request.question

    dense_results = dense_search(question, top_k=settings.dense_top_k)
    bm25_results = bm25_search(question, top_k=settings.bm25_top_k)

    fused = reciprocal_rank_fusion(
        [dense_results, bm25_results], top_k=settings.fusion_top_k
    )
    reranked = rerank(question, fused, top_k=settings.rerank_top_k)

    debug = RetrievalDebug(
        dense=[c.chunk.chunk_id for c in dense_results],
        bm25=[c.chunk.chunk_id for c in bm25_results],
        fused=[c.chunk.chunk_id for c in fused],
        reranked=[c.chunk.chunk_id for c in reranked],
    )

    if not is_answerable(reranked):
        return QueryResponse(
            answer=ABSTENTION_MESSAGE,
            citations=[],
            abstained=True,
            retrieval=debug,
        )

    answer = generate_answer(question, reranked)
    
    # Use LLM claim extraction if configured, otherwise use naive sentence splitting
    if settings.use_llm_claim_extraction:
        claims = extract_claims_with_llm(answer)
    else:
        claims = extract_claims(answer)
    
    # Use LLM verification if configured, otherwise use lexical overlap
    if settings.use_llm_verification:
        citations = verify_claims_with_llm(claims, reranked)
    else:
        citations = verify_claims(claims, reranked)

    return QueryResponse(
        answer=answer,
        citations=[
            CitationResponse(
                document=c.document,
                page=c.page,
                section=c.section,
                verified=c.verified,
                verification_reason=c.verification_reason,
            )
            for c in citations
        ],
        abstained=False,
        retrieval=debug,
    )


@router.post("/query/stream")
async def query_stream(request: QueryRequest, api_key: str = Security(verify_api_key)):
    """
    Streaming endpoint using Server-Sent Events (SSE).
    Streams the answer text as it's generated, then sends citations in a final event.
    """
    question = request.question

    dense_results = dense_search(question, top_k=settings.dense_top_k)
    bm25_results = bm25_search(question, top_k=settings.bm25_top_k)

    fused = reciprocal_rank_fusion(
        [dense_results, bm25_results], top_k=settings.fusion_top_k
    )
    reranked = rerank(question, fused, top_k=settings.rerank_top_k)

    debug = RetrievalDebug(
        dense=[c.chunk.chunk_id for c in dense_results],
        bm25=[c.chunk.chunk_id for c in bm25_results],
        fused=[c.chunk.chunk_id for c in fused],
        reranked=[c.chunk.chunk_id for c in reranked],
    )

    if not is_answerable(reranked):
        # Return abstention as a single event
        def event_generator():
            yield f"data: {ABSTENTION_MESSAGE}\n\n"
            yield "data: [DONE]\n\n"

        return StreamingResponse(event_generator(), media_type="text/event-stream")

    def stream_generator():
        """Generator that yields SSE events."""
        full_answer = ""
        for chunk in generate_answer_stream(question, reranked):
            full_answer += chunk
            yield f"data: {chunk}\n\n"
        
        # After streaming is complete, extract claims and verify citations
        # Use LLM claim extraction if configured, otherwise use naive sentence splitting
        if settings.use_llm_claim_extraction:
            claims = extract_claims_with_llm(full_answer)
        else:
            claims = extract_claims(full_answer)
        
        # Use LLM verification if configured, otherwise use lexical overlap
        if settings.use_llm_verification:
            citations = verify_claims_with_llm(claims, reranked)
        else:
            citations = verify_claims(claims, reranked)
        
        # Send final event with citations
        citation_data = [
            {
                "document": c.document,
                "page": c.page,
                "section": c.section,
                "verified": c.verified,
                "verification_reason": c.verification_reason,
            }
            for c in citations
        ]
        yield f"data: [CITATIONS]{json.dumps(citation_data)}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(stream_generator(), media_type="text/event-stream")
