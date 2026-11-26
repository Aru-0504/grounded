"""
Core dataclasses shared across ingestion, retrieval, generation,
and verification. Keeping these in one place means every module
speaks the same language for a "chunk", a "citation", etc.
"""
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Chunk:
    chunk_id: str
    text: str
    document: str
    page: Optional[int] = None
    section: Optional[str] = None
    extra_metadata: dict = field(default_factory=dict)

    def to_payload(self) -> dict:
        """Payload stored alongside the vector in Qdrant."""
        return {
            "chunk_id": self.chunk_id,
            "text": self.text,
            "document": self.document,
            "page": self.page,
            "section": self.section,
            **self.extra_metadata,
        }

    @staticmethod
    def from_payload(payload: dict) -> "Chunk":
        known = {"chunk_id", "text", "document", "page", "section"}
        extra = {k: v for k, v in payload.items() if k not in known}
        return Chunk(
            chunk_id=payload["chunk_id"],
            text=payload["text"],
            document=payload["document"],
            page=payload.get("page"),
            section=payload.get("section"),
            extra_metadata=extra,
        )


@dataclass
class ScoredChunk:
    chunk: Chunk
    score: float
    source: str  # "dense" | "bm25" | "fused" | "reranked"


@dataclass
class Claim:
    text: str
    cited_chunk_ids: list[str] = field(default_factory=list)


@dataclass
class Citation:
    chunk_id: str
    document: str
    page: Optional[int]
    section: Optional[str]
    verified: Optional[bool] = None
    verification_reason: Optional[str] = None


@dataclass
class QueryResult:
    answer: str
    citations: list[Citation]
    abstained: bool
    retrieval_debug: dict = field(default_factory=dict)
