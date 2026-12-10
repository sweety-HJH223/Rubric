import pytest
from pydantic import ValidationError

from app.config_loader import load_configs


def write(tmp_path, text):
    p = tmp_path / "cfg.yaml"
    p.write_text(text)
    return p


def test_loads_example_file_in_order():
    cfgs = load_configs("configs/example_prompt_compare.yaml")
    assert [c.name for c in cfgs] == ["baseline", "stricter"]
    assert all(c.mode == "prompt" for c in cfgs)


def test_loads_rag_example():
    cfgs = load_configs("configs/example_rag_compare.yaml")
    assert cfgs[0].chunk_size == 300
    assert cfgs[1].embedding_model == "intfloat/multilingual-e5-large"


def test_duplicate_names_rejected(tmp_path):
    p = write(tmp_path, "configs:\n  - name: a\n  - name: a\n")
    with pytest.raises(ValueError, match="a"):
        load_configs(p)


def test_invalid_config_raises_validation_error(tmp_path):
    p = write(
        tmp_path,
        "configs:\n  - name: a\n    mode: rag\n    chunk_size: 100\n    chunk_overlap: 100\n",
    )
    with pytest.raises(ValidationError):
        load_configs(p)


def test_missing_configs_key(tmp_path):
    p = write(tmp_path, "something_else: []\n")
    with pytest.raises(ValueError, match="configs"):
        load_configs(p)
