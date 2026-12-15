# Rubric Dev Log

## 2026-12-10 | Phase 2, Part 1: YAML suite loader

**Goal:** Replace the hardcoded `TEST_CASES` list with test cases loaded from a YAML file, so suites can be added or edited without touching code.

**Files touched**
- `tests/test_suite_loader.py` (5 tests, written first)
- `app/suite_loader.py` (implementation)
- `app/main.py` (wired in)
- `data/suites/json_output.yaml` (the suite itself)

**What I did**
1. Ran `pytest tests/test_suite_loader.py` to confirm the starting point: 5 failed, all with `NotImplementedError` from the stub.
2. Implemented `load_suite(path)`:
   - Reads the YAML with `yaml.safe_load`.
   - Raises `ValueError` if the top-level `cases` key is missing.
   - Validates every case through the Pydantic model, so a bad `type` raises `ValidationError`.
   - Raises `ValueError` listing any duplicate case ids.
   - Returns typed `TestCaseSpec` objects.
3. Replaced `TEST_CASES` in `main.py` with a call to `load_suite`.

**Problems and fixes**
- **ImportError on first run.** The loader imported `TestCase`, but the model in `app/models.py` is named `TestCaseSpec`. Fixed the import and the `model_validate` call. Lesson: check the real class name in `models.py` before writing code against it.
- **`TypeError: 'TestCaseSpec' object is not subscriptable`** in `test_api.py`. `evaluator.py` reads cases as dicts (`test["type"]`), but the loader now returns objects. Short-term fix: `TEST_CASES = [case.model_dump() for case in load_suite(...)]` in `main.py`. Long-term fix is step J, below.

**Result:** 5/5 suite loader tests pass. Full suite: 19 passed, 5 failed (the 5 failures were the unimplemented config loader, as expected).

**Open items**
- Delete `app/test_cases.py` once nothing imports it.
- Move the evaluator to typed objects and remove the `model_dump()` bridge (step J).

---

## 2026-12-10 | Phase 2, Part 2: Config loader

**Goal:** Load run configurations (prompt variants, later RAG variants) from YAML, validated and in file order.

**Files touched**
- `tests/test_config_loader.py` (5 tests, already written)
- `app/config_loader.py` (implementation)
- `configs/example_prompt_compare.yaml`, `configs/example_rag_compare.yaml` (inputs for the tests)

**What I did**
- Implemented `load_configs(path)` with the same shape as `load_suite`:
  - Requires a top-level `configs` key, else `ValueError`.
  - Validates each entry as a `RunConfig`.
  - Rejects duplicate config names with a `ValueError` that names them.
  - Preserves file order.
- The rule "`chunk_overlap` must be smaller than `chunk_size`" is not in the loader. It lives in the `RunConfig` validator in `models.py`, so `ValidationError` surfaces automatically, and that is what `test_invalid_config_raises_validation_error` checks.

**Result:** 24/24 tests pass.

**Observations**
- `load_suite` and `load_configs` are nearly identical: read YAML, check the key, validate with Pydantic, check duplicates. This is a candidate for one shared helper (step I).
- Putting validation rules in the Pydantic models, not the loaders, keeps the loaders small and makes the rules reusable by the API.

---

## Status at end of day

| Item | State |
|---|---|
| Suite loader | Done, tested |
| Config loader | Done, tested |
| `main.py` | Loads suite from YAML (dict bridge in place) |
| `app/test_cases.py` | To delete after confirming no imports |
| Evaluator | Still dict-based |
| Live Hugging Face call | Not yet tested with a fresh token |
| Ruff, Docker, CI | Not started |

## Next
1. Step I (optional): merge the two loaders into a shared helper.
2. Step J: `tests/test_evaluator.py`, then `app/evaluator.py`, moved to `TestCaseSpec`; remove the bridge.
3. Step L: ruff, Dockerfile, docker-compose, GitHub Actions CI.

## Note on authorship
Because of time pressure (university applications), the implementation of `load_suite` and `load_configs` was provided in full and I did not write them myself. Follow-up: walk through each function line by line, then re-implement both from scratch from the tests alone, to make sure I can explain every line in an interview.

Moved evaluate_output from dicts to typed TestCaseSpec objects, removed the model_dump() bridge in main.py, deleted the hardcoded test_cases.py, and used model_construct in the unknown-type test to build an intentionally invalid case. 24/24 pass.

POST /v1/chat/completions on localhost:11434 returns an OpenAI-compatible response (choices[0].message, finish_reason, usage) for llama3.2:1b.
Local backend verified over HTTP, so the remaining work is in the app code.

httpx 0.29.0 is present only as a transitive dependency of langchain-core; added it explicitly to requirements.txt so Docker and CI don't depend on that.

First pytest after the client rewrite: 1 failed, 23 passed. test_compare_surfaces_llm_errors_as_502 failed because the rewritten llm_client.py had no LLMClientError, which main.py and the tests rely on.
Fix: restored LLMClientError and wrapped connect, timeout, HTTP status and response-shape errors in it.

Live /compare against local Ollama. First request used Swagger's placeholder model "string", so Ollama returned 404 and Rubric returned a clean 502 with the upstream message. This verified the error path end to end. Next: a real request with llama3.2:1b.

Happy-path /compare against llama3.2:1b returned 200 with both outputs, per-check results and summaries. Both prompts scored 4/7 (57.1%).
Found that conditional checks are handled inconsistently (python_syntax_valid skips, json_keys_correct_type fails). To fix with a test first.

Added a skipped state for checks whose precondition isn't met. run_schema_check gets only_if_json, and run_execution_check skips when there is no code block. score_summary excludes skipped checks from the total and reports them separately. Added 6 tests.

Added Dockerfile (python:3.11-slim), compose file and .dockerignore. Verified /compare from inside the container against host Ollama.

Verified /compare inside Docker against host Ollama via host.docker.internal. Result: 3/5 (60.0%), 2 skipped, on both prompts.
"ruff check and format clean (4 files reformatted). 31 tests pass. Pushed. CI: [green/red]."

Pushed Phase 2. GitHub Actions CI green on main (ruff + pytest, 1m4s). Two earlier failing runs were intermediate commits (evaluator move, YAML loader)

Live /retrieval/compare matched CLI. Found a scorer bug: evidence phrases that were headings never matched because chunk.text excludes headings. g10 and g20 had the gold page in the top 3 but counted as misses

Corrected scorer verified: misses 9→4 at size 400. Remaining misses categorised: vague question (g04), vocabulary gap (g19), abstract wording (g23), page overlap (g13).