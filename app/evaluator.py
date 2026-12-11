"""
Evaluator module for Rubric.

Implements deterministic evaluation checks: schema validation,
rule-based checks, and code execution/syntax checks.

Design pattern inspired by publicly documented open-source eval
frameworks (e.g. test-case-based evaluation with pass/fail assertions,
similar in spirit to tools like DeepEval and Promptfoo). All logic
here is written from scratch using general software testing
principles - no proprietary or NDA-protected pipeline logic.

A check can be *skipped* when its precondition does not hold (for example,
a code-syntax check on an output with no code block). Skipped checks are
reported but excluded from the score total.
"""

import ast
import json
import re
from typing import Any, Dict, List

from app.models import TestCaseSpec


def _skipped(reason: str) -> Dict[str, Any]:
    return {"passed": True, "skipped": True, "reason": reason}


def run_schema_check(output: str, config: Dict[str, Any]) -> Dict[str, Any]:
    """Validate that output is JSON and matches expected schema constraints.

    If config has only_if_json: true, a non-JSON output is skipped instead of failed.
    """
    try:
        parsed = json.loads(_extract_json(output))
    except (json.JSONDecodeError, ValueError):
        if config.get("only_if_json"):
            return _skipped("Output is not JSON; check not applicable.")
        return {"passed": False, "reason": "Output is not valid JSON."}

    if "required_keys" in config:
        missing = [k for k in config["required_keys"] if k not in parsed]
        if missing:
            return {"passed": False, "reason": f"Missing required keys: {missing}"}

    if "key" in config and "allowed_types" in config:
        key = config["key"]
        if key in parsed:
            value = parsed[key]
            type_map = {"str": str, "int": int, "float": float}
            allowed = tuple(type_map[t] for t in config["allowed_types"] if t in type_map)
            if not isinstance(value, allowed):
                return {
                    "passed": False,
                    "reason": f"Key '{key}' has type {type(value).__name__}, expected one of {config['allowed_types']}",
                }

    return {"passed": True, "reason": "Schema checks passed."}


def run_rule_check(output: str, config: Dict[str, Any]) -> Dict[str, Any]:
    """Apply simple rule-based string checks."""
    if "forbidden_prefixes" in config:
        stripped = output.strip()
        for prefix in config["forbidden_prefixes"]:
            if stripped.lower().startswith(prefix.lower()):
                return {"passed": False, "reason": f"Output starts with forbidden phrase: '{prefix}'"}

    if "must_contain" in config:
        for token in config["must_contain"]:
            if token not in output:
                return {"passed": False, "reason": f"Output missing required substring: '{token}'"}

    if "forbidden_substrings" in config:
        for token in config["forbidden_substrings"]:
            if token.lower() in output.lower():
                return {"passed": False, "reason": f"Output contains forbidden substring: '{token}'"}

    if "max_words" in config:
        word_count = len(output.split())
        if word_count > config["max_words"]:
            return {"passed": False, "reason": f"Output has {word_count} words, exceeds max {config['max_words']}"}

    return {"passed": True, "reason": "Rule checks passed."}


def run_execution_check(output: str, config: Dict[str, Any]) -> Dict[str, Any]:
    """Check syntactic validity of code blocks found in the output."""
    language = config.get("language", "python")
    code_blocks = _extract_code_blocks(output)

    if not code_blocks:
        return _skipped("No code block found; check not applicable.")

    if language == "python":
        for i, code in enumerate(code_blocks):
            try:
                ast.parse(code)
            except SyntaxError as e:
                return {"passed": False, "reason": f"Syntax error in code block {i + 1}: {e}"}
        return {"passed": True, "reason": "All Python code blocks are syntactically valid."}

    return _skipped(f"No validator implemented for language '{language}'; skipped.")


def _extract_json(text: str) -> str:
    """Try to pull a JSON object out of a text blob (handles code fences)."""
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if fence_match:
        return fence_match.group(1)
    brace_match = re.search(r"\{.*\}", text, re.DOTALL)
    if brace_match:
        return brace_match.group(0)
    return text


def _extract_code_blocks(text: str) -> List[str]:
    """Extract contents of fenced code blocks from markdown-style text."""
    return re.findall(r"```(?:python)?\s*(.*?)```", text, re.DOTALL)


CHECK_DISPATCH = {
    "schema": run_schema_check,
    "rule": run_rule_check,
    "execution": run_execution_check,
}


def evaluate_output(output: str, test_cases: List[TestCaseSpec]) -> List[Dict[str, Any]]:
    """Run all test cases against a single model output."""
    results = []
    for test in test_cases:
        check_fn = CHECK_DISPATCH.get(test.type)
        if check_fn is None:
            results.append(
                {
                    "id": test.id,
                    "description": test.description,
                    "passed": False,
                    "skipped": False,
                    "reason": f"Unknown check type: {test.type}",
                }
            )
            continue

        result = check_fn(output, test.config)
        results.append(
            {
                "id": test.id,
                "description": test.description,
                "passed": result["passed"],
                "skipped": result.get("skipped", False),
                "reason": result["reason"],
            }
        )
    return results


def score_summary(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Compute aggregate stats. Skipped checks are counted separately, not scored."""
    scored = [r for r in results if not r.get("skipped", False)]
    total = len(scored)
    passed = sum(1 for r in scored if r["passed"])
    return {
        "passed": passed,
        "total": total,
        "skipped": len(results) - total,
        "score_pct": round((passed / total) * 100, 1) if total else 0.0,
    }
