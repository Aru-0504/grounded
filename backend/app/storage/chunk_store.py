"""
Chunk persistence + indexing into Qdrant.

Qdrant itself stores the vector + payload (see Chunk.to_payload), so
this module is mostly about (a) embedding + upserting chunks, and
(b) a way to pull "all chunks" back out for building the BM25 index,
since BM25 needs the full corpus in memory, not just a vector store.
"""
import uuid

from qdrant_client.http.models import FieldCondition, Filter, MatchValue, PointStruct

from app.core.logging import get_logger
from app.core.models import Chunk
from app.config import settings
from app.retrieval.embeddings import embed_texts
from app.storage.qdrant_client import ensure_collection, get_qdrant_client

logger = get_logger(__name__)


def index_chunks(chunks: list[Chunk]) -> None:
    """Embed and upsert a batch of chunks into Qdrant."""
    if not chunks:
        return

    ensure_collection()
    client = get_qdrant_client()

    vectors = embed_texts([c.text for c in chunks])

    points = [
        PointStruct(
            id=str(uuid.uuid5(uuid.NAMESPACE_DNS, chunk.chunk_id)),
            vector=vector.tolist(),
            payload=chunk.to_payload(),
        )
        for chunk, vector in zip(chunks, vectors)
    ]

    client.upsert(collection_name=settings.qdrant_collection, points=points)
    logger.info(f"Indexed {len(points)} chunks into Qdrant")


def get_all_chunks(limit: int = 10_000) -> list[Chunk]:
    """
    Scroll through Qdrant to reconstruct the full chunk corpus.
    Used to (re)build the in-memory BM25 index.
    """
    client = get_qdrant_client()
    ensure_collection()

    chunks: list[Chunk] = []
    next_offset = None
    while True:
        records, next_offset = client.scroll(
            collection_name=settings.qdrant_collection,
            limit=min(256, limit - len(chunks)),
            offset=next_offset,
            with_payload=True,
        )
        chunks.extend(Chunk.from_payload(r.payload) for r in records)
        if next_offset is None or len(chunks) >= limit:
            break
    return chunks


def get_document_chunk_counts() -> dict[str, int]:
    """Count indexed chunks per document without loading chunk text."""
    client = get_qdrant_client()
    ensure_collection()

    counts: dict[str, int] = {}
    next_offset = None
    while True:
        records, next_offset = client.scroll(
            collection_name=settings.qdrant_collection,
            limit=256,
            offset=next_offset,
            with_payload=["document"],
            with_vectors=False,
        )
        for record in records:
            document = (record.payload or {}).get("document")
            if isinstance(document, str):
                counts[document] = counts.get(document, 0) + 1
        if next_offset is None:
            break
    return counts


def delete_document_chunks(document: str) -> None:
    """Remove all indexed chunks belonging to a document."""
    client = get_qdrant_client()
    ensure_collection()
    client.delete(
        collection_name=settings.qdrant_collection,
        points_selector=Filter(
            must=[
                FieldCondition(
                    key="document",
                    match=MatchValue(value=document),
                )
            ]
        ),
        wait=True,
    )
