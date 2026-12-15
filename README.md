# Rubric

Rubric is an evaluation tool for LLM prompts and retrieval (RAG) configurations. It runs competing configurations against a fixed test set, scores them with deterministic checks and gold labels, and shows the results side by side, instead of judging by which output "feels" better.

## Headline results

**Retrieval evaluation.** 35 gold question-evidence pairs over a 20-page FastAPI tutorial corpus, embeddings from `nomic-embed-text` (local Ollama), 2026-12-15, n = 35.

| Chunk size / overlap | hit@1 | hit@3 | hit@5 | MRR |
|---|---|---|---|---|
| 400 / 50 | 0.29 | 0.46 | 0.66 | 0.434 |
| 800 / 100 | 0.37 | 0.54 | 0.74 | 0.514 |
| 1200 / 150 | 0.43 | 0.66 | 0.74 | 0.562 |

**A flaw in my own evaluation.** My first scorer searched only the chunk text, so evidence phrases that were section headings never matched, and correct retrievals were counted as misses. After the fix, misses at chunk size 400 fell from 9 to 4, which means 5 of the 9 original misses were scorer artifacts. The before-fix numbers are kept in `results/retrieval_before_fix.json` as evidence. The 4 remaining misses are a vague question, a vocabulary gap, abstract wording, and a page overlap.

**Prompt comparison.** Two very different outputs tied at 4/7 (57.1%) because checks that did not apply were still counted. Checks that do not apply are now reported as *skipped* and excluded from the total (3/5, 60.0%, 2 skipped), which showed that fixed format rules measure structure, not quality. That finding motivated the retrieval evaluation.

Full tables, dates and caveats are in [`docs/results.md`](docs/results.md).

## Limitations

- Small and narrow: n = 35 gold pairs, one corpus, one embedding model.
- The 1B local model (`llama3.2:1b`) is used for generation. Results say nothing about larger models.
- Larger chunks also give the model more context per hit. The equal-context-budget comparison (400 with top-9 against 1200 with top-3) has not been run, so these results do not show that bigger chunks are simply better.
- The Hugging Face path is written but has not been tested live, because Inference Providers needs paid credits.
- Not built yet: RAG answer generation, prompt-injection tests, tracing, hybrid retrieval and reranking, an MCP server.

## How it works

1. **Suites and configs are data.** Test cases and run configurations are YAML files, validated by Pydantic when loaded. Only the check types live in code.
2. **Prompt comparison.** `/compare` sends two prompts to the same model and runs each output through deterministic checks: schema (valid JSON with the right keys and types), rule-based (forbidden phrases, placeholders) and execution (syntactically valid code). Checks whose precondition is not met are skipped.
3. **Retrieval comparison.** `/retrieval/compare` chunks the corpus with a heading-aware chunker, embeds it, searches an on-disk NumPy index, and scores each configuration with hit@k and MRR on the gold pairs. A gold pair is relevant when a retrieved chunk comes from the right document and contains the evidence phrase in its section heading or text. A reachability check confirms every gold pair can be matched at each chunk size, so remaining misses are real retrieval failures.
4. **Backends.** One OpenAI-compatible client serves both modes, selected by the `RUBRIC_LLM_BASE_URL` environment variable. If it is unset, the client uses Hugging Face and needs `HF_TOKEN`. If it is set to a local Ollama endpoint, no token is needed.

## Project structure

```
app/
  main.py            # API: /compare, /retrieval/compare, /retrieval/results
  evaluator.py       # deterministic checks, skipped-check handling
  models.py          # Pydantic models and validation rules
  suite_loader.py    # YAML test suites
  config_loader.py   # YAML run configurations
  llm_client.py      # one httpx path to an OpenAI-compatible endpoint
  settings.py        # reads environment variables
  rag/               # chunker, embeddings, index, retrieval scoring
configs/             # example run configurations
data/                # corpus, gold pairs, test suites
results/             # saved evaluation output (including the before-fix run)
docs/                # devlog, decisions, results, case study
frontend/index.html  # simple UI for /compare
tests/               # 55 tests
```

## Running locally

Install [Ollama](https://ollama.com), then:

```bash
ollama pull llama3.2:1b
ollama pull nomic-embed-text

python -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt

export RUBRIC_LLM_BASE_URL=http://localhost:11434/v1   # PowerShell: $env:RUBRIC_LLM_BASE_URL="http://localhost:11434/v1"
uvicorn app.main:app --reload
```

Open `http://localhost:8000/docs` to try `/compare` and `/retrieval/compare`.

Run the checks:

```bash
pytest -q
ruff check .
ruff format --check .
```

### Docker

```bash
docker compose up --build
```

Compose points the app at the Ollama instance on your host (`host.docker.internal:11434`).

### Hugging Face mode

Leave `RUBRIC_LLM_BASE_URL` unset and set `HF_TOKEN`. Never commit the token. This path is untested live, and Hugging Face Inference Providers may need prepaid credits.

## Extending

- **New test suite:** add a YAML file under `data/suites/`. The check types are `schema`, `rule` and `execution`, and conditional checks use `only_if_json`.
- **New configuration:** add an entry to a YAML file under `configs/`. `chunk_overlap` must be smaller than `chunk_size`.
- **New check type:** add it in `app/evaluator.py` and the allowed types in `app/models.py`, with a test first.

## Docs

- [`docs/devlog.md`](docs/devlog.md): working log, including problems and fixes
- [`docs/decisions.md`](docs/decisions.md): why things are the way they are
- [`docs/results.md`](docs/results.md): all numbers, with dates
- [`docs/case-study.md`](docs/case-study.md): the write-up

## Design notes

The evaluation patterns (test-case-based deterministic checks, pass/fail comparison) are inspired by publicly documented open-source evaluation tools such as DeepEval and Promptfoo. All logic here is written independently. The corpus is a subset of the FastAPI documentation (MIT license, kept in `data/corpus/`).