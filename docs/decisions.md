# Decisions

Each entry records what was decided, why, and what it cost. Entries are in date order. Status is **Active**, **Superseded** or **Open**.

---

## 2026-12-10 | Keep the evaluator on dicts for now

**Status:** Superseded (the evaluator moved to typed `TestCaseSpec` objects on 2026-12-10, later the same day)

**Context:** `load_suite` returns `TestCaseSpec` objects, but `evaluate_output` and its tests use dicts.

**Decision:** Bridge with `model_dump()` in `main.py` and leave the evaluator alone.

**Why:** Changing the evaluator would also mean changing `test_evaluator.py`, which would mix two refactors in one step.

**Consequence:** A leftover `model_dump` bridge in `main.py` caused one failing test after the migration, which was fixed.

---

## 2026-12-10 | Validate in the Pydantic models, not in the loaders

**Status:** Active

**Decision:** Rules such as `chunk_overlap < chunk_size` and the allowed check types live in `models.py`.

**Why:** The rules apply wherever the models are used (loaders and API), and the loaders stay small.

---

## 2026-12-10 | YAML files as the source of truth for suites and configs

**Status:** Active

**Decision:** Test cases and run configurations live in YAML, not Python.

**Why:** New suites and variants can be added without code changes, and the files can be versioned and reviewed.

---

## 2026-12-10 | Local Ollama for development, with an environment-driven backend

**Status:** Active

**Context:** The first live Hugging Face call returned `402 Payment Required`, because Inference Providers needs prepaid credits or PRO.

**Decision:** Use a local `llama3.2:1b` model through Ollama's OpenAI-compatible endpoint. `RUBRIC_LLM_BASE_URL` unset selects Hugging Face (token required). Set to `http://localhost:11434/v1`, it selects local mode with no token and no `Authorization` header. Only `settings.py` reads the variable, and `llm_client.py` has one `httpx` path to `/chat/completions`.

**Why:** Free accounts cannot pay for inference, and one code path keeps both backends testable.

**Trade-off:** The Hugging Face path has not been tested live. A deployed demo cannot reach local Ollama, so it needs a different plan (see the cached-results decision below).

---

## 2026-12-10 | Every client failure raises `LLMClientError`

**Status:** Active

**Decision:** All failures in `llm_client.py` surface as `LLMClientError`, and `main.py` maps it to a 502.

**Why:** The API gives one predictable error shape. A bad model name returned a clean 502 with the upstream 404 text.

**Lesson:** My first rewrite dropped `LLMClientError` and broke `test_compare_surfaces_llm_errors_as_502`. Read the callers before rewriting, and run the tests after every change.

---

## 2026-12-11 | Skipped checks are excluded from the total and reported as skipped

**Status:** Active

**Context:** Both test prompts scored 4/7 (57.1%) because the fixed checks (JSON schema, code block) did not apply to them. I had considered three treatments of "not applicable": a pass, a skip excluded from the total, or a third state.

**Decision:** Exclude skipped checks from the total and report them as skipped.

**Why:** Counting "not applicable" as a pass inflated scores, and counting it as a fail penalised prompts for things they never asked for.

**Trade-off:** The response schema gained a field, and the suite YAML now needs `only_if_json` on conditional schema checks.

**Result:** The same prompts then scored 3/5 (60.0%) with 2 skipped. 31 tests passed.

---

## 2026-12-11 | Docker Compose points at the host's Ollama

**Status:** Active

**Decision:** Compose sets the app's base URL to `host.docker.internal:11434`, and the image installs runtime requirements only.

**Why:** Inside a container, `localhost` is the container, not the host. Keeping dev tools out of the image keeps it smaller.

**Result:** `/compare` was verified from inside the container against the host's Ollama.

---

## 2026-12-11 | Enforce `ruff format --check` in CI

**Status:** Active

**Decision:** CI runs `ruff format --check`, so formatting drift fails the build.

**Why:** Style stays consistent without review effort.

**Evidence:** A later CI run failed on ruff import order and formatting only, which confirmed the gate works.

---

## 2026-12-11 | Corpus: a FastAPI docs subset, with gold pairs that survive re-chunking

**Status:** Active

**Decision:** Use 20 pages of the FastAPI tutorial (MIT license kept in `data/corpus/`). Gold pairs reference document plus evidence, not chunk ID.

**Why:** The corpus is familiar, so I can write 30+ gold pairs quickly, and its pages have clear headings for a heading-aware chunker. Because gold pairs do not point at chunk IDs, chunk-size experiments do not invalidate them.

**Known limitation:** The generator model has probably seen this corpus, so answer-quality evals (Phase 5) need a closed-book baseline.

---

## 2026-12-11 | Embeddings through local Ollama, and a phase order that ships v1 early

**Status:** Active

**Decision:** Use `nomic-embed-text` through Ollama's `/v1/embeddings`. Build Phase 3, then Phase 4 (v1 ships), then jump to Phase 10. Phases 5–9 only if time allows. The demo serves cached temperature-0 results.

**Why:** The master's application deadline limits the time available, and Render cannot reach a local model.

---

## 2026-12-15 | Relevance is judged on section heading plus chunk text

**Status:** Active

**Context:** `is_relevant` searched only the chunk text, so heading evidence never matched and the numbers were wrong.

**Decision:** Search the section heading and the chunk text. The gold validator and the scorer must use the same text, so a test should confirm they agree.

**Result:** Misses at 400/50 fell from 9 to 4. The old numbers are kept in `results/retrieval_before_fix.json`. 55 tests pass.

---

## 2026-12-15 | Add an unreachable-gold check

**Status:** Active

**Decision:** Add `unreachable_pairs` and a `--check-reachable` flag that confirms every gold pair can be matched at a given chunk size.

**Why:** It separates labeling errors from real retrieval failures.

**Result:** All 35 pairs are reachable at sizes 400, 800 and 1200, so the remaining misses are genuine.

---

## 2026-12-15 | Leave overlapping gold pairs g13 and g08 as they are

**Status:** Active

**Decision:** Keep g13 and g08, which overlap with a neighbouring page, and report them as a limitation.

**Why:** Removing them would shrink an already small set (n = 35) and hide a real feature of the corpus.

---

## Open questions

- **Rubric source for `/compare`:** Is the rubric fixed, or supplied per request?
- **Deployment:** Is a Render deployment needed at all, or is a results-first README with cached results enough?
- **Embedding model for deployment:** Local embeddings need a model Ollama serves, and Hugging Face inference is paid.