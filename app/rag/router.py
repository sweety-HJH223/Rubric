"""HTTP endpoints for retrieval eval. Wire into main.py:

    from app.rag.router import router as rag_router
    app.include_router(rag_router)
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, model_validator

from app.rag.corpus import load_corpus
from app.rag.embeddings import EmbeddingError, default_model, make_embedder
from app.rag.retrieval_eval import RetrievalReport, load_gold, run_config, validate_gold

router = APIRouter(prefix="/retrieval", tags=["retrieval"])

CORPUS_DIR = Path(os.environ.get("RUBRIC_CORPUS_DIR", "data/corpus"))
GOLD_PATH = Path(os.environ.get("RUBRIC_GOLD_PATH", "data/gold/fastapi.yaml"))
CACHED_RESULTS = Path(os.environ.get("RUBRIC_RETRIEVAL_RESULTS", "results/retrieval.json"))

_cache: dict[tuple, RetrievalReport] = {}


class RetrievalConfig(BaseModel):
    name: str
    chunk_size: int = Field(800, ge=100, le=4000)
    overlap: int = Field(100, ge=0)
    embed_model: str | None = None

    @model_validator(mode="after")
    def _overlap_smaller(self) -> "RetrievalConfig":
        if self.overlap >= self.chunk_size:
            raise ValueError("overlap must be smaller than chunk_size")
        return self


class RetrievalCompareRequest(BaseModel):
    configs: list[RetrievalConfig] = Field(min_length=1, max_length=4)


class ConfigResult(BaseModel):
    name: str
    config: RetrievalConfig
    report: RetrievalReport


class RetrievalCompareResponse(BaseModel):
    results: list[ConfigResult]


@router.post("/compare", response_model=RetrievalCompareResponse)
def compare(req: RetrievalCompareRequest) -> RetrievalCompareResponse:
    try:
        docs = load_corpus(CORPUS_DIR)
        pairs = load_gold(GOLD_PATH)
    except (OSError, ValueError) as exc:
        raise HTTPException(status_code=500, detail=f"corpus/gold not loadable: {exc}")
    problems = validate_gold(pairs, docs)
    if problems:
        raise HTTPException(status_code=500, detail={"gold_problems": problems})

    results = []
    for cfg in req.configs:
        model = cfg.embed_model or default_model()
        key = (cfg.chunk_size, cfg.overlap, model)
        try:
            if key not in _cache:
                _cache[key] = run_config(
                    docs,
                    pairs,
                    chunk_size=cfg.chunk_size,
                    overlap=cfg.overlap,
                    embed=make_embedder(model),
                    embed_model=model,
                )
        except EmbeddingError as exc:
            raise HTTPException(status_code=502, detail=str(exc))
        results.append(ConfigResult(name=cfg.name, config=cfg, report=_cache[key]))
    return RetrievalCompareResponse(results=results)


@router.get("/results")
def cached_results() -> dict:
    """Last CLI run saved to results/retrieval.json (what the deployed demo serves)."""
    if not CACHED_RESULTS.exists():
        raise HTTPException(status_code=404, detail="no cached retrieval results yet")
    return json.loads(CACHED_RESULTS.read_text(encoding="utf-8"))
