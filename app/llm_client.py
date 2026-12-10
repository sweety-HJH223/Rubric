"""
LLM client for Rubric.

Uses the Hugging Face Inference Providers chat-completions API via
`huggingface_hub.InferenceClient`. Calls happen server-side so the token
never reaches the browser, and there is one place to add caching,
retries and tracing.

NOTE: model availability on the free tier changes over time. Verify the
default model and the embedding model against your own token before relying
on them (see README, "Verify the HF endpoints").
"""

from typing import List, Optional

from huggingface_hub import InferenceClient

from app import settings


class LLMClientError(Exception):
    pass


def _client() -> InferenceClient:
    token = settings.HF_TOKEN
    if not token:
        raise LLMClientError("HF_TOKEN environment variable is not set.")
    return InferenceClient(api_key=token, timeout=60)


def generate(
    prompt: str,
    model: Optional[str] = None,
    system: Optional[str] = None,
    max_tokens: int = 400,
    temperature: float = 0.0,
) -> str:
    """Single-turn chat completion. Temperature defaults to 0 for reproducibility."""
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    try:
        resp = _client().chat_completion(
            messages=messages,
            model=model or settings.DEFAULT_MODEL,
            max_tokens=max_tokens,
            temperature=temperature,
        )
    except LLMClientError:
        raise
    except Exception as e:  # network, auth, quota, model-not-available, ...
        raise LLMClientError(f"HF chat completion failed: {e}") from e

    content = resp.choices[0].message.content
    if content is None:
        raise LLMClientError("Model returned an empty message.")
    return content


def embed(texts: List[str], model: Optional[str] = None) -> List[List[float]]:
    """Embed a list of texts with an HF-hosted embedding model."""
    client = _client()
    vectors = []
    for text in texts:
        try:
            out = client.feature_extraction(text, model=model or settings.DEFAULT_EMBEDDING_MODEL)
        except Exception as e:
            raise LLMClientError(f"HF embedding request failed: {e}") from e
        vectors.append(out.tolist() if hasattr(out, "tolist") else list(out))
    return vectors
