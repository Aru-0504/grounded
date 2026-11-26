"""
Retrieval tests that don't require a live Qdrant instance -- they
test the pure-Python pieces (BM25 tokenization, RRF is covered
separately in test_fusion.py). Dense retrieval integration tests
belong in a separate suite run against a real/dockerized Qdrant.
"""
from app.retrieval.bm25_retriever import _tokenize


def test_tokenize_lowercases_and_splits():
    tokens = _tokenize("Parental Leave Policy 2026")
    assert tokens == ["parental", "leave", "policy", "2026"]
