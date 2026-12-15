"""Heading-aware chunking (Phase 3, step C)."""

from __future__ import annotations

import re

from pydantic import BaseModel

from app.rag.corpus import Document


class Chunk(BaseModel):
    chunk_id: str
    doc_id: str
    doc_title: str
    section: str
    text: str

    @property
    def embedding_text(self) -> str:
        return f"{self.doc_title} | {self.section}\n{self.text}"


_HEADING = re.compile(r"^#{1,4}\s+(.*?)\s*$")
_ANCHOR = re.compile(r"\s*\{\s*#[^}]*\}\s*$")


def split_sections(text: str, default_title: str = "") -> list[tuple[str, str]]:
    """Split markdown into (heading, body) pairs. '#' inside code fences is ignored."""
    sections: list[tuple[str, str]] = []
    current = default_title
    buf: list[str] = []
    in_code = False

    def flush() -> None:
        body = "\n".join(buf).strip()
        if body:
            sections.append((current, body))

    for line in text.splitlines():
        if line.strip().startswith("```"):
            in_code = not in_code
        match = None if in_code else _HEADING.match(line)
        if match:
            flush()
            current = _ANCHOR.sub("", match.group(1))
            buf = []
        else:
            buf.append(line)
    flush()
    return sections


def _hard_split(text: str, size: int, overlap: int) -> list[str]:
    step = size - overlap
    pieces = []
    for start in range(0, len(text), step):
        pieces.append(text[start : start + size])
        if start + size >= len(text):
            break
    return pieces


def _overlap_tail(text: str, overlap: int) -> str:
    if overlap <= 0:
        return ""
    tail = text[-overlap:]
    if " " in tail:
        tail = tail.split(" ", 1)[1]
    return tail.strip()


def split_text(body: str, size: int, overlap: int) -> list[str]:
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
    chunks: list[str] = []
    cur = ""
    for p in paragraphs:
        if len(p) > size:
            if cur:
                chunks.append(cur)
                cur = ""
            chunks.extend(_hard_split(p, size, overlap))
            continue
        if cur and len(cur) + 2 + len(p) > size:
            chunks.append(cur)
            tail = _overlap_tail(cur, overlap)
            cur = f"{tail}\n\n{p}" if tail and len(tail) + 2 + len(p) <= size else p
        else:
            cur = f"{cur}\n\n{p}" if cur else p
    if cur:
        chunks.append(cur)
    return chunks


def chunk_document(doc: Document, chunk_size: int, overlap: int) -> list[Chunk]:
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if not 0 <= overlap < chunk_size:
        raise ValueError("overlap must be >= 0 and smaller than chunk_size")
    chunks: list[Chunk] = []
    for section, body in split_sections(doc.text, doc.title):
        for piece in split_text(body, chunk_size, overlap):
            chunks.append(
                Chunk(
                    chunk_id=f"{doc.doc_id}:{len(chunks)}",
                    doc_id=doc.doc_id,
                    doc_title=doc.title,
                    section=section,
                    text=piece,
                )
            )
    return chunks


def chunk_corpus(docs: list[Document], chunk_size: int, overlap: int) -> list[Chunk]:
    return [c for d in docs for c in chunk_document(d, chunk_size, overlap)]
