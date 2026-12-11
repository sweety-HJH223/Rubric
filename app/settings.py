"""Environment-driven settings. Secrets live in the environment, never in code."""

import os

HF_TOKEN = os.environ.get("HF_TOKEN")

# Unset or empty -> Hugging Face. Set (e.g. http://localhost:11434/v1) -> local OpenAI-compatible server.
LLM_BASE_URL = os.environ.get("RUBRIC_LLM_BASE_URL") or None
HF_BASE_URL = "https://router.huggingface.co/v1"

# The model name depends on the backend: Ollama tags and HF repo ids are different.
DEFAULT_MODEL = os.environ.get("RUBRIC_DEFAULT_MODEL") or (
    "llama3.2:1b" if LLM_BASE_URL else "meta-llama/Llama-3.2-3B-Instruct"
)

DEFAULT_EMBEDDING_MODEL = os.environ.get("RUBRIC_EMBEDDING_MODEL", "BAAI/bge-m3")
DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://rubric:rubric@localhost:5432/rubric")
