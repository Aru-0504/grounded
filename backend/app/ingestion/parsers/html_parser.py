"""
HTML parsing using BeautifulSoup.
Uses <h1>-<h3> as section boundaries, same idea as the DOCX parser,
so both feed the same structure-aware chunking logic.
"""
from dataclasses import dataclass

from bs4 import BeautifulSoup


@dataclass
class HtmlBlock:
    heading: str | None
    text: str


def parse_html(file_path: str) -> list[HtmlBlock]:
    with open(file_path, "r", encoding="utf-8") as f:
        soup = BeautifulSoup(f.read(), "html.parser")

    blocks: list[HtmlBlock] = []
    current_heading: str | None = None

    for el in soup.find_all(["h1", "h2", "h3", "p", "li"]):
        text = el.get_text(strip=True)
        if not text:
            continue
        if el.name in ("h1", "h2", "h3"):
            current_heading = text
            continue
        blocks.append(HtmlBlock(heading=current_heading, text=text))

    return blocks
