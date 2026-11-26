"""
Central configuration for Grounded.
Everything here is loaded from environment variables (.env), so no
component hard-codes model names, hosts, or hyperparameters.
"""
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: Literal["development", "production"] = "development"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # LLM
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-6"

    # Qdrant
    qdrant_host: str = "localhost"
    qdrant_port: int = 6333
    qdrant_collection: str = "grounded_chunks"

    # Embeddings
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    embedding_dim: int = 384

    # Reranker
    reranker_model: str = "BAAI/bge-reranker-base"

    # Chunking
    chunk_strategy: str = "structure"  # fixed | token | structure
    chunk_size: int = 1000
    chunk_overlap: int = 200

    # Retrieval
    dense_top_k: int = 20
    bm25_top_k: int = 20
    fusion_top_k: int = 20
    rerank_top_k: int = 5
    rrf_k: int = 60
    abstention_threshold: float = 0.0  # Minimum top reranker score to attempt answering (0.0 allows broad queries)

    # App
    log_level: str = "INFO"
    max_upload_size_mb: int = 25

    # Verification
    use_llm_verification: bool = False  # Use LLM for citation verification (slower but more accurate)
    use_llm_claim_extraction: bool = False  # Use LLM for claim extraction (better for compound sentences)

    # Caching
    enable_embedding_cache: bool = True  # Cache embeddings on disk to avoid recomputation
    cache_dir: str = ".cache"  # Directory for cached embeddings

    # Authentication
    enable_auth: bool = False  # Enable API key authentication
    api_keys_str: str = Field(
        default="",
        validation_alias="API_KEYS",
    )  # Comma-separated list of valid API keys

    @field_validator("api_keys_str", mode="before")
    @classmethod
    def parse_api_keys(cls, v: str) -> str:
        """Ensure api_keys_str is always a string."""
        return str(v) if v is not None else ""

    @field_validator("max_upload_size_mb")
    @classmethod
    def validate_max_upload_size(cls, value: int) -> int:
        if value < 1:
            raise ValueError("MAX_UPLOAD_SIZE_MB must be at least 1")
        return value

    @property
    def api_keys(self) -> list[str]:
        """Parse comma-separated API keys string into a list."""
        return [key.strip() for key in self.api_keys_str.split(",") if key.strip()]

    @property
    def cors_origin_list(self) -> list[str]:
        """Parse the comma-separated CORS origin allowlist."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    @model_validator(mode="after")
    def validate_production_settings(self) -> "Settings":
        if self.app_env == "production":
            if not self.enable_auth or not self.api_keys:
                raise ValueError(
                    "Production requires ENABLE_AUTH=true and at least one key in API_KEYS"
                )
            if not self.cors_origin_list or "*" in self.cors_origin_list:
                raise ValueError(
                    "Production requires explicit origins in CORS_ORIGINS; '*' is not allowed"
                )
        return self

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
    )


settings = Settings()
