# Decisions

## 2026-12-10 | Keep the evaluator on dicts for now
**Context:** `load_suite` returns `TestCaseSpec` objects, but `evaluate_output` and its tests use dicts.
**Decision:** Bridge with `model_dump()` in `main.py` and leave the evaluator alone.
**Why:** Changing the evaluator would also mean changing `test_evaluator.py`, mixing two refactors at once.
**Revisit:** Step J, when the evaluator moves to typed objects.

## 2026-12-10 | Validate in the Pydantic models, not in the loaders
**Decision:** Rules like `chunk_overlap < chunk_size` and the allowed check types live in `models.py`.
**Why:** The rules apply wherever the models are used (loaders, API), and the loaders stay small.

## 2026-12-10 | YAML files as the source of truth for suites and configs
**Decision:** Test cases and run configurations live in YAML, not Python.
**Why:** New suites and variants can be added without code changes, and the files can be versioned and reviewed.

Open: is "not applicable" a pass, a skip excluded from the total, or a third state? Leaning toward excluding it from the total.
Open: is the rubric fixed for /compare or supplied per request?

Decision: skipped checks are excluded from total and reported as skipped. Why: counting "not applicable" as a pass inflated scores, and counting it as a fail penalised prompts for things they never asked for. Trade-off: the response schema gained a field, and the suite YAML now needs only_if_json on conditional schema checks.

Compose points the app at host.docker.internal:11434, because localhost inside a container isn't the host. The image installs runtime requirements only."

ruff format is enforced in CI (--check), so formatting drift fails the build.

"Corpus: FastAPI docs subset (MIT, familiar, headed sections). Gold pairs reference doc + section, not chunk ID, so chunk-size experiments don't invalidate them. Known limitation: the generator model has likely seen this corpus, so answer-quality evals (Phase 5) need a closed-book baseline.

Phase 2 closed (31 tests, ruff clean, Docker verified); Phase 3 started with the corpus decision.

Relevance is judged on section heading + chunk text. The gold validator and the scorer must use the same text, so add a test that checks they agree

Gold pairs g13 and g08 overlap with a neighbouring page; left as-is and reported as a limitation.