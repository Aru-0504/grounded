from app.core.models import Chunk, ScoredChunk
from app.retrieval.fusion import reciprocal_rank_fusion


def _sc(chunk_id: str, score: float, source: str) -> ScoredChunk:
    return ScoredChunk(
        chunk=Chunk(chunk_id=chunk_id, text="x", document="doc.pdf"),
        score=score,
        source=source,
    )


def test_rrf_combines_rankings():
    dense = [_sc("A", 0.92, "dense"), _sc("B", 0.87, "dense"), _sc("C", 0.83, "dense")]
    bm25 = [_sc("B", 14.3, "bm25"), _sc("D", 11.7, "bm25"), _sc("A", 9.8, "bm25")]

    fused = reciprocal_rank_fusion([dense, bm25], k=60, top_k=10)
    fused_ids = [sc.chunk.chunk_id for sc in fused]

    # B appears near the top of both lists, so it should rank first.
    assert fused_ids[0] == "B"
    assert set(fused_ids) == {"A", "B", "C", "D"}


def test_rrf_top_k_truncates():
    dense = [_sc(str(i), 1.0 - i * 0.01, "dense") for i in range(10)]
    fused = reciprocal_rank_fusion([dense], top_k=3)
    assert len(fused) == 3
