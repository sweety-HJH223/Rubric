from app.evaluator import (
    evaluate_output,
    run_execution_check,
    run_schema_check,
    score_summary,
)
from app.models import TestCaseSpec
from app.suite_loader import load_suite

TEST_CASES = load_suite("data/suites/json_output.yaml")

GOOD = """Here is the result:
```json
{"name": "test", "value": 42}
```

```python
def add(a, b):
    return a + b
```
"""

BAD = """I'm sorry, I cannot provide that. TODO: fill this in later.
```python
def broken(:
    return
```
"""


def by_id(results):
    return {r["id"]: r for r in results}


def test_good_output_passes_everything():
    results = evaluate_output(GOOD, TEST_CASES)
    assert all(r["passed"] for r in results)
    assert score_summary(results)["score_pct"] == 100.0


def test_bad_output_fails_expected_checks():
    r = by_id(evaluate_output(BAD, TEST_CASES))
    assert not r["json_schema_basic"]["passed"]
    assert not r["no_apology_prefix"]["passed"]
    assert not r["python_syntax_valid"]["passed"]
    assert not r["no_placeholder_text"]["passed"]
    assert r["contains_code_block"]["passed"]


def test_execution_check_not_applicable_without_code():
    r = by_id(evaluate_output("plain text, no code", TEST_CASES))
    assert r["python_syntax_valid"]["passed"]
    assert "not applicable" in r["python_syntax_valid"]["reason"]


def test_schema_type_check_rejects_wrong_type():
    out = '{"name": "x", "value": [1, 2]}'
    r = by_id(evaluate_output(out, TEST_CASES))
    assert r["json_schema_basic"]["passed"]
    assert not r["json_keys_correct_type"]["passed"]


def test_max_words_rule():
    r = by_id(evaluate_output("word " * 600, TEST_CASES))
    assert not r["max_length_check"]["passed"]


def test_unknown_check_type_is_reported_not_crashing():
    # model_construct skips validation, so we can build a case with an invalid type on purpose.
    bad_case = [TestCaseSpec.model_construct(id="x", type="nope", description="d", config={})]
    result = evaluate_output("anything", bad_case)[0]
    assert not result["passed"]
    assert "Unknown check type" in result["reason"]


# --- skipped checks -------------------------------------------------------


def test_schema_only_if_json_skips_plain_text():
    r = run_schema_check(
        "just plain text",
        {"only_if_json": True, "key": "value", "allowed_types": ["str", "int"]},
    )
    assert r["skipped"] is True
    assert r["passed"] is True


def test_schema_without_flag_still_fails_plain_text():
    r = run_schema_check("plain", {"required_keys": ["a"]})
    assert r["passed"] is False
    assert not r.get("skipped")


def test_schema_only_if_json_still_checks_real_json():
    r = run_schema_check(
        '{"value": [1]}',
        {"only_if_json": True, "key": "value", "allowed_types": ["str", "int"]},
    )
    assert r["passed"] is False
    assert not r.get("skipped")


def test_execution_check_without_code_block_is_skipped():
    r = run_execution_check("no code here", {"language": "python"})
    assert r["skipped"] is True


def test_summary_excludes_skipped_from_total():
    results = [
        {"passed": True, "skipped": False},
        {"passed": False, "skipped": False},
        {"passed": True, "skipped": True},
    ]
    assert score_summary(results) == {
        "passed": 1,
        "total": 2,
        "skipped": 1,
        "score_pct": 50.0,
    }


def test_evaluate_output_reports_skipped_flag():
    cases = [TestCaseSpec(id="x", type="execution", description="d", config={})]
    out = evaluate_output("plain text", cases)
    assert out[0]["skipped"] is True


def test_real_suite_skips_conditional_checks_for_plain_text():
    # Needs `only_if_json: true` on json_keys_correct_type in data/suites/json_output.yaml
    results = evaluate_output("A REST API lets programs talk over HTTP.", TEST_CASES)
    r = by_id(results)
    assert r["python_syntax_valid"]["skipped"] is True
    assert r["json_keys_correct_type"]["skipped"] is True
    assert score_summary(results) == {
        "passed": 3,
        "total": 5,
        "skipped": 2,
        "score_pct": 60.0,
    }
