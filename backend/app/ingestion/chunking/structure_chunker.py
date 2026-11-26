"""
Strategy C: structure-aware chunking.
Groups text by document structure (page + section/heading) before
splitting, so each chunk carries meaningful metadata -- this is the
strategy the config defaults to, since it's what makes citations
("Leave Policy, page 14, Parental Leave section") possible.
"""
from app.core.models import Chunk
from app.ingestion.chunking.token_chunker import _encoding


def chunk_by_structure(
    blocks: list[tuple[str, str | None, int | None]],
    document: str,
    max_tokens: int = 500,
    overlap_tokens: int = 50,
) -> list[Chunk]:
    """
    blocks: list of (text, section, page) tuples, e.g. produced by
    grouping parser output (pdf/docx/html) by heading and page.
    """
    chunks: list[Chunk] = []
    idx = 0

    # Group consecutive blocks that share the same (section, page)
    groups: list[tuple[str, str | None, int | None]] = []
    buf_text, buf_section, buf_page = "", None, None

    for text, section, page in blocks:
        if (section, page) != (buf_section, buf_page) and buf_text:
            groups.append((buf_text.strip(), buf_section, buf_page))
            buf_text = ""
        buf_text += text + "\n"
        buf_section, buf_page = section, page
    if buf_text.strip():
        groups.append((buf_text.strip(), buf_section, buf_page))

    # Now split each group by token budget, preserving its metadata
    for group_text, section, page in groups:
        tokens = _encoding.encode(group_text)
        start = 0
        n = len(tokens)
        while start < n:
            end = min(start + max_tokens, n)
            piece = _encoding.decode(tokens[start:end]).strip()
            if piece:
                chunk_id = f"{document}_struct_{idx:03d}"
                chunks.append(
                    Chunk(
                        chunk_id=chunk_id,
                        text=piece,
                        document=document,
                        page=page,
                        section=section,
                    )
                )
                idx += 1
            if end == n:
                break
            start = end - overlap_tokens

    return chunks
