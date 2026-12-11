from __future__ import annotations

from typing import Any, Optional
from pydantic import BaseModel, Field


class TranscriptCreateRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=256)
    client_name: str = "Demo Client"
    meeting_label: str = "custom"
    raw_text: str = Field(..., min_length=20)
    is_sample: bool = False
    baseline_transcript_id: Optional[int] = None


class PipelineRunRequest(BaseModel):
    hourly_rate: float = Field(default=150.0, gt=0)
    currency: str = Field(default="USD", min_length=3, max_length=8)
    model: Optional[str] = None


class ProposalApprovalRequest(BaseModel):
    reviewer_name: str = Field(..., min_length=2, max_length=128)
    decision: str = Field(..., pattern="^(approved|changes_requested)$")
    notes: str = ""
    mark_as_approved_baseline: bool = True


class ProposalSendRequest(BaseModel):
    recipient_email: str = Field(..., min_length=5, max_length=256)


class ScopeCompareRequest(BaseModel):
    baseline_transcript_id: int
    followup_transcript_id: int
