from fastapi import APIRouter

from app.api.schemas import HealthResponse
from app.storage.qdrant_client import get_qdrant_client

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    try:
        get_qdrant_client().get_collections()
        qdrant_connected = True
    except Exception:
        qdrant_connected = False

    return HealthResponse(status="ok", qdrant_connected=qdrant_connected)
