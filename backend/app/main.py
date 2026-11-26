"""
FastAPI entrypoint. Wires up the routers -- keep this file thin,
all real logic lives in app/{ingestion,retrieval,generation,verification}.
"""
from fastapi import FastAPI

from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import documents, health, query
from app.config import settings

app = FastAPI(
    title="Grounded",
    description="A production-oriented RAG system with hybrid retrieval, "
    "reranking, and verifiable citations.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, tags=["health"])
app.include_router(documents.router, tags=["documents"])
app.include_router(query.router, tags=["query"])
