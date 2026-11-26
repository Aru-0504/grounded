"""
LLM-based citation verification.
Uses the LLM as a judge to determine if a claim is supported by a cited chunk.
This is more accurate than lexical overlap but adds latency.
"""
from anthropic import Anthropic

from app.config import settings
from app.core.logging import get_logger
from app.core.models import Citation, ScoredChunk
from app.verification.claim_extractor import Claim

logger = get_logger(__name__)

_client: Anthropic | None = None


def _get_client() -> Anthropic:
    global _client
    if _client is None:
        _client = Anthropic(api_key=settings.anthropic_api_key)
    return _client


VERIFICATION_PROMPT = """You are a careful fact-checker. Your job is to determine whether a given claim is supported by a source text.

Claim: {claim}

Source text: {source}

Respond with one of the following:
- YES: if the source text clearly supports the claim
- NO: if the source text contradicts or does not support the claim
- UNCERTAIN: if the source text is ambiguous or partially relevant

Provide your response in the format: RESPONSE: [YES|NO|UNCERTAIN]
Reason: [brief explanation]
"""


def verify_claim_with_llm(claim: str, chunk_text: str) -> tuple[bool | None, str]:
    """
    Verify a single claim against a chunk using the LLM.
    Returns (verified, reason) where verified is True/False/None.
    """
    client = _get_client()
    
    prompt = VERIFICATION_PROMPT.format(claim=claim, source=chunk_text)
    
    try:
        response = client.messages.create(
            model=settings.anthropic_model,
            max_tokens=200,
            messages=[{"role": "user", "content": prompt}],
        )
        
        response_text = "".join(
            block.text for block in response.content if block.type == "text"
        )
        
        # Parse the response
        if "RESPONSE: YES" in response_text:
            return True, "LLM verified: claim is supported by source"
        elif "RESPONSE: NO" in response_text:
            return False, "LLM verified: claim is not supported by source"
        elif "RESPONSE: UNCERTAIN" in response_text:
            return None, "LLM verified: claim support is uncertain"
        else:
            # Fallback if response format is unexpected
            logger.warning(f"Unexpected LLM response format: {response_text}")
            return None, "LLM verification failed: unexpected response format"
            
    except Exception as e:
        logger.error(f"LLM verification failed: {e}")
        return None, f"LLM verification error: {str(e)}"


def verify_claims_with_llm(
    claims: list[Claim], numbered_chunks: list[ScoredChunk]
) -> list[Citation]:
    """
    Verify all claims using LLM-based verification.
    This is more accurate but slower than lexical overlap.
    """
    citations: list[Citation] = []
    
    for claim in claims:
        for marker in claim.cited_chunk_ids:
            idx = int(marker) - 1
            if idx < 0 or idx >= len(numbered_chunks):
                continue
            
            chunk = numbered_chunks[idx].chunk
            verified, reason = verify_claim_with_llm(claim.text, chunk.text)
            
            citations.append(
                Citation(
                    chunk_id=chunk.chunk_id,
                    document=chunk.document,
                    page=chunk.page,
                    section=chunk.section,
                    verified=verified,
                    verification_reason=reason,
                )
            )
    
    return citations
