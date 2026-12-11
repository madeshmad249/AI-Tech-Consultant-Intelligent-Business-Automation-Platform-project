from __future__ import annotations

import json
import sys
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

ROOT_DIR = Path(__file__).resolve().parent.parent
TASK3_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))
if str(TASK3_DIR) not in sys.path:
    sys.path.insert(0, str(TASK3_DIR))

from agents.orchestrator import run_five_agent_pipeline
from app.config import settings
from app.db import SessionLocal, get_db, init_db
from app.models import (
    AuditRecord,
    EstimateRecord,
    ProposalRecord,
    RequirementRecord,
    ScopeDiffRecord,
    ScopeOfWork,
    Transcript,
)
from app.schemas import (
    PipelineRunRequest,
    ProposalApprovalRequest,
    ProposalSendRequest,
    ScopeCompareRequest,
    TranscriptCreateRequest,
)
from scope_diff.comparator import compare_scopes
from shared.python_common.claude_adapter import ClaudeAdapter
from shared.python_common.security import get_logger
from transcripts.processor import extract_text_from_upload, parse_and_chunk_transcript
from transcripts.samples.sample_transcripts import SAMPLE_TRANSCRIPTS

logger = get_logger("main", "task3-meeting-to-scope")
EVAL_RESULTS_PATH = ROOT_DIR / "data" / "task3_eval_results.json"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    db = SessionLocal()
    try:
        if db.query(Transcript).count() == 0:
            meeting_a_id = None
            for sample in SAMPLE_TRANSCRIPTS:
                parsed = parse_and_chunk_transcript(sample["raw_text"])
                t = Transcript(
                    title=sample["title"],
                    meeting_label=sample["meeting_label"],
                    client_name=sample["client_name"],
                    raw_text=sample["raw_text"],
                    chunks=parsed["chunks"],
                    speakers=parsed["speakers"],
                    is_sample=True,
                    baseline_transcript_id=meeting_a_id if sample["meeting_label"] == "meeting_c" else None,
                )
                db.add(t)
                db.flush()
                if sample["meeting_label"] == "meeting_a":
                    meeting_a_id = t.id
            db.commit()
    finally:
        db.close()

    logger.info("Task 3 Meeting to Scope started.")
    yield
    logger.info("Task 3 Meeting to Scope stopped.")


app = FastAPI(
    title="AI Tech Consultant — Task 3: Meeting to Scope API",
    description="5-agent transcript analysis, Knowledge Brain feasibility checks, scope, estimation, diff, and approval workflow.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["Health"])
def health(db: Session = Depends(get_db)) -> dict[str, Any]:
    db_ok = True
    transcripts_count = 0
    try:
        transcripts_count = db.query(Transcript).count()
    except Exception:
        db_ok = False
    adapter = ClaudeAdapter()
    return {
        "status": "healthy" if db_ok else "degraded",
        "service": settings.service_name,
        "database_connected": db_ok,
        "task1_url": settings.task1_url,
        "llm_mode": "live-claude" if adapter.is_live_enabled else "demo-fallback",
        "transcripts_count": transcripts_count,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/transcripts", tags=["Transcripts"])
def list_transcripts(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    rows = db.query(Transcript).order_by(Transcript.id.asc()).all()
    out = []
    for t in rows:
        latest_scope = db.query(ScopeOfWork).filter(ScopeOfWork.transcript_id == t.id).order_by(ScopeOfWork.id.desc()).first()
        latest_prop = db.query(ProposalRecord).filter(ProposalRecord.transcript_id == t.id).order_by(ProposalRecord.id.desc()).first()
        req_count = db.query(RequirementRecord).filter(RequirementRecord.transcript_id == t.id).count()
        out.append(
            {
                "id": t.id,
                "title": t.title,
                "meeting_label": t.meeting_label,
                "client_name": t.client_name,
                "speakers": t.speakers,
                "chunk_count": len(t.chunks or []),
                "is_sample": t.is_sample,
                "baseline_transcript_id": t.baseline_transcript_id,
                "requirements_count": req_count,
                "has_approved_baseline": bool(latest_scope and latest_scope.is_approved_baseline),
                "latest_proposal_status": latest_prop.approval_status if latest_prop else None,
                "created_at": t.created_at.isoformat() if t.created_at else None,
            }
        )
    return out


@app.get("/transcripts/{transcript_id}", tags=["Transcripts"])
def get_transcript_bundle(transcript_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    t = db.query(Transcript).filter(Transcript.id == transcript_id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Transcript not found")

    reqs = db.query(RequirementRecord).filter(RequirementRecord.transcript_id == transcript_id).all()
    scopes = db.query(ScopeOfWork).filter(ScopeOfWork.transcript_id == transcript_id).order_by(ScopeOfWork.id.desc()).all()
    estimates = db.query(EstimateRecord).filter(EstimateRecord.transcript_id == transcript_id).order_by(EstimateRecord.id.desc()).all()
    proposals = db.query(ProposalRecord).filter(ProposalRecord.transcript_id == transcript_id).order_by(ProposalRecord.id.desc()).all()
    audits = db.query(AuditRecord).order_by(AuditRecord.id.desc()).limit(30).all()

    return {
        "transcript": {
            "id": t.id,
            "title": t.title,
            "meeting_label": t.meeting_label,
            "client_name": t.client_name,
            "raw_text": t.raw_text,
            "speakers": t.speakers,
            "chunks": t.chunks,
            "is_sample": t.is_sample,
            "baseline_transcript_id": t.baseline_transcript_id,
        },
        "requirements": [
            {
                "id": r.id,
                "req_code": r.req_code,
                "description": r.description,
                "source_passage": r.source_passage,
                "speaker": r.speaker,
                "timestamp_ref": r.timestamp_ref,
                "meeting_reference": r.meeting_reference,
                "requirement_type": r.requirement_type,
                "status": r.status,
                "priority": r.priority,
                "existing_solution": r.existing_solution,
                "feasibility_classification": r.feasibility_classification,
                "feasibility_evidence": r.feasibility_evidence,
                "acceptance_criteria": r.acceptance_criteria,
                "dependencies": r.dependencies,
                "estimate_status": r.estimate_status,
            }
            for r in reqs
        ],
        "scope": (
            {
                "id": scopes[0].id,
                "version": scopes[0].version,
                "is_approved_baseline": scopes[0].is_approved_baseline,
                "project_objective": scopes[0].project_objective,
                "problem_statement": scopes[0].problem_statement,
                "proposed_solution": scopes[0].proposed_solution,
                "deliverables": scopes[0].deliverables,
                "exclusions": scopes[0].exclusions,
                "assumptions": scopes[0].assumptions,
                "dependencies": scopes[0].dependencies,
                "acceptance_criteria": scopes[0].acceptance_criteria,
                "client_responsibilities": scopes[0].client_responsibilities,
                "risks": scopes[0].risks,
                "open_questions": scopes[0].open_questions,
                "contradictions": scopes[0].contradictions,
                "deadline_target": scopes[0].deadline_target,
            }
            if scopes
            else None
        ),
        "estimate": (
            {
                "id": estimates[0].id,
                "tasks": estimates[0].tasks,
                "total_low_hours": estimates[0].total_low_hours,
                "total_likely_hours": estimates[0].total_likely_hours,
                "total_high_hours": estimates[0].total_high_hours,
                "hourly_rate": estimates[0].hourly_rate,
                "currency": estimates[0].currency,
            }
            if estimates
            else None
        ),
        "proposals": [
            {
                "id": p.id,
                "version": p.version,
                "executive_summary": p.executive_summary,
                "client_problem": p.client_problem,
                "proposed_solution": p.proposed_solution,
                "timeline": p.timeline,
                "milestones": p.milestones,
                "pricing_assumptions": p.pricing_assumptions,
                "next_steps": p.next_steps,
                "consistency_checks": p.consistency_checks,
                "approval_status": p.approval_status,
                "reviewer_name": p.reviewer_name,
                "reviewed_at": p.reviewed_at.isoformat() if p.reviewed_at else None,
                "approval_notes": p.approval_notes,
                "model_used": p.model_used,
                "is_demo": p.is_demo,
            }
            for p in proposals
        ],
        "audits": [
            {
                "id": a.id,
                "entity_type": a.entity_type,
                "entity_id": a.entity_id,
                "action": a.action,
                "actor": a.actor,
                "details": a.details,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in audits
        ],
    }


@app.post("/transcripts", tags=["Transcripts"])
def create_transcript(req: TranscriptCreateRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    parsed = parse_and_chunk_transcript(req.raw_text)
    t = Transcript(
        title=req.title,
        meeting_label=req.meeting_label,
        client_name=req.client_name,
        raw_text=req.raw_text,
        chunks=parsed["chunks"],
        speakers=parsed["speakers"],
        is_sample=req.is_sample,
        baseline_transcript_id=req.baseline_transcript_id,
    )
    db.add(t)
    db.commit()
    db.refresh(t)
    return {"id": t.id, "title": t.title, "speakers": t.speakers, "chunk_count": len(t.chunks or [])}


@app.post("/transcripts/upload", tags=["Transcripts"])
async def upload_transcript_file(
    title: str = Form(...),
    client_name: str = Form("Uploaded Client"),
    meeting_label: str = Form("custom"),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    allowed_exts = (".txt", ".md", ".pdf", ".docx")
    filename = file.filename or "transcript.txt"
    if not filename.lower().endswith(allowed_exts):
        raise HTTPException(status_code=400, detail=f"Unsupported file type. Allowed: {', '.join(allowed_exts)}")

    content = await file.read()
    max_bytes = settings.max_upload_mb * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(status_code=413, detail=f"File exceeds {settings.max_upload_mb} MB limit")

    try:
        raw_text = extract_text_from_upload(filename, content)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Failed to parse uploaded transcript: {exc}")

    if len(raw_text.strip()) < 20:
        raise HTTPException(status_code=400, detail="Uploaded file contains insufficient readable text.")

    parsed = parse_and_chunk_transcript(raw_text)
    t = Transcript(
        title=title,
        meeting_label=meeting_label,
        client_name=client_name,
        source_filename=filename,
        raw_text=raw_text,
        chunks=parsed["chunks"],
        speakers=parsed["speakers"],
        is_sample=False,
    )
    db.add(t)
    db.commit()
    db.refresh(t)
    return {"id": t.id, "title": t.title, "source_filename": filename, "speakers": t.speakers, "chunk_count": len(t.chunks or [])}


@app.post("/transcripts/{transcript_id}/process", tags=["Agents"])
def process_transcript_pipeline(
    transcript_id: int,
    req: PipelineRunRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    t = db.query(Transcript).filter(Transcript.id == transcript_id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Transcript not found")
    return run_five_agent_pipeline(
        db,
        transcript=t,
        hourly_rate=req.hourly_rate,
        currency=req.currency,
        model=req.model,
    )


@app.post("/proposals/{proposal_id}/approve", tags=["Approvals"])
def approve_proposal(
    proposal_id: int,
    req: ProposalApprovalRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    prop = db.query(ProposalRecord).filter(ProposalRecord.id == proposal_id).first()
    if not prop:
        raise HTTPException(status_code=404, detail="Proposal not found")

    prop.approval_status = req.decision
    prop.reviewer_name = req.reviewer_name
    prop.reviewed_at = datetime.now(timezone.utc)
    prop.approval_notes = req.notes

    if req.decision == "approved" and req.mark_as_approved_baseline:
        scope = db.query(ScopeOfWork).filter(ScopeOfWork.id == prop.scope_id).first()
        if scope:
            scope.is_approved_baseline = True

    db.add(
        AuditRecord(
            entity_type="proposal",
            entity_id=prop.id,
            action=f"human_{req.decision}",
            actor=req.reviewer_name,
            details={"notes": req.notes, "baseline_marked": req.mark_as_approved_baseline},
        )
    )
    db.commit()
    return {
        "proposal_id": prop.id,
        "approval_status": prop.approval_status,
        "reviewer_name": prop.reviewer_name,
        "reviewed_at": prop.reviewed_at.isoformat() if prop.reviewed_at else None,
    }


@app.post("/proposals/{proposal_id}/send", tags=["Approvals"])
def send_proposal(
    proposal_id: int,
    req: ProposalSendRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    prop = db.query(ProposalRecord).filter(ProposalRecord.id == proposal_id).first()
    if not prop:
        raise HTTPException(status_code=404, detail="Proposal not found")

    # Enforce human approval restriction!
    if prop.approval_status != "approved":
        raise HTTPException(
            status_code=403,
            detail=f"Proposal #{proposal_id} cannot be sent because approval_status is '{prop.approval_status}'. Human approval is required first.",
        )

    prop.approval_status = "sent"
    db.add(
        AuditRecord(
            entity_type="proposal",
            entity_id=prop.id,
            action="proposal_sent_simulation",
            actor=prop.reviewer_name or "reviewer",
            details={"recipient_email": req.recipient_email, "simulated": True},
        )
    )
    db.commit()
    return {
        "proposal_id": prop.id,
        "approval_status": prop.approval_status,
        "recipient_email": req.recipient_email,
        "simulated": True,
        "message": f"[SIMULATED SEND] Approved proposal v{prop.version} dispatched to {req.recipient_email}.",
    }


@app.post("/scope/compare", tags=["Scope Diff"])
def compare_followup_scope(req: ScopeCompareRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    base_scope = (
        db.query(ScopeOfWork)
        .filter(ScopeOfWork.transcript_id == req.baseline_transcript_id)
        .order_by(ScopeOfWork.id.desc())
        .first()
    )
    if not base_scope:
        raise HTTPException(status_code=400, detail="Baseline transcript must be processed before comparison.")
    if not base_scope.is_approved_baseline:
        raise HTTPException(
            status_code=400,
            detail="Baseline scope must be human-approved as the baseline before comparing follow-up changes.",
        )

    foll_scope = (
        db.query(ScopeOfWork)
        .filter(ScopeOfWork.transcript_id == req.followup_transcript_id)
        .order_by(ScopeOfWork.id.desc())
        .first()
    )
    if not foll_scope:
        raise HTTPException(status_code=400, detail="Follow-up transcript must be processed before comparison.")

    base_reqs = [
        {"req_code": r.req_code, "description": r.description, "status": r.status, "priority": r.priority}
        for r in db.query(RequirementRecord).filter(RequirementRecord.transcript_id == req.baseline_transcript_id).all()
    ]
    foll_reqs = [
        {"req_code": r.req_code, "description": r.description, "status": r.status, "priority": r.priority}
        for r in db.query(RequirementRecord).filter(RequirementRecord.transcript_id == req.followup_transcript_id).all()
    ]

    base_est = db.query(EstimateRecord).filter(EstimateRecord.scope_id == base_scope.id).first()
    foll_est = db.query(EstimateRecord).filter(EstimateRecord.scope_id == foll_scope.id).first()

    diff_payload = compare_scopes(
        baseline_reqs=base_reqs,
        followup_reqs=foll_reqs,
        baseline_scope={"deadline_target": base_scope.deadline_target},
        followup_scope={"deadline_target": foll_scope.deadline_target},
        baseline_estimate={
            "total_likely_hours": base_est.total_likely_hours if base_est else 0.0,
            "hourly_rate": base_est.hourly_rate if base_est else 150.0,
        },
        followup_estimate={
            "total_likely_hours": foll_est.total_likely_hours if foll_est else 0.0,
            "hourly_rate": foll_est.hourly_rate if foll_est else 150.0,
        },
    )

    rec = ScopeDiffRecord(
        baseline_transcript_id=req.baseline_transcript_id,
        followup_transcript_id=req.followup_transcript_id,
        diff_payload=diff_payload,
    )
    db.add(rec)
    db.commit()
    return {"diff_id": rec.id, **diff_payload}


@app.get("/metrics", tags=["Metrics"])
def get_metrics(db: Session = Depends(get_db)) -> dict[str, Any]:
    estimates = db.query(EstimateRecord).all()
    total_hours = round(sum(e.total_likely_hours for e in estimates), 1)
    pending_proposals = db.query(ProposalRecord).filter(ProposalRecord.approval_status == "pending_review").count()
    approved_proposals = db.query(ProposalRecord).filter(ProposalRecord.approval_status.in_(["approved", "sent"])).count()
    return {
        "meetings_processed": db.query(ScopeOfWork).count(),
        "total_transcripts": db.query(Transcript).count(),
        "total_requirements": db.query(RequirementRecord).count(),
        "total_estimated_hours": total_hours,
        "pending_proposals": pending_proposals,
        "approved_proposals": approved_proposals,
    }


@app.get("/evals/results", tags=["Evaluation"])
def get_eval_results() -> dict[str, Any]:
    if not EVAL_RESULTS_PATH.exists():
        return {"status": "PENDING", "results": None}
    return json.loads(EVAL_RESULTS_PATH.read_text(encoding="utf-8"))
