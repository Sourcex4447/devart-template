"""Pitch deck ingestion — parse PDF files or fetch URL content into structured text."""

from __future__ import annotations

import io
import re
from dataclasses import dataclass, field
from pathlib import Path

import httpx


@dataclass
class DeckSection:
    title: str
    content: str
    page: int | None = None


@dataclass
class ParsedDeck:
    title: str
    source: str
    sections: list[DeckSection] = field(default_factory=list)
    raw_text: str = ""
    metadata: dict = field(default_factory=dict)

    def to_context(self) -> str:
        parts = [f"# {self.title}", f"Source: {self.source}", ""]
        for section in self.sections:
            parts.append(f"## {section.title}")
            parts.append(section.content)
            parts.append("")
        if not self.sections:
            parts.append(self.raw_text)
        return "\n".join(parts)


def parse_pdf(file_path: str) -> ParsedDeck:
    """Parse a PDF pitch deck into structured sections."""
    try:
        import pdfplumber
    except ImportError:
        return _parse_pdf_fallback(file_path)

    sections: list[DeckSection] = []
    full_text_parts: list[str] = []

    with pdfplumber.open(file_path) as pdf:
        for i, page in enumerate(pdf.pages):
            text = page.extract_text() or ""
            full_text_parts.append(text)
            if text.strip():
                title = _infer_section_title(text, i + 1)
                sections.append(DeckSection(title=title, content=text, page=i + 1))

    raw_text = "\n\n---\n\n".join(full_text_parts)
    deck_title = _infer_deck_title(sections, file_path)

    return ParsedDeck(
        title=deck_title,
        source=file_path,
        sections=sections,
        raw_text=raw_text,
        metadata={"page_count": len(sections)},
    )


def _parse_pdf_fallback(file_path: str) -> ParsedDeck:
    """Fallback PDF parsing using pypdf."""
    from pypdf import PdfReader

    reader = PdfReader(file_path)
    sections: list[DeckSection] = []
    full_text_parts: list[str] = []

    for i, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        full_text_parts.append(text)
        if text.strip():
            title = _infer_section_title(text, i + 1)
            sections.append(DeckSection(title=title, content=text, page=i + 1))

    raw_text = "\n\n---\n\n".join(full_text_parts)
    deck_title = _infer_deck_title(sections, file_path)

    return ParsedDeck(
        title=deck_title,
        source=file_path,
        sections=sections,
        raw_text=raw_text,
        metadata={"page_count": len(sections)},
    )


def fetch_url(url: str) -> ParsedDeck:
    """Fetch a URL and extract content for analysis."""
    resp = httpx.get(url, follow_redirects=True, timeout=30.0)
    resp.raise_for_status()

    content_type = resp.headers.get("content-type", "")

    if "pdf" in content_type or url.lower().endswith(".pdf"):
        return _parse_pdf_from_bytes(resp.content, url)

    # HTML content — extract text
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(resp.text, "html.parser")

    # Remove script/style tags
    for tag in soup(["script", "style", "nav", "footer"]):
        tag.decompose()

    title = soup.title.string if soup.title else "Unknown Deck"
    text = soup.get_text(separator="\n", strip=True)

    # Chunk into sections by headings
    sections = _extract_sections_from_html(soup)

    return ParsedDeck(
        title=title,
        source=url,
        sections=sections,
        raw_text=text[:50000],  # cap at 50k chars
        metadata={"content_type": content_type},
    )


def _parse_pdf_from_bytes(data: bytes, source: str) -> ParsedDeck:
    """Parse PDF from raw bytes (fetched from URL)."""
    try:
        import pdfplumber

        pdf = pdfplumber.open(io.BytesIO(data))
        sections = []
        parts = []
        for i, page in enumerate(pdf.pages):
            text = page.extract_text() or ""
            parts.append(text)
            if text.strip():
                title = _infer_section_title(text, i + 1)
                sections.append(DeckSection(title=title, content=text, page=i + 1))
        pdf.close()
    except ImportError:
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(data))
        sections = []
        parts = []
        for i, page in enumerate(reader.pages):
            text = page.extract_text() or ""
            parts.append(text)
            if text.strip():
                title = _infer_section_title(text, i + 1)
                sections.append(DeckSection(title=title, content=text, page=i + 1))

    raw_text = "\n\n---\n\n".join(parts)
    deck_title = _infer_deck_title(sections, source)

    return ParsedDeck(
        title=deck_title,
        source=source,
        sections=sections,
        raw_text=raw_text,
    )


def parse_text(text: str, title: str = "Manual Input") -> ParsedDeck:
    """Parse raw text as a pitch deck (for testing or manual paste)."""
    sections = [DeckSection(title="Full Content", content=text)]
    return ParsedDeck(
        title=title,
        source="manual",
        sections=sections,
        raw_text=text,
    )


def _extract_sections_from_html(soup) -> list[DeckSection]:
    """Extract sections from HTML based on heading tags."""
    sections: list[DeckSection] = []
    headings = soup.find_all(["h1", "h2", "h3"])

    for heading in headings:
        title = heading.get_text(strip=True)
        content_parts = []
        for sibling in heading.find_next_siblings():
            if sibling.name in ["h1", "h2", "h3"]:
                break
            text = sibling.get_text(strip=True)
            if text:
                content_parts.append(text)
        if content_parts:
            sections.append(DeckSection(title=title, content="\n".join(content_parts)))

    return sections


def _infer_section_title(text: str, page_num: int) -> str:
    """Best-effort section title from the first meaningful line."""
    for line in text.strip().split("\n"):
        line = line.strip()
        if len(line) > 3 and len(line) < 100:
            return line
    return f"Slide {page_num}"


def _infer_deck_title(sections: list[DeckSection], fallback: str) -> str:
    if sections:
        return sections[0].title
    return Path(fallback).stem if "/" in fallback or "\\" in fallback else fallback
