"""
Document upload, indexing, and library endpoints.
"""
import codecs
import os
import shutil
import tempfile
import zipfile
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, Response, Security, UploadFile

from app.api.schemas import DocumentItem, IndexResponse
from app.config import settings
from app.core.auth import verify_api_key
from app.ingestion.pipeline import ingest_document
from app.retrieval.bm25_retriever import build_bm25_index
from app.storage.chunk_store import (
    delete_document_chunks,
    get_document_chunk_counts,
    index_chunks,
)

router = APIRouter()

UPLOAD_DIR = Path("company_docs")
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".html", ".htm"}
UPLOAD_READ_SIZE = 64 * 1024
MAX_DOCX_UNCOMPRESSED_BYTES = 100 * 1024 * 1024
INVALID_FILENAME_CHARS = '<>:"/\\|?*'
WINDOWS_RESERVED_NAMES = {
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}


def _validate_document_filename(filename: str | None) -> str:
    if not filename or filename in {".", ".."}:
        raise HTTPException(status_code=400, detail="A valid filename is required")
    if (
        any(char in INVALID_FILENAME_CHARS or ord(char) < 32 for char in filename)
        or filename.endswith((" ", "."))
        or Path(filename).name != filename
    ):
        raise HTTPException(status_code=400, detail="Unsafe filename")

    stem = Path(filename).name.split(".", maxsplit=1)[0].rstrip(" .").upper()
    if stem in WINDOWS_RESERVED_NAMES:
        raise HTTPException(status_code=400, detail="Unsafe filename")

    if Path(filename).suffix.lower() not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=415,
            detail="Only PDF, DOCX, and HTML files are supported",
        )
    return filename


def _validate_document_content(path: Path, extension: str) -> None:
    if extension == ".pdf":
        with path.open("rb") as document:
            header = document.read(1024)
        if b"%PDF-" not in header:
            raise HTTPException(status_code=415, detail="File is not a valid PDF")
        return

    if extension == ".docx":
        try:
            with zipfile.ZipFile(path) as document:
                entries = document.infolist()
                names = {entry.filename for entry in entries}
                if (
                    "[Content_Types].xml" not in names
                    or "word/document.xml" not in names
                ):
                    raise HTTPException(
                        status_code=415,
                        detail="File is not a valid DOCX document",
                    )
                if sum(entry.file_size for entry in entries) > MAX_DOCX_UNCOMPRESSED_BYTES:
                    raise HTTPException(
                        status_code=413,
                        detail="DOCX expands beyond the supported size limit",
                    )
        except zipfile.BadZipFile as error:
            raise HTTPException(
                status_code=415,
                detail="File is not a valid DOCX document",
            ) from error
        return

    decoder = codecs.getincrementaldecoder("utf-8-sig")()
    try:
        with path.open("rb") as document:
            while content := document.read(UPLOAD_READ_SIZE):
                if b"\x00" in content:
                    raise HTTPException(
                        status_code=415,
                        detail="HTML files must contain UTF-8 text",
                    )
                decoder.decode(content)
            decoder.decode(b"", final=True)
    except UnicodeDecodeError as error:
        raise HTTPException(
            status_code=415,
            detail="HTML files must contain UTF-8 text",
        ) from error


def _document_path(filename: str) -> Path:
    safe_name = _validate_document_filename(filename)
    upload_dir = Path(UPLOAD_DIR).resolve()
    path = upload_dir / safe_name
    if path.is_symlink() or path.resolve().parent != upload_dir or not path.is_file():
        raise HTTPException(status_code=404, detail="Document not found")
    return path


@router.post("/documents/upload", response_model=IndexResponse)
async def upload_document(
    file: UploadFile = File(...),
    api_key: str = Security(verify_api_key),
) -> IndexResponse:
    filename = _validate_document_filename(file.filename)
    upload_dir = Path(UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)

    temporary_path: Path | None = None
    destination = upload_dir / filename
    destination_created = False
    try:
        with tempfile.NamedTemporaryFile(
            dir=upload_dir,
            prefix=".upload-",
            suffix=".tmp",
            delete=False,
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)
            size_bytes = 0
            while content := await file.read(UPLOAD_READ_SIZE):
                size_bytes += len(content)
                if size_bytes > settings.max_upload_size_bytes:
                    raise HTTPException(
                        status_code=413,
                        detail=f"File exceeds the {settings.max_upload_size_mb} MB upload limit",
                    )
                temporary_file.write(content)

        if size_bytes == 0:
            raise HTTPException(status_code=400, detail="File is empty")

        extension = Path(filename).suffix.lower()
        _validate_document_content(temporary_path, extension)

        try:
            with destination.open("xb") as destination_file:
                destination_created = True
                with temporary_path.open("rb") as source_file:
                    shutil.copyfileobj(source_file, destination_file)
        except FileExistsError as error:
            raise HTTPException(
                status_code=409,
                detail="A document with this filename already exists; use reindex instead",
            ) from error
        except OSError as error:
            if destination_created:
                destination.unlink(missing_ok=True)
            raise HTTPException(
                status_code=500,
                detail="Could not store uploaded document",
            ) from error

        return await index_document_path(destination)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


@router.get("/documents", response_model=list[DocumentItem])
def list_documents(api_key: str = Security(verify_api_key)) -> list[DocumentItem]:
    upload_dir = Path(UPLOAD_DIR)
    if not upload_dir.exists():
        return []

    paths = sorted(
        (
            path
            for path in upload_dir.iterdir()
            if not path.name.startswith(".upload-")
            and not path.is_symlink()
            and path.is_file()
            and path.suffix.lower() in ALLOWED_EXTENSIONS
        ),
        key=lambda path: path.name.casefold(),
    )
    if not paths:
        return []

    chunk_counts = get_document_chunk_counts()
    return [
        DocumentItem(
            document=path.name,
            chunks_indexed=chunk_counts.get(path.name, 0),
            size_bytes=path.stat().st_size,
            indexed=chunk_counts.get(path.name, 0) > 0,
        )
        for path in paths
    ]


@router.post("/documents/index/{filename}", response_model=IndexResponse)
async def index_existing_document(
    filename: str,
    api_key: str = Security(verify_api_key),
) -> IndexResponse:
    path = _document_path(filename)
    return await index_document_path(path, replace_existing=True)


@router.delete("/documents/{filename}", status_code=204)
def remove_document(
    filename: str,
    api_key: str = Security(verify_api_key),
) -> Response:
    path = _document_path(filename)
    delete_document_chunks(path.name)
    path.unlink()
    build_bm25_index()
    return Response(status_code=204)


async def index_document_path(
    path: Path | str,
    rebuild_bm25: bool = True,
    replace_existing: bool = False,
) -> IndexResponse:
    document_path = Path(path)
    _validate_document_content(
        document_path,
        document_path.suffix.lower(),
    )
    chunks = ingest_document(str(document_path))
    if replace_existing:
        delete_document_chunks(document_path.name)
    index_chunks(chunks)
    if rebuild_bm25:
        build_bm25_index()
    return IndexResponse(
        document=os.path.basename(document_path),
        chunks_indexed=len(chunks),
    )
