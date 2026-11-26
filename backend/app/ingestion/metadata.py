"""
Chunk-ID and metadata helpers used across ingestion.
"""
import hashlib


def make_chunk_id(document: str, index: int, strategy: str) -> str:
    return f"{document}_{strategy}_{index:04d}"


def stable_hash(text: str) -> str:
    """Deterministic short hash, useful for dedup/versioning chunks."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]
