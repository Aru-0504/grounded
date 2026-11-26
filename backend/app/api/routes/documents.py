"""
Document upload + indexing endpoints.
"""
import os
import shutil

from fastapi import APIRouter, File, Security, UploadFile

from app.api.schemas import IndexResponse
from app.core.auth import verify_api_key
from app.ingestion.pipeline import ingest_document
from app.retrieval.bm25_retriever import build_bm25_index
from app.storage.chunk_store import index_chunks

router = APIRouter()

UPLOAD_DIR = "company_docs"


@router.post("/documents/upload", response_model=IndexResponse)
async def upload_document(file: UploadFile = File(...), api_key: str = Security(verify_api_key)) -> IndexResponse:
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    dest_path = os.path.join(UPLOAD_DIR, file.filename)

    with open(dest_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    return await index_document_path(dest_path)


@router.post("/documents/index/{filename}", response_model=IndexResponse)
async def index_existing_document(filename: str, api_key: str = Security(verify_api_key)) -> IndexResponse:
    path = os.path.join(UPLOAD_DIR, filename)
    return await index_document_path(path)


async def index_document_path(path: str, rebuild_bm25: bool = True) -> IndexResponse:
    chunks = ingest_document(path)
    index_chunks(chunks)
    if rebuild_bm25:
        build_bm25_index()  # rebuild lexical index to include new chunks
    return IndexResponse(document=os.path.basename(path), chunks_indexed=len(chunks))
