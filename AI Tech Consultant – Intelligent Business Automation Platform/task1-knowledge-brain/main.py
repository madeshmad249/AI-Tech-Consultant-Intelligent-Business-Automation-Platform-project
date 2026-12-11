from __future__ import annotations

import json
import sys
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

ROOT_DIR = Path(__file__).resolve().parent.parent
TASK1_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))
if str(TASK1_DIR) not in sys.path:
    sys.path.insert(0, str(TASK1_DIR))

from app.config import settings
from app.db import SessionLocal, get_db, init_db
from app.models import (
    Article,
    ArticleChunk,
    ArticleImage,
    EscalationTicket,
    IngestionManifestItem,
    IngestionRun,
    KnowledgeRecord,
    QueryLog,
)
from app.scheduler import get_next_run_iso, start_scheduler, stop_scheduler
from app.schemas import (
    EscalationCreateRequest,
    EscalationResolveRequest,
    HealthResponse,
    IngestionRunRequest,
    IngestionStatusResponse,
    PromptRollbackRequest,
    PromptUpdateRequest,
    QueryRequest,
    QueryResponse,
)
from ingestion.pipeline import run_ingestion_pipeline
from retrieval.rag import answer_query
from retrieval.vector_store import VectorStore, compute_embedding
from shared.python_common.claude_adapter import ClaudeAdapter
from shared.python_common.prompt_manager import PromptManager
from shared.python_common.security import get_logger, verify_internal_api_key

logger = get_logger("main", "task1-knowledge-brain")
EVAL_DATASET_PATH = TASK1_DIR / "evaluation" / "dataset.json"
EVAL_RESULTS_PATH = ROOT_DIR / "data" / "task1_eval_results.json"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    # Bootstrap initial seed articles only if DB is completely empty so fresh start is immediately usable
    db = SessionLocal()
    try:
        if db.query(Article).count() == 0:
            await run_ingestion_pipeline(
                db,
                batch_size=settings.ingestion_batch_size,
                full_crawl=True,
                source_mode="offline_seed",
                analyze_images=True,
                trigger_type="startup_seed",
            )
    finally:
        db.close()

    start_scheduler()
    logger.info("Task 1 Knowledge Brain started.")
    try:
        yield
    finally:
        stop_scheduler()
        logger.info("Task 1 Knowledge Brain stopped.")


app = FastAPI(
    title="AI Tech Consultant — Task 1: Knowledge Brain API",
    description="Sitemap ingestion, multimodal screenshot understanding, hybrid RAG, and escalation service.",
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


@app.get("/health", response_model=HealthResponse, tags=["Health"])
def health(db: Session = Depends(get_db)) -> HealthResponse:
    db_ok = True
    active_articles = 0
    try:
        active_articles = db.query(Article).filter(Article.status == "active").count()
    except Exception:
        db_ok = False

    adapter = ClaudeAdapter()
    vs = VectorStore()
    return HealthResponse(
        status="healthy" if db_ok else "degraded",
        service=settings.service_name,
        database_connected=db_ok,
        vector_store_ready=vs.is_ready,
        llm_mode="live-claude" if adapter.is_live_enabled else "demo-fallback",
        primary_model=adapter.default_model,
        active_articles=active_articles,
        timestamp=datetime.now(timezone.utc),
    )


@app.post("/query", response_model=QueryResponse, tags=["RAG"])
def query_knowledge_brain(
    req: QueryRequest,
    db: Session = Depends(get_db),
    _: None = Depends(verify_internal_api_key),
) -> QueryResponse:
    return answer_query(db, req)


@app.post("/ingestion/run", tags=["Ingestion"])
async def trigger_ingestion(
    req: IngestionRunRequest,
    db: Session = Depends(get_db),
    _: None = Depends(verify_internal_api_key),
) -> dict[str, Any]:
    run = await run_ingestion_pipeline(
        db,
        batch_size=req.batch_size,
        full_crawl=req.full_crawl,
        resume_run_id=req.resume_run_id,
        source_mode=req.source_mode,
        analyze_images=req.analyze_images,
        sitemap_url=req.sitemap_url,
        trigger_type="resume" if req.resume_run_id else "manual",
    )
    return {
        "run_id": run.id,
        "status": run.status,
        "source_mode": run.source_mode,
        "total_urls": run.total_urls,
        "processed_count": run.processed_count,
        "added_count": run.added_count,
        "updated_count": run.updated_count,
        "unchanged_count": run.unchanged_count,
        "removed_count": run.removed_count,
        "failed_count": run.failed_count,
        "duplicate_urls_skipped": run.duplicate_urls_skipped,
        "error_summary": run.error_summary,
    }


@app.get("/ingestion/status", response_model=IngestionStatusResponse, tags=["Ingestion"])
def get_ingestion_status(db: Session = Depends(get_db)) -> IngestionStatusResponse:
    latest = db.query(IngestionRun).order_by(IngestionRun.id.desc()).first()
    latest_dict = None
    if latest:
        recent_items = (
            db.query(IngestionManifestItem)
            .filter(IngestionManifestItem.run_id == latest.id)
            .order_by(IngestionManifestItem.id.desc())
            .limit(25)
            .all()
        )
        latest_dict = {
            "id": latest.id,
            "trigger_type": latest.trigger_type,
            "source_mode": latest.source_mode,
            "status": latest.status,
            "total_urls": latest.total_urls,
            "processed_count": latest.processed_count,
            "added_count": latest.added_count,
            "updated_count": latest.updated_count,
            "unchanged_count": latest.unchanged_count,
            "removed_count": latest.removed_count,
            "failed_count": latest.failed_count,
            "duplicate_urls_skipped": latest.duplicate_urls_skipped,
            "last_processed_url": latest.last_processed_url,
            "error_summary": latest.error_summary,
            "started_at": latest.started_at.isoformat() if latest.started_at else None,
            "finished_at": latest.finished_at.isoformat() if latest.finished_at else None,
            "recent_manifest_items": [
                {
                    "url": m.url,
                    "action": m.action,
                    "error_message": m.error_message,
                    "processed_at": m.processed_at.isoformat() if m.processed_at else None,
                }
                for m in recent_items
            ],
        }

    return IngestionStatusResponse(
        latest_run=latest_dict,
        total_active_articles=db.query(Article).filter(Article.status == "active").count(),
        total_removed_articles=db.query(Article).filter(Article.status == "removed").count(),
        total_chunks=db.query(ArticleChunk).filter(ArticleChunk.is_active.is_(True)).count(),
        total_images=db.query(ArticleImage).count(),
        scheduler_next_run=get_next_run_iso(),
    )


@app.get("/ingestion/runs", tags=["Ingestion"])
def list_ingestion_runs(limit: int = Query(default=10, ge=1, le=50), db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    runs = db.query(IngestionRun).order_by(IngestionRun.id.desc()).limit(limit).all()
    return [
        {
            "id": r.id,
            "trigger_type": r.trigger_type,
            "source_mode": r.source_mode,
            "status": r.status,
            "added_count": r.added_count,
            "updated_count": r.updated_count,
            "removed_count": r.removed_count,
            "failed_count": r.failed_count,
            "started_at": r.started_at.isoformat() if r.started_at else None,
            "finished_at": r.finished_at.isoformat() if r.finished_at else None,
        }
        for r in runs
    ]


@app.get("/articles", tags=["Articles"])
def list_articles(
    status: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    q = db.query(Article)
    if status:
        q = q.filter(Article.status == status)
    articles = q.order_by(Article.id.desc()).limit(limit).all()
    return [
        {
            "id": a.id,
            "title": a.title,
            "url": a.url,
            "status": a.status,
            "content_hash": a.content_hash[:12],
            "chunk_count": len(a.chunks),
            "image_count": len(a.images),
            "sitemap_lastmod": a.sitemap_lastmod,
            "updated_at": a.updated_at.isoformat() if a.updated_at else None,
            "images": [
                {
                    "image_url": img.image_url,
                    "alt_text": img.alt_text,
                    "vision_description": img.vision_description,
                    "visible_labels": img.visible_labels,
                }
                for img in a.images
            ],
        }
        for a in articles
    ]


@app.post("/escalations", tags=["Escalations"])
def create_escalation(
    req: EscalationCreateRequest,
    db: Session = Depends(get_db),
    _: None = Depends(verify_internal_api_key),
) -> dict[str, Any]:
    ticket = EscalationTicket(
        question=req.question,
        available_evidence=req.available_evidence,
        reason=req.reason,
        status="open",
        created_by=req.created_by,
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return {
        "id": ticket.id,
        "question": ticket.question,
        "reason": ticket.reason,
        "status": ticket.status,
        "created_at": ticket.created_at.isoformat() if ticket.created_at else None,
    }


@app.get("/escalations", tags=["Escalations"])
def list_escalations(status: str | None = None, db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    q = db.query(EscalationTicket)
    if status:
        q = q.filter(EscalationTicket.status == status)
    tickets = q.order_by(EscalationTicket.id.desc()).all()
    records_by_esc = {
        r.escalation_id: r for r in db.query(KnowledgeRecord).filter(KnowledgeRecord.escalation_id.isnot(None)).all()
    }
    out = []
    for t in tickets:
        rec = records_by_esc.get(t.id)
        out.append(
            {
                "id": t.id,
                "question": t.question,
                "available_evidence": t.available_evidence,
                "reason": t.reason,
                "status": t.status,
                "created_by": t.created_by,
                "created_at": t.created_at.isoformat() if t.created_at else None,
                "resolved_at": t.resolved_at.isoformat() if t.resolved_at else None,
                "resolved_by": t.resolved_by,
                "approved_record": {
                    "id": rec.id,
                    "approved_answer": rec.approved_answer,
                    "version": rec.version,
                    "approved_by": rec.approved_by,
                }
                if rec
                else None,
            }
        )
    return out


@app.post("/escalations/{escalation_id}/resolve", tags=["Escalations"])
def resolve_escalation(
    escalation_id: int,
    req: EscalationResolveRequest,
    db: Session = Depends(get_db),
    _: None = Depends(verify_internal_api_key),
) -> dict[str, Any]:
    ticket = db.query(EscalationTicket).filter(EscalationTicket.id == escalation_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Escalation ticket not found")

    prev_versions = db.query(KnowledgeRecord).filter(KnowledgeRecord.escalation_id == escalation_id).count()
    new_version = prev_versions + 1

    record = KnowledgeRecord(
        escalation_id=escalation_id,
        question=ticket.question,
        approved_answer=req.approved_answer,
        version=new_version,
        approved_by=req.approved_by,
        source_notes=req.source_notes,
    )
    db.add(record)
    ticket.status = "resolved"
    ticket.resolved_at = datetime.now(timezone.utc)
    ticket.resolved_by = req.approved_by
    db.commit()
    db.refresh(record)

    # Index approved answer in vector store as well
    vs = VectorStore()
    full_txt = f"Approved Expert Answer (v{new_version})\nQuestion: {ticket.question}\nAnswer: {req.approved_answer}"
    vs.upsert_chunk(
        chunk_uid=f"approved-record-{record.id}-v{new_version}",
        content=full_txt,
        embedding=compute_embedding(full_txt),
        metadata={
            "article_title": f"Expert Approved Knowledge #{record.id} (v{new_version})",
            "article_url": f"internal://knowledge-record/{record.id}",
            "section": "Verified Escalation Resolution",
        },
    )

    added_to_eval = False
    if req.add_to_eval_dataset and EVAL_DATASET_PATH.exists():
        try:
            cases = json.loads(EVAL_DATASET_PATH.read_text(encoding="utf-8"))
            case_id = f"t1-esc-{escalation_id}-v{new_version}"
            if not any(c.get("id") == case_id for c in cases):
                cases.append(
                    {
                        "id": case_id,
                        "category": "escalated_resolution",
                        "question": ticket.question,
                        "expected_insufficient": False,
                        "expected_keywords": [w for w in req.approved_answer.split()[:4] if len(w) > 3],
                        "expected_source_substring": f"knowledge-record/{record.id}",
                    }
                )
                EVAL_DATASET_PATH.write_text(json.dumps(cases, indent=2), encoding="utf-8")
                added_to_eval = True
        except Exception:
            added_to_eval = False

    return {
        "escalation_id": ticket.id,
        "status": ticket.status,
        "knowledge_record_id": record.id,
        "version": record.version,
        "searchable": True,
        "added_to_eval_dataset": added_to_eval,
    }


@app.get("/metrics", tags=["Metrics"])
def get_metrics(db: Session = Depends(get_db)) -> dict[str, Any]:
    latest_run = db.query(IngestionRun).order_by(IngestionRun.id.desc()).first()
    total_queries = db.query(QueryLog).count()
    unanswered_queries = db.query(QueryLog).filter(QueryLog.insufficient_evidence.is_(True)).count()
    active_escalations = db.query(EscalationTicket).filter(EscalationTicket.status == "open").count()
    resolved_escalations = db.query(EscalationTicket).filter(EscalationTicket.status == "resolved").count()
    recent_logs = db.query(QueryLog).order_by(QueryLog.id.desc()).limit(20).all()

    return {
        "articles_indexed": db.query(Article).filter(Article.status == "active").count(),
        "articles_removed": db.query(Article).filter(Article.status == "removed").count(),
        "articles_updated": latest_run.updated_count if latest_run else 0,
        "total_chunks": db.query(ArticleChunk).filter(ArticleChunk.is_active.is_(True)).count(),
        "total_images": db.query(ArticleImage).count(),
        "knowledge_queries": total_queries,
        "unanswered_questions": unanswered_queries,
        "active_escalations": active_escalations,
        "resolved_escalations": resolved_escalations,
        "recent_queries": [
            {
                "id": q.id,
                "question": q.question,
                "confidence": q.confidence,
                "insufficient_evidence": q.insufficient_evidence,
                "model_used": q.model_used,
                "is_demo": q.is_demo,
                "latency_ms": q.latency_ms,
                "injection_detected": q.injection_detected,
                "created_at": q.created_at.isoformat() if q.created_at else None,
            }
            for q in recent_logs
        ],
    }


@app.get("/prompts", tags=["Prompts"])
def list_prompts() -> dict[str, Any]:
    return PromptManager().list_prompts()


@app.post("/prompts/update", tags=["Prompts"])
def update_prompt(req: PromptUpdateRequest) -> dict[str, Any]:
    return PromptManager().add_version(
        prompt_key=req.prompt_key,
        version=req.version,
        system_prompt=req.system_prompt,
        model=req.model,
        notes=req.notes,
        author=req.author,
    )


@app.post("/prompts/rollback", tags=["Prompts"])
def rollback_prompt(req: PromptRollbackRequest) -> dict[str, Any]:
    try:
        return PromptManager().rollback(req.prompt_key, req.target_version)
    except (KeyError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/evals/results", tags=["Evaluation"])
def get_eval_results() -> dict[str, Any]:
    if not EVAL_RESULTS_PATH.exists():
        return {"status": "PENDING", "results": None}
    return json.loads(EVAL_RESULTS_PATH.read_text(encoding="utf-8"))
