# Rubric: Case Study

## 1. Problem

Teams change a prompt or a retrieval setting and then judge the result by reading a few outputs. Nobody can say whether the change helped, hurt, or only made the output look different. Rubric is a small evaluation tool that answers that question with numbers. It runs competing configurations against a fixed test set, scores them deterministically, and shows the results side by side with traces and a CI gate.

## 2. Constraints

- **Cost:** The project runs on free tiers only. Render's free tier has 512 MB of RAM and cold starts, and Hugging Face Gradio and Docker Spaces are paid.
- **Inference:** Hugging Face Inference Providers returned `402 Payment Required` on the first live call. Development therefore moved to a local Ollama model (`llama3.2:1b`), and a deployed demo cannot call a model on my machine.
- **NDA boundary:** The test patterns come from open-source evaluation practice. Nothing from my Project Dynamo work is used.
- **Solo build and deadline:** I built it alone and needed it finished before my master's applications.
- **Learning goal:** I wrote the code myself with guidance through tests, hints and review, and logged every step so the work could become this report.

## 3. Approach

The design is: **configurations × a fixed test set → deterministic scores → side-by-side comparison, traces and a CI gate.**

Three principles shaped it:

1. **Tests are data, not code.** Test suites are YAML files loaded at runtime. Only the check types (schema, rule-based, code syntax) live in code.
2. **Typed contracts.** Pydantic models define test cases and configs, so a malformed suite fails loudly at load time.
3. **Deterministic first.** Scores come from checks and gold labels rather than from another model's opinion, so runs are repeatable.

## 4. Architecture

| Component | Responsibility |
|---|---|
| **Suite and config loaders** | Read YAML into validated Pydantic objects. They enforce unique case ids, reject unknown check types, and raise a clear error when the `cases` key is missing. |
| **Evaluator** | Runs typed test cases against a model's output and returns per-check results. A check that does not apply (for example, a JSON check on a non-JSON task) is reported as *skipped* and excluded from the score. |
| **LLM client** | One `httpx` path to an OpenAI-compatible `/chat/completions` endpoint. An environment variable selects Hugging Face or local Ollama, and every failure surfaces as `LLMClientError`, which the API maps to a 502. |
| **RAG module** | A heading-aware chunker, `nomic-embed-text` embeddings through Ollama, an on-disk NumPy index, and retrieval scoring. |
| **Gold set** | 35 question–evidence pairs over a 20-page FastAPI tutorial corpus (MIT license kept). Relevance is matched by document plus an evidence phrase. |
| **API** | FastAPI with `/compare` for prompt A/B, and `/retrieval/compare` and `/retrieval/results` for retrieval experiments. |
| **Delivery** | pytest (55 tests), ruff, Docker Compose, and a GitHub Actions workflow that is green on `main`. |

## 5. Experiments

### Experiment 1: Prompt A vs prompt B

Two very different outputs, a plain explanation and one written for a ten-year-old, both scored **57.1% (4/7)**. The fixed checks measured format, not quality. After I made inapplicable checks skippable, both sides scored 3/5 (60.0%) with 2 skipped, and I verified the same result from inside the Docker container.

The identical scores were still a problem. Format rules cannot see audience fit or factual accuracy, and the 1B model expanded "REST" incorrectly with no check catching it. That motivated retrieval metrics and gold-answer evaluation in Phases 3–4.

### Experiment 2: Chunk size vs retrieval quality

I used 35 gold pairs and `nomic-embed-text`, and measured hit@k and MRR.

| Chunk size / overlap | hit@1 | hit@3 | hit@5 | MRR |
|---|---|---|---|---|
| 400 / 50 | 0.29 | 0.46 | 0.66 | 0.434 |
| 800 / 100 | 0.37 | 0.54 | 0.74 | 0.514 |
| 1200 / 150 | 0.43 | 0.66 | 0.74 | 0.562 |

Larger chunks win on every measure, and the gain is largest at the top ranks. The 400-token configuration still misses four gold pairs (g04, g13, g19, g23).

**Caveats to state in the final write-up:**

- n = 35, so a difference of one or two pairs is noise.
- Larger chunks also hand the model more context per hit. The equal-context-budget comparison (400 with top-9 against 1200 with top-3) is still to run, and until it is done I cannot claim that bigger chunks are simply better.

### Experiment 3: Scorer correction

My first run showed a different table (for example, 400/50 hit@1 0.23, MRR 0.363). A bug caused heading evidence never to match, because `is_relevant` searched only the chunk text and not the section heading. After the fix, 400/50 misses fell from 9 to 4 and every configuration improved. I kept the old numbers in `results/retrieval_before_fix.json` for the before/after comparison.

Afterward I added an unreachable-gold check, which confirms that every gold pair can be matched at each chunk size. All 35 are reachable at 400, 800 and 1200, so the remaining misses are real retrieval failures and not labeling errors.

## 6. What Failed

- **Hosted inference was blocked.** The Hugging Face call returned 402. I switched to a local model behind an environment-driven backend setting. The Hugging Face path remains untested live.
- **A rewrite broke an existing contract.** My first rewrite of the LLM client dropped `LLMClientError`, and `test_compare_surfaces_llm_errors_as_502` failed immediately. The lesson is to read the existing callers before rewriting, and to run the tests after every change.
- **Identical scores hid a measurement flaw.** The 57.1% tie exposed that a fixed rubric measures format rather than quality, and that skipped checks were inflating scores.
- **The scorer itself was wrong.** The heading-evidence bug changed the headline numbers. It shows that an evaluation tool needs tests of its own scoring, not only of the system it evaluates.
- **CI failed before it passed.** Two early runs failed, and a later one failed on ruff import-order and formatting only. Fixing these made the pipeline trustworthy.

## 7. What I Would Do Next

1. Run the equal-context-budget comparison and add confidence-aware wording to the results.
2. Add RAG answer generation with tool use (Phase 5), then prompt-injection tests with canary tokens and an injection pass rate beside hit@k in the CI gate (Phase 6).
3. Add Langfuse traces and run history (Phase 7), then reranking or hybrid retrieval (Phase 8) and an MCP server (Phase 9).
4. Deploy with a results-first README (Phase 10). Because a hosted demo cannot reach local Ollama, it would serve cached temperature-0 results.