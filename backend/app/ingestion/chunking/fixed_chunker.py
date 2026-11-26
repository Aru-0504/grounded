"""
Strategy A: fixed character-length chunking with overlap.
The simplest possible baseline -- useful mainly as a comparison point
in the evaluation phase against the smarter strategies below.
"""
from app.core.models import Chunk


def chunk_fixed(
    text: str,
    document: str,
    chunk_size: int = 1000,
    overlap: int = 200,
    page: int | None = None,
) -> list[Chunk]:
    chunks: list[Chunk] = []
    start = 0
    idx = 0
    n = len(text)

    while start < n:
        end = min(start + chunk_size, n)
        piece = text[start:end].strip()
        if piece:
            chunk_id = f"{document}_fixed_{idx:03d}"
            chunks.append(
                Chunk(chunk_id=chunk_id, text=piece, document=document, page=page)
            )
            idx += 1
        if end == n:
            break
        start = end - overlap  # step forward, keeping overlap

    return chunks
