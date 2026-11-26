"""
Cross-encoder reranking.

Bi-encoder (used for dense retrieval): query and document are
embedded SEPARATELY, then compared by cosine similarity -- fast,
scalable, but less precise.

Cross-encoder (used here): [query, document] are fed into the model
TOGETHER, which lets it attend across both and produce a much more
accurate relevance score -- but it's too slow to run over the whole
corpus, which is why it only reranks the fused top_k candidates.
"""
from functools import lru_cache

from sentence_transformers import CrossEncoder

from app.config import settings
from app.core.cache import get_embedding_cache_key, get_from_cache, set_cache
from app.core.logging import get_logger
from app.core.models import ScoredChunk

logger = get_logger(__name__)


@lru_cache(maxsize=1)
def _get_reranker() -> CrossEncoder:
    return CrossEncoder(settings.reranker_model)


def rerank(query: str, candidates: list[ScoredChunk], top_k: int | None = None) -> list[ScoredChunk]:
    top_k = top_k or settings.rerank_top_k
    if not candidates:
        return []

    model = _get_reranker()
    
    # Check cache for each query-document pair
    pairs = [(query, c.chunk.text) for c in candidates]
    scores = [None] * len(pairs)
    pairs_to_rerank = []
    indices_to_rerank = []
    
    for i, (q, doc_text) in enumerate(pairs):
        cache_key = f"rerank_{get_embedding_cache_key(f'{q}|||{doc_text}', settings.reranker_model)}"
        cached = get_from_cache(cache_key)
        
        if cached is not None:
            scores[i] = float(cached)
        else:
            pairs_to_rerank.append((q, doc_text))
            indices_to_rerank.append(i)
    
    # Rerank uncached pairs
    if pairs_to_rerank:
        new_scores = model.predict(pairs_to_rerank)
        
        # Cache the new scores
        for (q, doc_text), score in zip(pairs_to_rerank, new_scores):
            cache_key = f"rerank_{get_embedding_cache_key(f'{q}|||{doc_text}', settings.reranker_model)}"
            set_cache(cache_key, float(score))
        
        # Place new scores in the correct positions
        for idx, score in zip(indices_to_rerank, new_scores):
            scores[idx] = float(score)
    
    reranked = [
        ScoredChunk(chunk=c.chunk, score=score, source="reranked")
        for c, score in zip(candidates, scores)
    ]
    reranked.sort(key=lambda sc: sc.score, reverse=True)
    return reranked[:top_k]
