from __future__ import annotations

from typing import Any
from sqlalchemy.orm import Session

from app.kb_client import KnowledgeBrainClient
from app.models import (
    AuditRecord,
    EstimateRecord,
    ProposalRecord,
    RequirementRecord,
    ScopeOfWork,
    Transcript,
)
from agents.estimation_agent import run_estimation_agent
from agents.feasibility_agent import run_feasibility_agent
from agents.proposal_agent import run_proposal_agent
from agents.scope_agent import run_scope_agent
from agents.transcript_analyst import run_transcript_analyst
from transcripts.processor import parse_and_chunk_transcript


def run_five_agent_pipeline(
    db: Session,
    *,
    transcript: Transcript,
    hourly_rate: float = 150.0,
    currency: str = "USD",
    model: str | None = None,
) -> dict[str, Any]:
    """Orchestrate Agents 1 -> 2 -> 3 -> 4 -> 5 and persist all outputs."""
    parsed = parse_and_chunk_transcript(transcript.raw_text)
    transcript.chunks = parsed["chunks"]
    transcript.speakers = parsed["speakers"]
    db.flush()

    # Agent 1: Transcript Analyst
    analysis = run_transcript_analyst(
        raw_text=transcript.raw_text,
        parsed_transcript=parsed,
        meeting_label=transcript.meeting_label,
        title=transcript.title,
        model=model,
    )

    # Agent 2: Product Feasibility Agent (calls Task 1 Knowledge Brain API)
    kb_client = KnowledgeBrainClient()
    feasibility = run_feasibility_agent(
        requirements=analysis["requirements"],
        kb_client=kb_client,
        model=model,
    )
    assessed_reqs = feasibility["requirements"]

    # Agent 3: Scope Agent
    scope_data = run_scope_agent(
        title=transcript.title,
        client_name=transcript.client_name,
        analysis=analysis,
        assessed_requirements=assessed_reqs,
        model=model,
    )

    # Agent 4: Estimation Agent
    estimate_data = run_estimation_agent(
        assessed_requirements=assessed_reqs,
        hourly_rate=hourly_rate,
        currency=currency,
        model=model,
    )

    # Agent 5: Proposal & Review Agent
    proposal_data = run_proposal_agent(
        client_name=transcript.client_name,
        title=transcript.title,
        scope=scope_data,
        estimate=estimate_data,
        model=model,
    )

    # Clear prior requirements for re-run on same transcript, preserve scope/proposal version increments
    db.query(RequirementRecord).filter(RequirementRecord.transcript_id == transcript.id).delete()
    for req in assessed_reqs:
        db.add(
            RequirementRecord(
                transcript_id=transcript.id,
                req_code=req["req_code"],
                description=req["description"],
                source_passage=req["source_passage"],
                speaker=req.get("speaker", "Unknown"),
                timestamp_ref=req.get("timestamp_ref", "00:00"),
                meeting_reference=req.get("meeting_reference", transcript.title),
                requirement_type=req.get("requirement_type", "explicit"),
                status=req.get("status", "active"),
                priority=req.get("priority", "medium"),
                existing_solution=req.get("existing_solution", ""),
                feasibility_classification=req.get("feasibility_classification", "needs_clarification"),
                feasibility_evidence=req.get("feasibility_evidence", []),
                acceptance_criteria=req.get("acceptance_criteria", []),
                dependencies=req.get("dependencies", []),
                estimate_status=req.get("estimate_status", "estimated"),
            )
        )

    prev_scope_count = db.query(ScopeOfWork).filter(ScopeOfWork.transcript_id == transcript.id).count()
    scope_rec = ScopeOfWork(
        transcript_id=transcript.id,
        version=prev_scope_count + 1,
        is_approved_baseline=False,
        project_objective=scope_data["project_objective"],
        problem_statement=scope_data["problem_statement"],
        proposed_solution=scope_data["proposed_solution"],
        deliverables=scope_data["deliverables"],
        exclusions=scope_data["exclusions"],
        assumptions=scope_data["assumptions"],
        dependencies=scope_data["dependencies"],
        acceptance_criteria=scope_data["acceptance_criteria"],
        client_responsibilities=scope_data["client_responsibilities"],
        risks=scope_data["risks"],
        open_questions=scope_data["open_questions"],
        contradictions=scope_data["contradictions"],
        deadline_target=scope_data.get("deadline_target", ""),
    )
    db.add(scope_rec)
    db.flush()

    est_rec = EstimateRecord(
        transcript_id=transcript.id,
        scope_id=scope_rec.id,
        tasks=estimate_data["tasks"],
        total_low_hours=estimate_data["total_low_hours"],
        total_likely_hours=estimate_data["total_likely_hours"],
        total_high_hours=estimate_data["total_high_hours"],
        hourly_rate=hourly_rate,
        currency=currency,
    )
    db.add(est_rec)
    db.flush()

    prev_prop_count = db.query(ProposalRecord).filter(ProposalRecord.transcript_id == transcript.id).count()
    prop_rec = ProposalRecord(
        transcript_id=transcript.id,
        scope_id=scope_rec.id,
        estimate_id=est_rec.id,
        version=prev_prop_count + 1,
        executive_summary=proposal_data["executive_summary"],
        client_problem=proposal_data["client_problem"],
        proposed_solution=proposal_data["proposed_solution"],
        timeline=proposal_data["timeline"],
        milestones=proposal_data["milestones"],
        pricing_assumptions=proposal_data["pricing_assumptions"],
        next_steps=proposal_data["next_steps"],
        consistency_checks=proposal_data["consistency_checks"],
        approval_status="pending_review",
        model_used=proposal_data.get("model_used", ""),
        is_demo=proposal_data.get("is_demo", True),
    )
    db.add(prop_rec)
    db.flush()

    db.add(
        AuditRecord(
            entity_type="proposal",
            entity_id=prop_rec.id,
            action="pipeline_generated",
            actor="5-agent-orchestrator",
            details={
                "transcript_id": transcript.id,
                "kb_calls": feasibility["kb_calls"],
                "kb_online": feasibility["kb_online"],
                "requirements_count": len(assessed_reqs),
                "total_likely_hours": estimate_data["total_likely_hours"],
            },
        )
    )
    db.commit()

    return {
        "transcript_id": transcript.id,
        "scope_id": scope_rec.id,
        "estimate_id": est_rec.id,
        "proposal_id": prop_rec.id,
        "kb_calls": feasibility["kb_calls"],
        "kb_online": feasibility["kb_online"],
        "requirements_count": len(assessed_reqs),
        "total_likely_hours": est_rec.total_likely_hours,
        "approval_status": prop_rec.approval_status,
        "is_demo": prop_rec.is_demo,
    }
