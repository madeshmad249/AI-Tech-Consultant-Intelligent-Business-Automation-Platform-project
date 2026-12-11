from __future__ import annotations

from datetime import datetime
from typing import Any, Optional
from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=4000)
    top_k: int = Field(default=5, ge=1, le=20)
    retrieval_mode: str = Field(default="hybrid", pattern="^(semantic|keyword|hybrid)$")
    use_rerank: bool = True
    model: Optional[str] = None
    auto_escalate: bool = True


class SourceCitation(BaseModel):
    article_id: Optional[int] = None
    article_title: str
    article_url: str
    section: str
    score: float
    excerpt: str
    screenshots: list[dict[str, Any]] = Field(default_factory=list)


class QueryResponse(BaseModel):
    answer: str
    citations: list[SourceCitation]
    screenshots: list[dict[str, Any]] = Field(default_factory=list)
    confidence: float
    insufficient_evidence: bool
    escalation_id: Optional[int] = None
    escalation_reason: Optional[str] = None
    injection_flagged: bool = False
    model_used: str
    provider: str
    is_demo: bool
    latency_ms: float
    token_usage: dict[str, int]
    estimated_cost_usd: float


class IngestionRunRequest(BaseModel):
    batch_size: int = Field(default=15, ge=1, le=500)
    full_crawl: bool = False
    resume_run_id: Optional[int] = None
    source_mode: str = Field(default="auto", pattern="^(auto|live|offline_seed)$")
    analyze_images: bool = True
    sitemap_url: Optional[str] = None


class IngestionStatusResponse(BaseModel):
    latest_run: Optional[dict[str, Any]] = None
    total_active_articles: int
    total_removed_articles: int
    total_chunks: int
    total_images: int
    scheduler_next_run: Optional[str] = None


class EscalationCreateRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=4000)
    available_evidence: list[dict[str, Any]] = Field(default_factory=list)
    reason: str = Field(..., min_length=2, max_length=512)
    created_by: str = "manual"


class EscalationResolveRequest(BaseModel):
    approved_answer: str = Field(..., min_length=5, max_length=8000)
    approved_by: str = Field(..., min_length=2, max_length=128)
    source_notes: str = ""
    add_to_eval_dataset: bool = True


class HealthResponse(BaseModel):
    status: str
    service: str
    database_connected: bool
    vector_store_ready: bool
    llm_mode: str
    primary_model: str
    active_articles: int
    timestamp: datetime


class PromptUpdateRequest(BaseModel):
    prompt_key: str
    version: str
    system_prompt: str
    model: str
    notes: str
    author: str = "admin"


class PromptRollbackRequest(BaseModel):
    prompt_key: str
    target_version: str
