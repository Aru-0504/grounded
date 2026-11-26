"""
Pydantic request/response models for the API.
"""
from pydantic import BaseModel


class QueryRequest(BaseModel):
    question: str


class CitationResponse(BaseModel):
    document: str
    page: int | None = None
    section: str | None = None
    verified: bool | None = None
    verification_reason: str | None = None


class RetrievalDebug(BaseModel):
    dense: list[str] = []
    bm25: list[str] = []
    fused: list[str] = []
    reranked: list[str] = []


class QueryResponse(BaseModel):
    answer: str
    citations: list[CitationResponse]
    abstained: bool
    retrieval: RetrievalDebug


class IndexResponse(BaseModel):
    document: str
    chunks_indexed: int


class DocumentItem(BaseModel):
    document: str
    chunks_indexed: int
    size_bytes: int
    indexed: bool


class HealthResponse(BaseModel):
    status: str
    qdrant_connected: bool
