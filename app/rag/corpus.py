"""Load markdown docs and strip build-time noise (Phase 3, step B)."""

from __future__ import annotations

import re
from pathlib import Path

from pydantic import BaseModel


class Document(BaseModel):
    doc_id: str
    title: str
    text: str


_FRONT_MATTER = re.compile(r"\A---\s*\n.*?\n---\s*\n", re.S)
_HTML_COMMENT = re.compile(r"<!--.*?-->", re.S)
_INCLUDE = re.compile(r"\{\*.*?\*\}", re.S)  # {* ../../docs_src/x.py *} placeholders
_ADMONITION = re.compile(r"^[ \t]*///.*$", re.M)  # '/// tip' and closing '///'
_TITLE = re.compile(r"^#\s+(.+?)\s*$", re.M)
_ANCHOR = re.compile(r"\s*\{\s*#[^}]*\}\s*$")  # '{ #custom-id }' after headings
_BLANKS = re.compile(r"\n{3,}")


def clean_markdown(text: str) -> str:
    text = text.replace("\r\n", "\n")
    text = _FRONT_MATTER.sub("", text, count=1)
    text = _HTML_COMMENT.sub("", text)
    text = _INCLUDE.sub("", text)
    text = _ADMONITION.sub("", text)
    return _BLANKS.sub("\n\n", text).strip()


def load_corpus(corpus_dir: str | Path) -> list[Document]:
    paths = sorted(
        p for p in Path(corpus_dir).glob("*.md") if p.name.lower() != "readme.md"
    )
    if not paths:
        raise ValueError(f"no markdown files found in {corpus_dir}")
    docs = []
    for path in paths:
        text = clean_markdown(path.read_text(encoding="utf-8"))
        match = _TITLE.search(text)
        title = _ANCHOR.sub("", match.group(1)) if match else path.stem
        docs.append(Document(doc_id=path.stem, title=title, text=text))
    return docs
