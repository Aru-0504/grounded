"""
Verifies that each cited chunk actually supports its claim.

Starting implementation: a lightweight lexical/semantic overlap check.
This is the natural place to later plug in an LLM-as-judge call
("does this chunk support this claim: yes/no/uncertain") for higher
accuracy at the cost of latency -- a good ablation to include in your
evaluation section.
"""
import re

from app.core.models import Citation, ScoredChunk
from app.verification.claim_extractor import Claim


def _text_overlap_score(claim_text: str, chunk_text: str) -> float:
    claim_numbers = set(
        re.findall(r"\b\d+(?:\.\d+)?%?\b", re.sub(r"\[\d+\]", "", claim_text))
    )
    chunk_numbers = set(re.findall(r"\b\d+(?:\.\d+)?%?\b", chunk_text))
    if claim_numbers and chunk_numbers and claim_numbers.isdisjoint(chunk_numbers):
        return 0.0

    claim_words = set(w.lower() for w in claim_text.split() if len(w) > 3)
    chunk_words = set(w.lower() for w in chunk_text.split() if len(w) > 3)
    if not claim_words:
        return 0.0
    overlap = claim_words & chunk_words
    return len(overlap) / len(claim_words)


def verify_claims(
    claims: list[Claim], numbered_chunks: list[ScoredChunk]
) -> list[Citation]:
    """
    numbered_chunks: the same list passed to the LLM as context,
    where index i (0-based) corresponds to citation marker [i+1].
    """
    citations: list[Citation] = []

    for claim in claims:
        for marker in claim.cited_chunk_ids:
            idx = int(marker) - 1
            if idx < 0 or idx >= len(numbered_chunks):
                continue

            chunk = numbered_chunks[idx].chunk
            overlap = _text_overlap_score(claim.text, chunk.text)

            if overlap >= 0.4:
                verified, reason = True, "Sufficient lexical overlap with source"
            elif overlap >= 0.15:
                verified, reason = None, "Uncertain -- partial overlap only"
            else:
                verified, reason = False, "Claim conflicts with or is unsupported by cited source"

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
