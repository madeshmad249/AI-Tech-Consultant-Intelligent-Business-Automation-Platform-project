from __future__ import annotations

from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, JSON, String, Text

from app.db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Transcript(Base):
    __tablename__ = "ms_transcripts"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(256), nullable=False)
    meeting_label = Column(String(64), default="custom")  # meeting_a | meeting_b | meeting_c | custom
    client_name = Column(String(256), default="Demo Client")
    source_filename = Column(String(256), nullable=True)
    raw_text = Column(Text, nullable=False)
    chunks = Column(JSON, default=list)
    speakers = Column(JSON, default=list)
    is_sample = Column(Boolean, default=False)
    baseline_transcript_id = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class RequirementRecord(Base):
    __tablename__ = "ms_requirements"

    id = Column(Integer, primary_key=True, index=True)
    transcript_id = Column(Integer, ForeignKey("ms_transcripts.id", ondelete="CASCADE"), nullable=False)
    req_code = Column(String(32), nullable=False, index=True)
    description = Column(Text, nullable=False)
    source_passage = Column(Text, nullable=False)
    speaker = Column(String(128), default="Unknown")
    timestamp_ref = Column(String(64), default="00:00")
    meeting_reference = Column(String(128), nullable=False)
    requirement_type = Column(String(32), default="explicit")  # explicit | ai_assumption
    status = Column(String(32), default="active")  # active | modified | removed | out_of_scope
    priority = Column(String(32), default="medium")  # high | medium | low
    existing_solution = Column(Text, default="")
    feasibility_classification = Column(String(64), default="needs_clarification")
    feasibility_evidence = Column(JSON, default=list)
    acceptance_criteria = Column(JSON, default=list)
    dependencies = Column(JSON, default=list)
    estimate_status = Column(String(32), default="pending")  # pending | estimated


class ScopeOfWork(Base):
    __tablename__ = "ms_scopes"

    id = Column(Integer, primary_key=True, index=True)
    transcript_id = Column(Integer, ForeignKey("ms_transcripts.id", ondelete="CASCADE"), nullable=False)
    version = Column(Integer, default=1)
    is_approved_baseline = Column(Boolean, default=False)
    project_objective = Column(Text, nullable=False)
    problem_statement = Column(Text, nullable=False)
    proposed_solution = Column(Text, nullable=False)
    deliverables = Column(JSON, default=list)
    exclusions = Column(JSON, default=list)
    assumptions = Column(JSON, default=list)
    dependencies = Column(JSON, default=list)
    acceptance_criteria = Column(JSON, default=list)
    client_responsibilities = Column(JSON, default=list)
    risks = Column(JSON, default=list)
    open_questions = Column(JSON, default=list)
    contradictions = Column(JSON, default=list)
    deadline_target = Column(String(128), default="")
    created_at = Column(DateTime(timezone=True), default=utcnow)


class EstimateRecord(Base):
    __tablename__ = "ms_estimates"

    id = Column(Integer, primary_key=True, index=True)
    transcript_id = Column(Integer, ForeignKey("ms_transcripts.id", ondelete="CASCADE"), nullable=False)
    scope_id = Column(Integer, ForeignKey("ms_scopes.id", ondelete="CASCADE"), nullable=False)
    tasks = Column(JSON, default=list)
    total_low_hours = Column(Float, default=0.0)
    total_likely_hours = Column(Float, default=0.0)
    total_high_hours = Column(Float, default=0.0)
    hourly_rate = Column(Float, default=150.0)
    currency = Column(String(16), default="USD")
    created_at = Column(DateTime(timezone=True), default=utcnow)


class ProposalRecord(Base):
    __tablename__ = "ms_proposals"

    id = Column(Integer, primary_key=True, index=True)
    transcript_id = Column(Integer, ForeignKey("ms_transcripts.id", ondelete="CASCADE"), nullable=False)
    scope_id = Column(Integer, ForeignKey("ms_scopes.id", ondelete="CASCADE"), nullable=False)
    estimate_id = Column(Integer, ForeignKey("ms_estimates.id", ondelete="CASCADE"), nullable=False)
    version = Column(Integer, default=1)
    executive_summary = Column(Text, nullable=False)
    client_problem = Column(Text, nullable=False)
    proposed_solution = Column(Text, nullable=False)
    timeline = Column(String(256), nullable=False)
    milestones = Column(JSON, default=list)
    pricing_assumptions = Column(JSON, default=list)
    next_steps = Column(JSON, default=list)
    consistency_checks = Column(JSON, default=list)
    approval_status = Column(String(32), default="pending_review")  # pending_review | approved | changes_requested | sent
    reviewer_name = Column(String(128), nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    approval_notes = Column(Text, default="")
    model_used = Column(String(128), default="")
    is_demo = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class ScopeDiffRecord(Base):
    __tablename__ = "ms_scope_diffs"

    id = Column(Integer, primary_key=True, index=True)
    baseline_transcript_id = Column(Integer, nullable=False)
    followup_transcript_id = Column(Integer, nullable=False)
    diff_payload = Column(JSON, default=dict)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class AuditRecord(Base):
    __tablename__ = "ms_audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    entity_type = Column(String(64), nullable=False)
    entity_id = Column(Integer, nullable=False)
    action = Column(String(64), nullable=False)
    actor = Column(String(128), default="system")
    details = Column(JSON, default=dict)
    created_at = Column(DateTime(timezone=True), default=utcnow)
