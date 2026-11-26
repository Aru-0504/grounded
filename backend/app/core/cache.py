"""
Disk-based caching for embeddings and other expensive computations.
Uses a simple file-based cache with text hashing as keys.
"""
import hashlib
import json
import os
from pathlib import Path
from typing import Any

from app.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


def _get_cache_path() -> Path:
    """Get the cache directory path, creating it if needed."""
    cache_dir = Path(settings.cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)
    return cache_dir


def _hash_text(text: str) -> str:
    """Create a stable hash for a text string."""
    return hashlib.sha256(text.encode()).hexdigest()


def get_from_cache(key: str) -> Any | None:
    """
    Retrieve a value from the cache by key.
    Returns None if the key is not found.
    """
    if not settings.enable_embedding_cache:
        return None
    
    cache_dir = _get_cache_path()
    cache_file = cache_dir / f"{key}.json"
    
    if not cache_file.exists():
        return None
    
    try:
        with open(cache_file, "r") as f:
            data = json.load(f)
        logger.debug(f"Cache hit for key: {key}")
        return data
    except Exception as e:
        logger.warning(f"Failed to read cache for key {key}: {e}")
        return None


def set_cache(key: str, value: Any) -> None:
    """
    Store a value in the cache by key.
    """
    if not settings.enable_embedding_cache:
        return
    
    cache_dir = _get_cache_path()
    cache_file = cache_dir / f"{key}.json"
    
    try:
        with open(cache_file, "w") as f:
            json.dump(value, f)
        logger.debug(f"Cached value for key: {key}")
    except Exception as e:
        logger.warning(f"Failed to write cache for key {key}: {e}")


def clear_cache() -> None:
    """Clear all cached files."""
    if not settings.enable_embedding_cache:
        return
    
    cache_dir = _get_cache_path()
    try:
        for file in cache_dir.glob("*.json"):
            file.unlink()
        logger.info("Cleared all cache files")
    except Exception as e:
        logger.warning(f"Failed to clear cache: {e}")


def get_embedding_cache_key(text: str, model: str) -> str:
    """Generate a cache key for an embedding."""
    combined = f"{model}:{text}"
    return f"emb_{_hash_text(combined)}"
