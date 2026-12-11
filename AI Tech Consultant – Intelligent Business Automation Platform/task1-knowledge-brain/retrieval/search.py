from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Any

from sqlalchemy.orm import Session

from app.models import ArticleChunk, KnowledgeRecord
from retrieval.vector_store import VectorStore, compute_embedding, cosine_similarity
from shared.python_common.security import sanitize_untrusted_text

_WORD_RE = re.compile(r"[a-z0-9]{2,}")
_STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "are", "how", "can",
    "what", "where", "when", "does", "you", "your", "into", "using", "have",
}


@dataclass
class RetrievedEvidence:
    chunk_uid: str
    article_id: int | None
    article_title: str
    article_url: str
    section: str
    content: str
    image_references: list[dict[str, Any]]
    semantic_score: float
    keyword_score: float
    combined_score: float
    is_approved_record: bool = False


def extract_keywords(text: str) -> list[str]:
    return [w for w in _WORD_RE.findall(text.lower()) if w not in _STOPWORDS]


def _bm25_like_score(query_tokens: list[str], doc_text: str, title: str) -> float:
    if not query_tokens:
        return 0.0
    doc_lower = doc_text.lower()
    title_lower = title.lower()
    doc_words = _WORD_RE.findall(doc_lower)
    doc_len = max(1, len(doc_words))
    freq_map: dict[str, int] = {}
    for w in doc_words:
        freq_map[w] = freq_map.get(w, 0) + 1

    score = 0.0
    unique_q = set(query_tokens)
    matched = 0
    for qt in unique_q:
        tf = freq_map.get(qt, 0)
        if tf > 0:
            matched += 1
            # Saturated TF term
            score += (tf * 2.2) / (tf + 1.2 * (0.25 + 0.75 * (doc_len / 180.0)))
        if qt in title_lower:
            score += 0.65

    coverage = matched / len(unique_q)
    return min(1.0, (score / max(1.0, len(unique_q) * 1.4)) * (0.4 + 0.6 * coverage))


def hybrid_search(
    db: Session,
    query: str,
    *,
    top_k: int = 5,
    mode: str = "hybrid",
    use_rerank: bool = True,
) -> tuple[list[RetrievedEvidence], bool]:
    """Perform semantic, keyword, or hybrid retrieval with optional reranking and injection sanitization."""
    query_tokens = extract_keywords(query)
    q_emb = compute_embedding(query)

    # Pull active chunks from DB + optional ChromaDB acceleration
    chroma_scores: dict[str, float] = {}
    if mode in ("semantic", "hybrid"):
        vs = VectorStore()
        for hit in vs.query(q_emb, top_k=max(top_k * 4, 20)):
            chroma_scores[hit["chunk_uid"]] = hit["semantic_score"]

    active_chunks = db.query(ArticleChunk).filter(ArticleChunk.is_active.is_(True)).all()
    approved_records = db.query(KnowledgeRecord).all()

    candidates: list[RetrievedEvidence] = []
    any_injection_detected = False

    for chk in active_chunks:
        sanitized_content, inj_matches = sanitize_untrusted_text(chk.content)
        if inj_matches:
            any_injection_detected = True

        sem_score = chroma_scores.get(chk.chunk_uid)
        if sem_score is None:
            sem_score = max(0.0, cosine_similarity(q_emb, chk.embedding or []))

        kw_score = _bm25_like_score(query_tokens, sanitized_content, chk.article_title)

        if mode == "semantic":
            combined = sem_score
        elif mode == "keyword":
            combined = kw_score
        else:
            combined = 0.45 * sem_score + 0.55 * kw_score

        if use_rerank and query_tokens:
            # Boost exact phrase or multi-keyword co-occurrence
            lower_c = sanitized_content.lower()
            exact_hits = sum(1 for qt in set(query_tokens) if qt in lower_c)
            if exact_hits >= 2:
                combined = min(1.0, combined + 0.08 * min(exact_hits, 4) / 4.0)

        candidates.append(
            RetrievedEvidence(
                chunk_uid=chk.chunk_uid,
                article_id=chk.article_id,
                article_title=chk.article_title,
                article_url=chk.article_url,
                section=chk.section,
                content=sanitized_content,
                image_references=chk.image_references or [],
                semantic_score=round(sem_score, 4),
                keyword_score=round(kw_score, 4),
                combined_score=round(combined, 4),
                is_approved_record=False,
            )
        )

    # Also search human-approved escalated knowledge records
    for rec in approved_records:
        full_txt = f"Approved Expert Answer (v{rec.version})\nQuestion: {rec.question}\nAnswer: {rec.approved_answer}"
        rec_emb = compute_embedding(full_txt)
        sem_score = max(0.0, cosine_similarity(q_emb, rec_emb))
        kw_score = _bm25_like_score(query_tokens, full_txt, rec.question)
        combined = (
            sem_score if mode == "semantic" else kw_score if mode == "keyword" else 0.4 * sem_score + 0.6 * kw_score
        )
        # Slight priority boost for human-verified approved knowledge
        if kw_score > 0.2:
            combined = min(1.0, combined + 0.06)
        candidates.append(
            RetrievedEvidence(
                chunk_uid=f"approved-record-{rec.id}-v{rec.version}",
                article_id=None,
                article_title=f"Expert Approved Knowledge #{rec.id} (v{rec.version})",
                article_url=f"internal://knowledge-record/{rec.id}",
                section="Verified Escalation Resolution",
                content=full_txt,
                image_references=[],
                semantic_score=round(sem_score, 4),
                keyword_score=round(kw_score, 4),
                combined_score=round(combined, 4),
                is_approved_record=True,
            )
        )

    candidates.sort(key=lambda c: c.combined_score, reverse=True)
    return candidates[:top_k], any_injection_detected
