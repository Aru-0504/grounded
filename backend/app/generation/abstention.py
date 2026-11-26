"""
Answerability gate: decides whether the retrieved context is actually
sufficient before we even ask the LLM to answer.

This is a simple heuristic to start with (score threshold on the
top reranked chunk); the eval phase is where you'd measure whether a
smarter classifier improves abstention accuracy.
"""
from app.config import settings
from app.core.logging import get_logger
from app.core.models import ScoredChunk

logger = get_logger(__name__)


def is_answerable(chunks: list[ScoredChunk]) -> bool:
    if not chunks:
        logger.info("Abstaining: No candidate chunks retrieved.")
        return False
    
    top_score = chunks[0].score
    threshold = settings.abstention_threshold
    logger.info(f"Top reranker score: {top_score:.4f} (threshold: {threshold:.4f})")
    
    if top_score < threshold:
        logger.info(f"Abstaining: Top score {top_score:.4f} is below threshold {threshold:.4f}.")
        return False
        
    return True


ABSTENTION_MESSAGE = (
    "I couldn't find sufficient evidence in the company's documentation "
    "to answer this question."
)
