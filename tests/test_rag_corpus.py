import pytest

from app.rag.corpus import clean_markdown, load_corpus


def test_clean_markdown_strips_noise():
    raw = "---\ntitle: x\n---\n# Title\n\n{* ../../docs_src/a.py hl[1] *}\n\n/// tip\nKeep this.\n///\n"
    out = clean_markdown(raw)
    assert "docs_src" not in out
    assert "///" not in out
    assert "title: x" not in out
    assert "Keep this." in out


def test_load_corpus_reads_titles_and_skips_readme(tmp_path):
    (tmp_path / "query-params.md").write_text("# Query Parameters { #q }\n\nBody.", encoding="utf-8")
    (tmp_path / "README.md").write_text("# Not a doc", encoding="utf-8")
    docs = load_corpus(tmp_path)
    assert [d.doc_id for d in docs] == ["query-params"]
    assert docs[0].title == "Query Parameters"


def test_load_corpus_empty_dir_raises(tmp_path):
    with pytest.raises(ValueError):
        load_corpus(tmp_path)
