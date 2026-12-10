# Rubric

A deterministic evaluation suite for comparing two LLM prompts side-by-side. Send two prompts, run both through the same model, and get a pass/fail leaderboard based on schema validation, rule-based checks, and code execution/syntax checks — instead of eyeballing which output "feels" better.

## Project structure

```
rubric/
├── app/                  # FastAPI backend
│   ├── main.py           # API endpoints (/compare, /test-cases)
│   ├── evaluator.py       # Deterministic check logic
│   ├── test_cases.py      # Test case definitions
│   ├── llm_client.py      # Hugging Face Inference API wrapper
│   └── requirements.txt
└── frontend/
    └── index.html         # Simple UI that calls the backend API
```

## How it works

1. You submit two prompts through the frontend.
2. The backend sends each prompt to an LLM via the Hugging Face Inference API.
3. Each output is run through a fixed suite of deterministic checks:
   - **Schema checks** — is the output valid JSON with the right keys/types?
   - **Rule-based checks** — does it avoid forbidden phrases, placeholder text, etc.?
   - **Execution checks** — if there's a code block, is it syntactically valid?
4. Results are returned as a side-by-side pass/fail comparison with an aggregate score.

## Running locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
export HF_TOKEN="your_hugging_face_token_here"   # or copy .env.example to .env
uvicorn app.main:app --reload
pytest                                           # run the test suite
```

Then open `frontend/index.html` in your browser (or serve it with any static file server), and point it at `http://localhost:8000`.

**Never commit your HF_TOKEN to source control.** It's read from an environment variable (see `app/settings.py`) — it does not live in any file.

## Deploying

### Backend (Render, free tier)

1. Push this repo to GitHub.
2. On [Render](https://render.com), create a new **Web Service** from your GitHub repo.
3. Leave the root directory as the repo root.
4. Build command: `pip install -r requirements.txt`
5. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
6. Under **Environment**, add a variable: `HF_TOKEN` = *your token*
7. Deploy. Render gives you a public URL like `https://rubric-api.onrender.com`.

### Frontend (Hugging Face Static Space, or Netlify/Vercel)

1. Create a **Static** Space on Hugging Face (Blank template), or a new Netlify/Vercel site.
2. Upload/push `frontend/index.html`.
3. Open the deployed page, paste your Render backend URL into the "Backend API URL" field, and run a comparison.

## Extending the test suite

Add new test cases to `app/test_cases.py` following the existing pattern (`type` must be `"schema"`, `"rule"`, or `"execution"`). No other code changes needed — the evaluator dispatches automatically based on `type`.

## Notes on design

This project's evaluation patterns (test-case-based deterministic checks, pass/fail leaderboards) are inspired by publicly documented open-source LLM eval tools such as DeepEval and Promptfoo. All logic here is written independently using general software testing principles.


## Verify the HF endpoints (not yet tested end to end)
The chat-completions call and the embedding call in `app/llm_client.py` were written against Hugging Face's
current client but have **not** been exercised with a real token yet. Before building on them, run one
`generate()` and one `embed()` call locally and confirm the default model and embedding model are available
on your plan. Record the result in `docs/devlog.md`.

## Project docs
`docs/devlog.md` (working log), `docs/decisions.md` (why things are the way they are), `docs/results.md`
(real numbers), `docs/case-study-outline.md` (structure for the final write-up).
