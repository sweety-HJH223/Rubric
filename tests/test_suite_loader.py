import pytest
from pydantic import ValidationError

from app.suite_loader import load_suite


def write(tmp_path, text):
    p = tmp_path / "suite.yaml"
    p.write_text(text)
    return p


def test_loads_json_output_suite():
    cases = load_suite("data/suites/json_output.yaml")
    assert len(cases) == 7
    assert cases[0].id == "json_schema_basic"


def test_case_has_expected_fields():
    cases = load_suite("data/suites/json_output.yaml")
    first = cases[0]
    assert first.type == "schema"
    assert first.config == {"required_keys": ["name", "value"]}


def test_duplicate_ids_rejected(tmp_path):
    text = """cases:
  - id: dup
    type: rule
    description: first
    config: {}
  - id: dup
    type: rule
    description: second
    config: {}
"""
    p = write(tmp_path, text)
    with pytest.raises(ValueError, match="dup"):
        load_suite(p)


def test_unknown_check_type_raises_validation_error(tmp_path):
    text = """cases:
  - id: bad_type_case
    type: banana
    description: type is not schema, rule, or execution
    config: {}
"""
    p = write(tmp_path, text)
    with pytest.raises(ValidationError):
        load_suite(p)


def test_missing_cases_key(tmp_path):
    p = write(tmp_path, "something_else: []\n")
    with pytest.raises(ValueError, match="cases"):
        load_suite(p)
