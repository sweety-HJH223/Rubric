# Rubric Dev Log

Entries are in date order. Each one records the goal, what changed, problems and fixes, and the result.

---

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
- **ImportError on first run.** The loader imported `TestCase`, but the model in `app/models.py` is named `TestCaseSpec`. Fixed the import and the `model_validate` call. *Lesson: check the real class name in `models.py` before writing code against it.*
- **`TypeError: 'TestCaseSpec' object is not subscriptable`** in `test_api.py`. `evaluator.py` reads cases as dicts (`test["type"]`), but the loader now returns objects. Short-term fix: `TEST_CASES = [case.model_dump() for case in load_suite(...)]` in `main.py`. The long-term fix was step J.

**Result:** 5/5 suite loader tests pass. Full suite: 19 passed, 5 failed (the 5 failures were the unimplemented config loader, as expected).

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
- The rule "`chunk_overlap` must be smaller than `chunk_size`" is not in the loader. It lives in the `RunConfig` validator in `models.py`, so `ValidationError` surfaces automatically, and `test_invalid_config_raises_validation_error` checks that.

**Result:** 24/24 tests pass.

**Observations**
- `load_suite` and `load_configs` are nearly identical (read YAML, check the key, validate with Pydantic, check duplicates). A shared helper is a candidate refactor (step I, optional).
- Putting validation rules in the Pydantic models keeps the loaders small and makes the rules reusable by the API.

**Note on authorship:** Because of time pressure (university applications), the implementation of `load_suite` and `load_configs` was provided in full and I did not write them myself. Follow-up: walk through each function line by line, then re-implement both from scratch from the tests alone, so I can explain every line in an interview.

---

## 2026-12-10 | Phase 2, Step J: Evaluator moved to typed objects

**Goal:** Remove the `model_dump()` bridge and make the evaluator work on `TestCaseSpec` objects.

**What I did**
- Moved `evaluate_output` from dicts to typed `TestCaseSpec` objects.
- Removed the `model_dump()` bridge from `main.py`.
- Deleted the hardcoded `app/test_cases.py`.
- Used `model_construct` in the unknown-type test to build an intentionally invalid case.

**Result:** 24/24 tests pass. The first run after the move had one failure from a leftover `model_dump` bridge, which I removed.

---

## 2026-12-10 | Phase 2: First live call fails, switch to local Ollama

**Goal:** Make the first real model call through `/compare`.

**Problem:** The Hugging Face call (`meta-llama/Llama-3.2-3B-Instruct`) returned `402 Payment Required`. Inference Providers needs prepaid credits or PRO, which a free account cannot provide.

**Decision (see `decisions.md`):** Develop against a local Ollama model, `llama3.2:1b`, behind an environment-driven backend setting.

**What I did**
- Pulled `llama3.2:1b` and checked it over the CLI and over HTTP. `POST /v1/chat/completions` on `localhost:11434` returns an OpenAI-compatible response (`choices[0].message`, `finish_reason`, `usage`). With the local backend verified, the remaining work was in the app code.
- Added `app/settings.py` and rewrote `app/llm_client.py` as one `httpx` path to `/chat/completions`. `RUBRIC_LLM_BASE_URL` unset means Hugging Face (token required). Set to `http://localhost:11434/v1`, it means local mode with no token and no `Authorization` header.
- Added `httpx>=0.27` to `requirements.txt`. Version 0.29.0 was present only as a transitive dependency of `langchain-core`, and I did not want Docker and CI to depend on that.

**Problem and fix:** The first pytest run after the client rewrite gave 1 failed, 23 passed. `test_compare_surfaces_llm_errors_as_502` failed because the rewritten client had no `LLMClientError`, which `main.py` and the tests rely on. Fix: restored `LLMClientError` and wrapped connection, timeout, HTTP status and response-shape errors in it. *Lesson: read the callers before rewriting a module.*

**Result:** 24 tests pass again. The Hugging Face path is still untested live.

---

## 2026-12-11 | Phase 2: Live `/compare` and the skipped-check fix

**Live checks**
- The first request used Swagger's placeholder model `"string"`. Ollama returned 404 and Rubric returned a clean 502 with the upstream message, which verified the error path end to end.
- A real request with `llama3.2:1b` returned 200 with both outputs, per-check results and summaries. Both prompts scored **4/7 (57.1%)**.

**Problem found:** Conditional checks were handled inconsistently. `python_syntax_valid` skipped, but `json_keys_correct_type` failed. Two very different prompts tied at 57.1% because format checks that did not apply were still being counted.

**Fix (test first):** Added a *skipped* state for checks whose precondition is not met. `run_schema_check` gets `only_if_json`, and `run_execution_check` skips when there is no code block. `score_summary` excludes skipped checks from the total and reports them separately. Added new tests and updated the suite YAML (including a suite-level test with `only_if_json`).

**Result:** 31 tests pass.

**Interpretation:** The identical scores showed that a fixed rule rubric measures format, not quality, and that skipped checks were inflating scores. Format rules cannot see audience fit or factual accuracy, and the 1B model expanded "REST" incorrectly with no check catching it. That motivates retrieval metrics and gold-answer evaluation in Phases 3–4.

---

## 2026-12-11 | Phase 2: Docker, ruff and CI

**Docker**
- Added a `Dockerfile` (`python:3.11-slim`), a compose file and `.dockerignore`. The image installs runtime requirements only.
- Compose points the app at `host.docker.internal:11434`.
- Verified `/compare` from inside the container against the host's Ollama. Both prompts scored **3/5 (60.0%), 2 skipped**. The image built in about 160 seconds.

**Ruff and CI**
- `ruff check` and `ruff format` are clean (4 files reformatted). 31 tests pass.
- Pushed Phase 2. GitHub Actions is **green on `main`** (ruff and pytest, 1m4s). The two earlier failing runs were intermediate commits (the evaluator move and the YAML loader).

**Result:** Phase 2 is closed.

---

## 2026-12-12 | Phases 3–4: Corpus, chunker, embeddings, first retrieval eval

**What was built:** A 20-page FastAPI tutorial corpus (MIT license kept in `data/corpus/`), a heading-aware chunker, `nomic-embed-text` embeddings through Ollama, an on-disk NumPy index, 35 gold pairs in `data/gold/fastapi.yaml`, and retrieval scoring with the router in `app/rag/*`.

**Authorship:** The Phase 3–4 code arrived as a zip and I unzipped and ran it. I wired the router into `main.py` myself. Follow-up: read each file in `app/rag/` and be able to explain it.

**Result:** 52 tests pass and gold validation reports 0 problems. First retrieval eval (n = 35):

| Chunk size / overlap | hit@1 | hit@3 | hit@5 | MRR |
|---|---|---|---|---|
| 400 / 50 | 0.23 | 0.37 | 0.60 | 0.363 |
| 800 / 100 | 0.34 | 0.54 | 0.74 | 0.491 |
| 1200 / 150 | 0.40 | 0.66 | 0.74 | 0.536 |

*These numbers were later corrected (see 2026-12-15).*

---

## 2026-12-15 | Phase 4: Router wired in, scorer bug found and fixed

**Live check:** Added `app.include_router(rag_router)` to `main.py`. A live `POST /retrieval/compare` through `/docs` returned 200 and matched the CLI numbers for sizes 400/50 and 1200/150.

**Problem found:** Evidence phrases that were headings never matched, because `chunk.text` excludes headings. `g10` and `g20` had the gold page in the top 3 but counted as misses. At size 1200, seven pairs missed (g04, g08, g10, g13, g19, g20, g23).

**Fix:** `is_relevant` now searches the section heading plus the chunk text. Added 2 tests (54 total).

**Result (n = 35, `nomic-embed-text`):**

| Chunk size / overlap | hit@1 | hit@3 | hit@5 | MRR |
|---|---|---|---|---|
| 400 / 50 | 0.29 | 0.46 | 0.66 | 0.434 |
| 800 / 100 | 0.37 | 0.54 | 0.74 | 0.514 |
| 1200 / 150 | 0.43 | 0.66 | 0.74 | 0.562 |

Misses at size 400 fell from 9 to 4. The remaining misses fall into four categories:

| Pair | Cause |
|---|---|
| g04 | Vague question |
| g19 | Vocabulary gap |
| g23 | Abstract wording |
| g13 | Page overlap |

Results are saved in `results/retrieval.json`, and the old numbers are kept in `results/retrieval_before_fix.json`.

**CI:** The first run failed on ruff import order and formatting only. Fixed, and CI is green again (1m0s).

**Unreachable-gold check:** Added `unreachable_pairs`, a `--check-reachable` flag and a test. All 35 pairs are reachable at 400, 800 and 1200, so the remaining misses are real retrieval failures. 55 tests pass and ruff is clean.

---

## Current status (2026-12-15)

| Item | State |
|---|---|
| Phases 1–2 | Done (loaders, typed evaluator, local LLM client, skipped checks, Docker, ruff, CI) |
| Phases 3–4 | Done, v1 numbers recorded |
| Tests | 55 passing, ruff clean, CI green |
| Hugging Face path | Not tested live |
| Equal-context-budget comparison (400 top-9 vs 1200 top-3) | Not run yet |
| Docs | Devlog and decisions written, `results.md` next |
| README, resume link, Render decision | Open |
