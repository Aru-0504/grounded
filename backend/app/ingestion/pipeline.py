"""
Ties parsing + chunking together into a single ingest_document() call
used by the /documents/index route.
"""
import os

from app.config import settings
from app.core.logging import get_logger
from app.core.models import Chunk
from app.ingestion.chunking.fixed_chunker import chunk_fixed
from app.ingestion.chunking.structure_chunker import chunk_by_structure
from app.ingestion.chunking.token_chunker import chunk_by_tokens
from app.ingestion.parsers.docx_parser import parse_docx
from app.ingestion.parsers.html_parser import parse_html
from app.ingestion.parsers.pdf_parser import parse_pdf

logger = get_logger(__name__)


def ingest_document(file_path: str) -> list[Chunk]:
    """Parse a document and chunk it according to the configured strategy."""
    ext = os.path.splitext(file_path)[1].lower()
    document_name = os.path.basename(file_path)

    if ext == ".pdf":
        pages = parse_pdf(file_path)
        blocks = [(p.text, None, p.page_number) for p in pages]
    elif ext == ".docx":
        docx_blocks = parse_docx(file_path)
        blocks = [(b.text, b.heading, None) for b in docx_blocks]
    elif ext in (".html", ".htm"):
        html_blocks = parse_html(file_path)
        blocks = [(b.text, b.heading, None) for b in html_blocks]
    else:
        raise ValueError(f"Unsupported file type: {ext}")

    strategy = settings.chunk_strategy
    logger.info(f"Ingesting {document_name} with strategy={strategy}")

    if strategy == "structure":
        chunks = chunk_by_structure(
            blocks,
            document=document_name,
            max_tokens=settings.chunk_size // 2,  # rough token/char ratio
        )
    else:
        # Fixed/token strategies work on flat text, so join blocks.
        full_text = "\n".join(b[0] for b in blocks)
        if strategy == "fixed":
            chunks = chunk_fixed(
                full_text,
                document=document_name,
                chunk_size=settings.chunk_size,
                overlap=settings.chunk_overlap,
            )
        elif strategy == "token":
            chunks = chunk_by_tokens(
                full_text,
                document=document_name,
                max_tokens=settings.chunk_size // 2,
            )
        else:
            raise ValueError(f"Unknown chunk strategy: {strategy}")

    logger.info(f"Produced {len(chunks)} chunks from {document_name}")
    return chunks
