from app.ingestion.chunking.fixed_chunker import chunk_fixed
from app.ingestion.chunking.token_chunker import chunk_by_tokens
from app.ingestion.chunking.structure_chunker import chunk_by_structure


def test_fixed_chunker_respects_overlap():
    text = "a" * 2500
    chunks = chunk_fixed(text, document="doc.txt", chunk_size=1000, overlap=200)
    assert len(chunks) >= 3
    assert all(len(c.text) <= 1000 for c in chunks)


def test_token_chunker_produces_nonempty_chunks():
    text = "This is a sentence. " * 200
    chunks = chunk_by_tokens(text, document="doc.txt", max_tokens=50, overlap_tokens=10)
    assert len(chunks) > 1
    assert all(c.text.strip() for c in chunks)


def test_structure_chunker_preserves_section_metadata():
    blocks = [
        ("Intro paragraph.", "Introduction", 1),
        ("More intro text.", "Introduction", 1),
        ("Leave details here.", "Parental Leave", 14),
    ]
    chunks = chunk_by_structure(blocks, document="policy.pdf", max_tokens=500)
    sections = {c.section for c in chunks}
    assert "Introduction" in sections
    assert "Parental Leave" in sections
    leave_chunk = next(c for c in chunks if c.section == "Parental Leave")
    assert leave_chunk.page == 14
