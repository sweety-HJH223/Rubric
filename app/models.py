"""
Shared data models for Rubric.

A *configuration* describes one variant of a prompt or RAG pipeline.
A *test case* describes one deterministic check. A run applies a
configuration to a test set and produces scored results.
"""

from typing import Any, Dict, Literal, Optional

from pydantic import BaseModel, Field, field_validator

CheckType = Literal["schema", "rule", "execution"]


class TestCaseSpec(BaseModel):
    __test__ = False  # stop pytest from trying to collect this as a test class

    id: str
    type: CheckType
    description: str
    config: Dict[str, Any] = Field(default_factory=dict)


class RunConfig(BaseModel):
    """One variant to compare. Prompt mode uses only the first few fields;
    RAG mode uses all of them."""

    name: str
    mode: Literal["prompt", "rag"] = "prompt"
    model: Optional[str] = None
    system_prompt: Optional[str] = None
    prompt: Optional[str] = None
    temperature: float = Field(default=0.0, ge=0.0, le=2.0)

    # RAG-only axes
    chunk_size: int = Field(default=500, ge=50, le=4000)
    chunk_overlap: int = Field(default=50, ge=0)
    embedding_model: Optional[str] = None
    retriever: Literal["vector", "hybrid", "rerank"] = "vector"
    top_k: int = Field(default=5, ge=1, le=20)
    tools_enabled: bool = False

    @field_validator("chunk_overlap")
    @classmethod
    def overlap_smaller_than_chunk(cls, v, info):
        size = info.data.get("chunk_size", 500)
        if v >= size:
            raise ValueError("chunk_overlap must be smaller than chunk_size")
        return v


class CheckResult(BaseModel):
    id: str
    description: str
    passed: bool
    reason: str
    skipped: bool = False


class ScoreSummary(BaseModel):
    passed: int
    total: int
    score_pct: float
    skipped: int = 0
