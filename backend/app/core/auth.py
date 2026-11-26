"""
API key authentication middleware.
Validates API keys from the X-API-Key header.
"""
from fastapi import HTTPException, Security, status
from fastapi.security import APIKeyHeader

from app.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


async def verify_api_key(api_key: str = Security(api_key_header)) -> str:
    """
    Verify the API key from the X-API-Key header.
    Returns the API key if valid, raises HTTPException otherwise.
    """
    if not settings.enable_auth:
        # Authentication disabled, allow all requests
        return api_key or ""
    
    if not api_key:
        logger.warning("Authentication required but no API key provided")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key required. Provide X-API-Key header.",
        )
    
    if api_key not in settings.api_keys:
        logger.warning(f"Invalid API key attempted: {api_key[:8]}...")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid API key",
        )
    
    logger.debug(f"API key validated: {api_key[:8]}...")
    return api_key


async def optional_api_key(api_key: str = Security(api_key_header)) -> str | None:
    """
    Optional API key validation.
    Returns the API key if provided and valid, None otherwise.
    Used for endpoints that work with or without authentication.
    """
    if not settings.enable_auth:
        return api_key or None
    
    if not api_key:
        return None
    
    if api_key not in settings.api_keys:
        logger.warning(f"Invalid API key attempted: {api_key[:8]}...")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid API key",
        )
    
    return api_key
