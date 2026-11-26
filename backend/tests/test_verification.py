from app.core.models import Chunk, ScoredChunk
from app.verification.claim_extractor import extract_claims
from app.verification.citation_verifier import verify_claims


def test_extract_claims_finds_citation_markers():
    answer = "Employees get 26 weeks of leave. [1] They can also work remotely. [2]"
    claims = extract_claims(answer)
    assert len(claims) == 2
    assert claims[0].cited_chunk_ids == ["1"]
    assert claims[1].cited_chunk_ids == ["2"]


def test_verify_claims_flags_unsupported_citation():
    chunk = Chunk(chunk_id="c1", text="Employees receive 26 weeks of leave.", document="leave.pdf")
    numbered = [ScoredChunk(chunk=chunk, score=1.0, source="reranked")]

    claims = extract_claims("Employees receive 30 weeks of leave. [1]")
    citations = verify_claims(claims, numbered)

    assert len(citations) == 1
    # "30 weeks" vs "26 weeks" -- overlap check should NOT confidently verify this
    assert citations[0].verified is not True
