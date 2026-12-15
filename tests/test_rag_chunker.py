import pytest

from app.rag.chunker import chunk_document, split_sections
from app.rag.corpus import Document


def doc(text):
    return Document(doc_id="d", title="Doc", text=text)


def test_sections_follow_headings():
    sections = split_sections("# A\n\nfirst\n\n## B\n\nsecond")
    assert sections == [("A", "first"), ("B", "second")]


def test_hash_inside_code_fence_is_not_a_heading():
    text = "## Real\n\n```bash\n# comment\nls\n```\n\nafter"
    sections = split_sections(text)
    assert len(sections) == 1
    assert sections[0][0] == "Real"


def test_chunks_respect_size_and_keep_section():
    body = "\n\n".join(f"paragraph number {i} " + "word " * 20 for i in range(10))
    chunks = chunk_document(doc(f"## Sec\n\n{body}"), chunk_size=300, overlap=40)
    assert len(chunks) > 1
    assert all(len(c.text) <= 300 for c in chunks)
    assert all(c.section == "Sec" for c in chunks)
    assert len({c.chunk_id for c in chunks}) == len(chunks)


def test_long_paragraph_is_hard_split():
    chunks = chunk_document(doc("## S\n\n" + "x" * 1000), chunk_size=300, overlap=50)
    assert len(chunks) >= 4
    assert all(len(c.text) <= 300 for c in chunks)


def test_bad_overlap_rejected():
    with pytest.raises(ValueError):
        chunk_document(doc("## S\n\ntext"), chunk_size=100, overlap=100)


def test_embedding_text_includes_title_and_section():
    chunk = chunk_document(doc("## Sec\n\nhello"), 100, 0)[0]
    assert chunk.embedding_text.startswith("Doc | Sec")
