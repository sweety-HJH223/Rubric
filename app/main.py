"""
Rubric — FastAPI backend.

Run from the repo root:  uvicorn app.main:app --reload
"""

from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app import llm_client, settings
from app.evaluator import evaluate_output, score_summary
from app.models import CheckResult, ScoreSummary
from app.suite_loader import load_suite
from app.rag.router import router as rag_router

SUITE_PATH = Path(__file__).resolve().parent.parent / "data" / "suites" / "json_output.yaml"
TEST_CASES = load_suite(str(SUITE_PATH))

app = FastAPI(title="Rubric API", version="0.3.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(rag_router)

class CompareRequest(BaseModel):
    prompt_a: str
    prompt_b: str
    model: Optional[str] = None


class CompareResponse(BaseModel):
    model: str
    output_a: str
    output_b: str
    results_a: List[CheckResult]
    results_b: List[CheckResult]
    summary_a: ScoreSummary
    summary_b: ScoreSummary


@app.get("/")
def health_check():
    return {"status": "ok", "service": "rubric-api"}


@app.get("/test-cases")
def list_test_cases():
    return {"test_cases": TEST_CASES}


@app.post(
    "/compare",
    response_model=CompareResponse,
    responses={502: {"description": "LLM backend error"}},
)
def compare_prompts(req: CompareRequest):
    model = req.model or settings.DEFAULT_MODEL
    try:
        output_a = llm_client.generate(req.prompt_a, model=model)
        output_b = llm_client.generate(req.prompt_b, model=model)
    except llm_client.LLMClientError as e:
        raise HTTPException(status_code=502, detail=str(e))

    results_a = evaluate_output(output_a, TEST_CASES)
    results_b = evaluate_output(output_b, TEST_CASES)
    return CompareResponse(
        model=model,
        output_a=output_a,
        output_b=output_b,
        results_a=results_a,
        results_b=results_b,
        summary_a=score_summary(results_a),
        summary_b=score_summary(results_b),
    )
