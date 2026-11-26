"""
LLM-based claim extraction.
Uses the LLM to split compound sentences into individual factual claims,
each with their own citation markers. This is more accurate than naive
sentence splitting for complex answers.
"""
from anthropic import Anthropic

from app.config import settings
from app.core.logging import get_logger
from app.core.models import Claim

logger = get_logger(__name__)

_client: Anthropic | None = None


def _get_client() -> Anthropic:
    global _client
    if _client is None:
        _client = Anthropic(api_key=settings.anthropic_api_key)
    return _client


CLAIM_EXTRACTION_PROMPT = """You are a careful text analyzer. Your job is to split a given answer into individual factual claims, preserving citation markers.

Answer: {answer}

Instructions:
1. Split the answer into individual factual claims. A claim is a statement that can be verified as true or false.
2. If a sentence contains multiple distinct facts, split it into separate claims.
3. Preserve all citation markers (e.g., [1], [2]) in their original positions within each claim.
4. Return each claim on a separate line.
5. If a claim has no citation markers, include it anyway with an empty citation list.

Return your response in the following format:
CLAIM: <claim text>
CITATIONS: <comma-separated citation numbers or "none">

Example:
CLAIM: Employees are eligible for 26 weeks of parental leave [1].
CITATIONS: 1

CLAIM: The leave must be taken within the first year of the child's life [2].
CITATIONS: 2
"""


def extract_claims_with_llm(answer: str) -> list[Claim]:
    """
    Extract claims from an answer using LLM-based splitting.
    This handles compound sentences better than naive sentence splitting.
    """
    client = _get_client()
    
    prompt = CLAIM_EXTRACTION_PROMPT.format(answer=answer)
    
    try:
        response = client.messages.create(
            model=settings.anthropic_model,
            max_tokens=1000,
            messages=[{"role": "user", "content": prompt}],
        )
        
        response_text = "".join(
            block.text for block in response.content if block.type == "text"
        )
        
        # Parse the response
        claims: list[Claim] = []
        lines = response_text.strip().split("\n")
        
        current_claim = None
        for line in lines:
            line = line.strip()
            if line.startswith("CLAIM:"):
                if current_claim is not None:
                    claims.append(current_claim)
                current_claim = Claim(text=line[6:].strip(), cited_chunk_ids=[])
            elif line.startswith("CITATIONS:") and current_claim is not None:
                citations_str = line[10:].strip().lower()
                if citations_str != "none":
                    # Extract citation numbers
                    import re
                    citation_numbers = re.findall(r"\d+", citations_str)
                    current_claim.cited_chunk_ids = citation_numbers
                claims.append(current_claim)
                current_claim = None
        
        # Add the last claim if there is one
        if current_claim is not None:
            claims.append(current_claim)
        
        # Fallback: if parsing failed, use the original answer as a single claim
        if not claims:
            logger.warning("LLM claim extraction parsing failed, using fallback")
            import re
            citation_numbers = re.findall(r"\[(\d+)\]", answer)
            return [Claim(text=answer, cited_chunk_ids=citation_numbers)]
        
        return claims
        
    except Exception as e:
        logger.error(f"LLM claim extraction failed: {e}")
        # Fallback to simple extraction
        import re
        citation_numbers = re.findall(r"\[(\d+)\]", answer)
        return [Claim(text=answer, cited_chunk_ids=citation_numbers)]
