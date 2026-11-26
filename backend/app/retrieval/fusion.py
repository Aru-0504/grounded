"""
Reciprocal Rank Fusion (RRF), implemented from scratch (not via a
library) so it's easy to reason about and explain in an interview.

RRF(d) = sum over retrievers r of  1 / (k + rank_r(d))

where rank_r(d) is the 1-indexed rank of chunk d in retriever r's
result list, and k is a smoothing constant (commonly 60) that
prevents any single top-ranked result from dominating the score.
"""
from app.core.models import ScoredChunk
from app.config import settings


def reciprocal_rank_fusion(
    result_lists: list[list[ScoredChunk]],
    k: int | None = None,
    top_k: int | None = None,
) -> list[ScoredChunk]:
    """
    result_lists: e.g. [dense_results, bm25_results], each already
    sorted best-first by their own retriever's score.
    """
    k = k if k is not None else settings.rrf_k
    top_k = top_k or settings.fusion_top_k

    rrf_scores: dict[str, float] = {}
    chunk_lookup: dict[str, ScoredChunk] = {}

    for results in result_lists:
        for rank, scored_chunk in enumerate(results, start=1):
            chunk_id = scored_chunk.chunk.chunk_id
            rrf_scores[chunk_id] = rrf_scores.get(chunk_id, 0.0) + 1.0 / (k + rank)
            # Keep one representative ScoredChunk per chunk_id for its Chunk object.
            if chunk_id not in chunk_lookup:
                chunk_lookup[chunk_id] = scored_chunk

    fused = [
        ScoredChunk(chunk=chunk_lookup[cid].chunk, score=score, source="fused")
        for cid, score in rrf_scores.items()
    ]
    fused.sort(key=lambda sc: sc.score, reverse=True)
    return fused[:top_k]
