"""
Dense (semantic) retrieval backed by Qdrant.
"""
from app.core.models import Chunk, ScoredChunk
from app.retrieval.embeddings import embed_query
from app.storage.qdrant_client import get_qdrant_client
from app.config import settings


def dense_search(query: str, top_k: int | None = None) -> list[ScoredChunk]:
    top_k = top_k or settings.dense_top_k
    client = get_qdrant_client()
    query_vector = embed_query(query)

    results = client.search(
        collection_name=settings.qdrant_collection,
        query_vector=query_vector.tolist(),
        limit=top_k,
    )

    scored: list[ScoredChunk] = []
    for hit in results:
        chunk = Chunk.from_payload(hit.payload)
        scored.append(ScoredChunk(chunk=chunk, score=hit.score, source="dense"))
    return scored
