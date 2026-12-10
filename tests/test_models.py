import pytest
from pydantic import ValidationError

from app.models import RunConfig, TestCaseSpec
from app.suite_loader import load_suite

TEST_CASES = load_suite("data/suites/json_output.yaml")


def test_all_builtin_cases_are_valid():
    assert len(TEST_CASES) >= 7
    ids = [t.id for t in TEST_CASES]
    assert len(ids) == len(set(ids)), "test case ids must be unique"


def test_invalid_check_type_rejected():
    with pytest.raises(ValidationError):
        TestCaseSpec(id="x", type="telepathy", description="d")


def test_run_config_defaults_are_deterministic():
    cfg = RunConfig(name="a")
    assert cfg.temperature == 0.0
    assert cfg.mode == "prompt"


def test_overlap_must_be_smaller_than_chunk_size():
    with pytest.raises(ValidationError):
        RunConfig(name="a", mode="rag", chunk_size=300, chunk_overlap=300)
