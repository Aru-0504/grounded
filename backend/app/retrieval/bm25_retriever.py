"""
Lexical retrieval using BM25 (rank_bm25).
Unlike Qdrant, BM25 has no persistent server here -- the index is
built in-memory from the chunk store. Fine for a project of this
scale; swap for Elasticsearch/OpenSearch BM25 if you outgrow it.
"""
from rank_bm25 import BM25Okapi

from app.core.models import Chunk, ScoredChunk
from app.storage.chunk_store import get_all_chunks
from app.config import settings

_bm25_index: BM25Okapi | None = None
_bm25_chunks: list[Chunk] = []


def _tokenize(text: str) -> list[str]:
    return text.lower().split()


def build_bm25_index() -> None:
    """Call this after ingestion (or on startup) to (re)build the index."""
    global _bm25_index, _bm25_chunks
    _bm25_chunks = get_all_chunks()
    tokenized_corpus = [_tokenize(c.text) for c in _bm25_chunks]
    _bm25_index = BM25Okapi(tokenized_corpus) if tokenized_corpus else None


def bm25_search(query: str, top_k: int | None = None) -> list[ScoredChunk]:
    top_k = top_k or settings.bm25_top_k
    if _bm25_index is None:
        build_bm25_index()
    if _bm25_index is None or not _bm25_chunks:
        return []

    scores = _bm25_index.get_scores(_tokenize(query))
    ranked_indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)

    scored: list[ScoredChunk] = []
    for i in ranked_indices[:top_k]:
        if scores[i] <= 0:
            continue
        scored.append(
            ScoredChunk(chunk=_bm25_chunks[i], score=float(scores[i]), source="bm25")
        )
    return scored
