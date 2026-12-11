"""LLM client. One code path: both backends speak the OpenAI chat-completions format."""

import httpx

from app import settings


class LLMClientError(Exception):
    """Any failure talking to the LLM backend. The API layer maps this to a 502."""


def generate(
    prompt: str,
    model: str | None = None,
    system: str | None = None,
    temperature: float = 0.0,
    max_tokens: int = 512,
) -> str:
    local = settings.LLM_BASE_URL is not None
    base = (settings.LLM_BASE_URL or settings.HF_BASE_URL).rstrip("/")

    headers = {}
    if not local:
        if not settings.HF_TOKEN:
            raise LLMClientError("HF_TOKEN is not set. Set it, or set RUBRIC_LLM_BASE_URL for a local model.")
        headers["Authorization"] = f"Bearer {settings.HF_TOKEN}"

    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    payload = {
        "model": model or settings.DEFAULT_MODEL,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }

    try:
        resp = httpx.post(f"{base}/chat/completions", json=payload, headers=headers, timeout=120.0)
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]
    except httpx.ConnectError as exc:
        raise LLMClientError(f"Cannot reach the LLM backend at {base}. Is Ollama running?") from exc
    except httpx.TimeoutException as exc:
        raise LLMClientError(f"LLM backend at {base} timed out.") from exc
    except httpx.HTTPStatusError as exc:
        raise LLMClientError(f"LLM backend returned {exc.response.status_code}: {exc.response.text[:200]}") from exc
    except (KeyError, IndexError, ValueError) as exc:
        raise LLMClientError("LLM backend returned an unexpected response shape.") from exc
