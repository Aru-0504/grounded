"""
Dense embedding wrapper around a BGE sentence-transformers model.
Kept as a thin wrapper so swapping embedding models later only
touches this one file.
"""
from functools import lru_cache

import numpy as np
from sentence_transformers import SentenceTransformer

from app.config import settings
from app.core.cache import get_embedding_cache_key, get_from_cache, set_cache
from app.core.logging import get_logger

logger = get_logger(__name__)


@lru_cache(maxsize=1)
def _get_model() -> SentenceTransformer:
    return SentenceTransformer(settings.embedding_model)


def embed_texts(texts: list[str]) -> np.ndarray:
    """Embed a batch of texts. Returns shape (len(texts), embedding_dim)."""
    model = _get_model()
    
    # Check cache for each text
    embeddings = [None] * len(texts)
    texts_to_embed = []
    indices_to_embed = []
    
    for i, text in enumerate(texts):
        cache_key = get_embedding_cache_key(text, settings.embedding_model)
        cached = get_from_cache(cache_key)
        
        if cached is not None:
            embeddings[i] = np.array(cached)
        else:
            texts_to_embed.append(text)
            indices_to_embed.append(i)
    
    # Embed uncached texts
    if texts_to_embed:
        new_embeddings = model.encode(
            texts_to_embed,
            normalize_embeddings=True,
            show_progress_bar=False
        )
        
        # Cache the new embeddings
        for text, emb in zip(texts_to_embed, new_embeddings):
            cache_key = get_embedding_cache_key(text, settings.embedding_model)
            set_cache(cache_key, emb.tolist())
        
        # Place new embeddings in the correct positions
        for idx, emb in zip(indices_to_embed, new_embeddings):
            embeddings[idx] = emb
    
    return np.array(embeddings)


def embed_query(query: str) -> np.ndarray:
    """
    BGE models recommend prefixing queries (not documents) with an
    instruction for retrieval tasks -- this materially affects quality.
    """
    prefixed = f"Represent this sentence for searching relevant passages: {query}"
    return embed_texts([prefixed])[0]
