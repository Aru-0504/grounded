"""
Strategy B: token-based chunking using tiktoken.
Fixed-character chunking can split mid-word/mid-sentence unevenly
across languages/tokenizers; token-based chunking sizes chunks the
way the embedding model and LLM actually "see" text.
"""
import tiktoken

from app.core.models import Chunk

_encoding = tiktoken.get_encoding("cl100k_base")


def chunk_by_tokens(
    text: str,
    document: str,
    max_tokens: int = 500,
    overlap_tokens: int = 50,
    page: int | None = None,
) -> list[Chunk]:
    tokens = _encoding.encode(text)
    chunks: list[Chunk] = []
    start = 0
    idx = 0
    n = len(tokens)

    while start < n:
        end = min(start + max_tokens, n)
        piece_tokens = tokens[start:end]
        piece = _encoding.decode(piece_tokens).strip()
        if piece:
            chunk_id = f"{document}_tok_{idx:03d}"
            chunks.append(
                Chunk(chunk_id=chunk_id, text=piece, document=document, page=page)
            )
            idx += 1
        if end == n:
            break
        start = end - overlap_tokens

    return chunks
