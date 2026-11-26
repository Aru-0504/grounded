from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from app.api.routes import documents, query
from app.config import settings
from app.core.models import Chunk, ScoredChunk
from app.main import app


@pytest.fixture
def api_client(tmp_path, monkeypatch):
    monkeypatch.setattr(documents, "UPLOAD_DIR", tmp_path)
    monkeypatch.setattr(settings, "enable_auth", False)
    monkeypatch.setattr(settings, "max_upload_size_mb", 25)
    monkeypatch.setattr(
        documents,
        "ingest_document",
        lambda path: [
            Chunk(
                chunk_id="policy-0",
                text="Employees can request leave.",
                document="policy.pdf",
            )
        ],
    )
    monkeypatch.setattr(documents, "index_chunks", Mock())
    monkeypatch.setattr(documents, "delete_document_chunks", Mock())
    monkeypatch.setattr(documents, "build_bm25_index", Mock())
    monkeypatch.setattr(
        documents,
        "get_document_chunk_counts",
        lambda: {"policy.pdf": 1},
    )
    with TestClient(app) as client:
        yield client


def test_upload_library_reindex_and_delete(api_client, tmp_path):
    upload = api_client.post(
        "/documents/upload",
        files={"file": ("policy.pdf", b"%PDF-1.7\ncontent", "application/pdf")},
    )

    assert upload.status_code == 200
    assert upload.json() == {"document": "policy.pdf", "chunks_indexed": 1}
    assert (tmp_path / "policy.pdf").exists()

    listing = api_client.get("/documents")
    assert listing.status_code == 200
    assert listing.json() == [
        {
            "document": "policy.pdf",
            "chunks_indexed": 1,
            "size_bytes": len(b"%PDF-1.7\ncontent"),
            "indexed": True,
        }
    ]

    reindex = api_client.post("/documents/index/policy.pdf")
    assert reindex.status_code == 200
    documents.delete_document_chunks.assert_called_with("policy.pdf")

    deletion = api_client.delete("/documents/policy.pdf")
    assert deletion.status_code == 204
    assert not (tmp_path / "policy.pdf").exists()
    documents.build_bm25_index.assert_called()


@pytest.mark.parametrize(
    ("filename", "content", "expected_status"),
    [
        ("../outside.pdf", b"%PDF-1.7", 400),
        ("CON .pdf", b"%PDF-1.7", 400),
        ("notes.exe", b"not a document", 415),
        ("notes.pdf", b"not a PDF", 415),
    ],
)
def test_upload_rejects_unsafe_names_and_invalid_content(
    api_client, filename, content, expected_status
):
    response = api_client.post(
        "/documents/upload",
        files={"file": (filename, content, "application/octet-stream")},
    )

    assert response.status_code == expected_status


def test_upload_rejects_files_over_configured_limit(api_client, monkeypatch):
    monkeypatch.setattr(settings, "max_upload_size_mb", 1)
    content = b"%PDF-1.7" + b"x" * (1024 * 1024)

    response = api_client.post(
        "/documents/upload",
        files={"file": ("large.pdf", content, "application/pdf")},
    )

    assert response.status_code == 413


def test_duplicate_upload_keeps_original_and_cleans_temporary_file(api_client, tmp_path):
    original = tmp_path / "policy.pdf"
    original.write_bytes(b"%PDF-1.7\noriginal")

    response = api_client.post(
        "/documents/upload",
        files={"file": ("policy.pdf", b"%PDF-1.7\nreplacement", "application/pdf")},
    )

    assert response.status_code == 409
    assert original.read_bytes() == b"%PDF-1.7\noriginal"
    assert list(tmp_path.glob(".upload-*.tmp")) == []


def test_document_routes_require_auth_when_enabled(api_client, monkeypatch):
    monkeypatch.setattr(settings, "enable_auth", True)
    monkeypatch.setattr(settings, "api_keys_str", "test-api-key")

    response = api_client.get("/documents")
    authorized = api_client.get(
        "/documents",
        headers={"X-API-Key": "test-api-key"},
    )

    assert response.status_code == 401
    assert authorized.status_code == 200


def test_streaming_query_returns_answer_and_verified_source(api_client, monkeypatch):
    chunk = ScoredChunk(
        chunk=Chunk(
            chunk_id="policy-0",
            text="Employees receive 26 weeks of parental leave.",
            document="policy.pdf",
            page=4,
        ),
        score=1.0,
        source="reranked",
    )
    monkeypatch.setattr(query, "dense_search", lambda question, top_k: [chunk])
    monkeypatch.setattr(query, "bm25_search", lambda question, top_k: [])
    monkeypatch.setattr(query, "reciprocal_rank_fusion", lambda results, top_k: [chunk])
    monkeypatch.setattr(query, "rerank", lambda question, results, top_k: [chunk])
    monkeypatch.setattr(query, "is_answerable", lambda results: True)
    monkeypatch.setattr(
        query,
        "generate_answer_stream",
        lambda question, results: iter(["Employees receive 26 weeks of parental leave. [1]"]),
    )

    response = api_client.post(
        "/query/stream",
        json={"question": "How much parental leave is available?"},
    )

    assert response.status_code == 200
    assert "data: Employees receive 26 weeks of parental leave. [1]" in response.text
    assert '"document": "policy.pdf"' in response.text
    assert '"verified": true' in response.text
    assert "data: [DONE]" in response.text
