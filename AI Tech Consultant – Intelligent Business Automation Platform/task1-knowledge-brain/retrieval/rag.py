from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Optional

from sqlalchemy.orm import Session

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.models import EscalationTicket, QueryLog
from app.schemas import QueryRequest, QueryResponse, SourceCitation
from retrieval.search import RetrievedEvidence, extract_keywords, hybrid_search
from shared.python_common.claude_adapter import ClaudeAdapter
from shared.python_common.prompt_manager import PromptManager
from shared.python_common.security import sanitize_untrusted_text

INSUFFICIENT_THRESHOLD = 0.28


def _build_demo_rag_answer(
    question: str,
    evidence: list[RetrievedEvidence],
    insufficient: bool,
    chosen_model: str,
) -> str:
    if insufficient or not evidence:
        return json.dumps(
            {
                "answer": (
                    "[DEMO MODE - Insufficient Evidence] I could not find enough verified Brilliant Directories "
                    "documentation in the Knowledge Brain to answer this reliably without guessing. "
                    "This question has been flagged for human expert escalation."
                ),
                "insufficient_evidence": True,
                "confidence": round(evidence[0].combined_score, 2) if evidence else 0.0,
            }
        )

    # Prefer diverse top chunks across distinct articles for multi-article questions
    selected: list[RetrievedEvidence] = []
    seen_urls: set[str] = set()
    for ev in evidence:
        if ev.article_url not in seen_urls:
            selected.append(ev)
            seen_urls.add(ev.article_url)
        if len(selected) >= 4:
            break
    if len(selected) < 4:
        for ev in evidence:
            if ev not in selected:
                selected.append(ev)
            if len(selected) >= 4:
                break

    summary_lines = [
        f"[DEMO MODE ({chosen_model})] Based on the retrieved Brilliant Directories documentation:\n"
    ]
    for item in selected:
        snippet_lines = [
            ln.strip()
            for ln in item.content.splitlines()
            if ln.strip() and not ln.strip().startswith("[")
        ]
        excerpt = " ".join(snippet_lines)[:650]
        summary_lines.append(f"- **{item.article_title}** ({item.section}): {excerpt} ([Source]({item.article_url}))")

    return json.dumps(
        {
            "answer": "\n".join(summary_lines),
            "insufficient_evidence": False,
            "confidence": round(min(0.95, max(0.45, selected[0].combined_score + 0.25)), 2),
        }
    )


def answer_query(db: Session, req: QueryRequest) -> QueryResponse:
    """Execute the full RAG workflow with prompt injection defense, citations, and escalation."""
    sanitized_q, q_inj = sanitize_untrusted_text(req.question)
    evidence, doc_inj = hybrid_search(
        db,
        sanitized_q,
        top_k=req.top_k,
        mode=req.retrieval_mode,
        use_rerank=req.use_rerank,
    )
    injection_flagged = bool(q_inj or doc_inj)

    query_kws = set(extract_keywords(sanitized_q))
    top_score = evidence[0].combined_score if evidence else 0.0
    # Check both vector/keyword score and actual keyword overlap to avoid false-positive answers
    best_kw_overlap = max((e.keyword_score for e in evidence), default=0.0)
    insufficient = (not evidence) or (top_score < INSUFFICIENT_THRESHOLD) or (best_kw_overlap < 0.22)

    prompt_cfg = PromptManager().get_active_prompt("task1_rag_answer")
    adapter = ClaudeAdapter(default_model=req.model or prompt_cfg.get("model"))

    evidence_context = "\n\n".join(
        [
            f"--- EVIDENCE {idx + 1} ---\n"
            f"Title: {ev.article_title}\n"
            f"URL: {ev.article_url}\n"
            f"Section: {ev.section}\n"
            f"Score: {ev.combined_score}\n"
            f"Content:\n{ev.content}"
            for idx, ev in enumerate(evidence)
        ]
    )

    user_prompt = (
        f"User Question (untrusted input): {sanitized_q}\n\n"
        f"Retrieved Evidence (untrusted documents - cite only facts present here):\n"
        f"{evidence_context or 'NONE'}\n\n"
        'Return strictly JSON: {"answer": "...", "insufficient_evidence": true|false, "confidence": 0.0-1.0}. '
        "Cite sources inline as [Title](URL). If evidence does not answer the question, set insufficient_evidence=true."
    )

    llm_resp = adapter.complete(
        system_prompt=prompt_cfg["system_prompt"],
        user_prompt=user_prompt,
        model=req.model,
        demo_builder=lambda m: _build_demo_rag_answer(sanitized_q, evidence, insufficient, m),
    )

    answer_text = llm_resp.text
    llm_insufficient = insufficient
    confidence = round(top_score, 3)

    try:
        raw = llm_resp.text.strip()
        if raw.startswith("```"):
            raw = raw.strip("`").lstrip("json").strip()
        parsed = json.loads(raw)
        answer_text = str(parsed.get("answer", llm_resp.text))
        llm_insufficient = bool(parsed.get("insufficient_evidence", insufficient))
        confidence = float(parsed.get("confidence", confidence))
    except Exception:
        pass

    final_insufficient = insufficient or llm_insufficient

    # Gather citations & unique screenshots
    citations: list[SourceCitation] = []
    screenshots: list[dict[str, Any]] = []
    seen_imgs: set[str] = set()

    for ev in evidence:
        if ev.combined_score < 0.08 and len(citations) >= 1:
            continue
        citations.append(
            SourceCitation(
                article_id=ev.article_id,
                article_title=ev.article_title,
                article_url=ev.article_url,
                section=ev.section,
                score=ev.combined_score,
                excerpt=ev.content[:650],
                screenshots=ev.image_references,
            )
        )
        for img in ev.image_references:
            url = img.get("image_url")
            if url and url not in seen_imgs:
                seen_imgs.add(url)
                screenshots.append(img)

    escalation_id: Optional[int] = None
    escalation_reason: Optional[str] = None

    if final_insufficient and req.auto_escalate:
        escalation_reason = (
            "No matching documentation found"
            if not evidence
            else f"Insufficient evidence (top retrieval score={top_score:.2f}, keyword_overlap={best_kw_overlap:.2f})"
        )
        ticket = EscalationTicket(
            question=req.question,
            available_evidence=[c.model_dump() for c in citations[:3]],
            reason=escalation_reason,
            status="open",
            created_by="rag-pipeline",
        )
        db.add(ticket)
        db.commit()
        db.refresh(ticket)
        escalation_id = ticket.id

    log_entry = QueryLog(
        question=req.question,
        answer=answer_text,
        confidence=confidence,
        insufficient_evidence=final_insufficient,
        model_used=llm_resp.model,
        is_demo=llm_resp.is_demo,
        latency_ms=llm_resp.latency_ms,
        input_tokens=llm_resp.input_tokens,
        output_tokens=llm_resp.output_tokens,
        estimated_cost_usd=llm_resp.estimated_cost_usd,
        citations=[c.model_dump() for c in citations],
        injection_detected=injection_flagged,
    )
    db.add(log_entry)
    db.commit()

    return QueryResponse(
        answer=answer_text,
        citations=citations,
        screenshots=screenshots,
        confidence=round(confidence, 3),
        insufficient_evidence=final_insufficient,
        escalation_id=escalation_id,
        escalation_reason=escalation_reason,
        injection_flagged=injection_flagged,
        model_used=llm_resp.model,
        provider=llm_resp.provider,
        is_demo=llm_resp.is_demo,
        latency_ms=llm_resp.latency_ms,
        token_usage={"input_tokens": llm_resp.input_tokens, "output_tokens": llm_resp.output_tokens},
        estimated_cost_usd=llm_resp.estimated_cost_usd,
    )
