"""
DOCX parsing using python-docx.
DOCX has no native "page" concept (pagination is a rendering detail),
so we approximate structure using headings instead -- this feeds the
structure-aware chunker's section metadata.
"""
from dataclasses import dataclass

from docx import Document as DocxDocument


@dataclass
class DocxBlock:
    heading: str | None  # nearest preceding heading, if any
    text: str


def parse_docx(file_path: str) -> list[DocxBlock]:
    doc = DocxDocument(file_path)
    blocks: list[DocxBlock] = []
    current_heading: str | None = None

    for para in doc.paragraphs:
        text = para.text.strip()
        if not text:
            continue
        if para.style.name.startswith("Heading"):
            current_heading = text
            continue
        blocks.append(DocxBlock(heading=current_heading, text=text))

    return blocks
