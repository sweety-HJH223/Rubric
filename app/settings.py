"""Environment-driven settings. Secrets live in the environment, never in code."""

import os

HF_TOKEN = os.environ.get("HF_TOKEN")
DEFAULT_MODEL = os.environ.get("RUBRIC_DEFAULT_MODEL", "meta-llama/Llama-3.2-3B-Instruct")
DEFAULT_EMBEDDING_MODEL = os.environ.get("RUBRIC_EMBEDDING_MODEL", "BAAI/bge-m3")
DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql://rubric:rubric@localhost:5432/rubric"
)
