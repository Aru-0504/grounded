"""
PDF parsing using PyMuPDF (fitz).
Returns page-level text so downstream chunkers can preserve page
numbers in metadata -- this matters a lot for citations later.
"""
from dataclasses import dataclass

import fitz  # PyMuPDF


@dataclass
class PageText:
    page_number: int  # 1-indexed
    text: str


def parse_pdf(file_path: str) -> list[PageText]:
    """Extract text page-by-page from a PDF file."""
    pages: list[PageText] = []
    with fitz.open(file_path) as doc:
        for i, page in enumerate(doc):
            text = page.get_text("text").strip()
            if text:
                pages.append(PageText(page_number=i + 1, text=text))
    return pages
