from __future__ import annotations

from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import relationship

from app.db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Article(Base):
    __tablename__ = "kb_articles"

    id = Column(Integer, primary_key=True, index=True)
    url = Column(String(1024), unique=True, nullable=False, index=True)
    title = Column(String(512), nullable=False)
    content_text = Column(Text, nullable=False)
    headings = Column(JSON, default=list)
    paragraphs = Column(JSON, default=list)
    tables = Column(JSON, default=list)
    lists = Column(JSON, default=list)
    steps = Column(JSON, default=list)
    metadata_json = Column(JSON, default=dict)
    content_hash = Column(String(128), nullable=False, index=True)
    sitemap_lastmod = Column(String(128), nullable=True)
    status = Column(String(32), default="active", index=True)  # active | removed | error
    ingested_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    chunks = relationship("ArticleChunk", back_populates="article", cascade="all, delete-orphan")
    images = relationship("ArticleImage", back_populates="article", cascade="all, delete-orphan")


class ArticleImage(Base):
    __tablename__ = "kb_article_images"

    id = Column(Integer, primary_key=True, index=True)
    article_id = Column(Integer, ForeignKey("kb_articles.id", ondelete="CASCADE"), nullable=False)
    image_url = Column(String(1024), nullable=False)
    alt_text = Column(String(512), default="")
    caption = Column(Text, default="")
    vision_description = Column(Text, default="")
    visible_labels = Column(JSON, default=list)
    is_demo_analysis = Column(Boolean, default=True)
    analyzed_at = Column(DateTime(timezone=True), default=utcnow)

    article = relationship("Article", back_populates="images")


class ArticleChunk(Base):
    __tablename__ = "kb_article_chunks"

    id = Column(Integer, primary_key=True, index=True)
    chunk_uid = Column(String(128), unique=True, nullable=False, index=True)
    article_id = Column(Integer, ForeignKey("kb_articles.id", ondelete="CASCADE"), nullable=False)
    article_title = Column(String(512), nullable=False)
    article_url = Column(String(1024), nullable=False)
    section = Column(String(512), default="Overview")
    chunk_index = Column(Integer, default=0)
    content = Column(Text, nullable=False)
    image_references = Column(JSON, default=list)
    embedding = Column(JSON, default=list)
    is_active = Column(Boolean, default=True, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    article = relationship("Article", back_populates="chunks")


class IngestionRun(Base):
    __tablename__ = "kb_ingestion_runs"

    id = Column(Integer, primary_key=True, index=True)
    trigger_type = Column(String(64), default="manual")  # manual | scheduled | resume
    source_mode = Column(String(64), default="live")  # live | offline_seed
    status = Column(String(32), default="running")  # running | completed | partial | failed
    total_urls = Column(Integer, default=0)
    processed_count = Column(Integer, default=0)
    added_count = Column(Integer, default=0)
    updated_count = Column(Integer, default=0)
    unchanged_count = Column(Integer, default=0)
    removed_count = Column(Integer, default=0)
    failed_count = Column(Integer, default=0)
    duplicate_urls_skipped = Column(Integer, default=0)
    last_processed_url = Column(String(1024), nullable=True)
    error_summary = Column(Text, nullable=True)
    started_at = Column(DateTime(timezone=True), default=utcnow)
    finished_at = Column(DateTime(timezone=True), nullable=True)


class IngestionManifestItem(Base):
    __tablename__ = "kb_ingestion_manifest"

    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(Integer, ForeignKey("kb_ingestion_runs.id", ondelete="CASCADE"), nullable=False)
    url = Column(String(1024), nullable=False, index=True)
    action = Column(String(32), nullable=False)  # added | updated | unchanged | removed | failed | pending
    sitemap_lastmod = Column(String(128), nullable=True)
    error_message = Column(Text, nullable=True)
    processed_at = Column(DateTime(timezone=True), default=utcnow)


class EscalationTicket(Base):
    __tablename__ = "kb_escalations"

    id = Column(Integer, primary_key=True, index=True)
    question = Column(Text, nullable=False)
    available_evidence = Column(JSON, default=list)
    reason = Column(String(512), nullable=False)
    status = Column(String(32), default="open", index=True)  # open | resolved
    created_by = Column(String(128), default="rag-pipeline")
    created_at = Column(DateTime(timezone=True), default=utcnow)
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    resolved_by = Column(String(128), nullable=True)


class KnowledgeRecord(Base):
    __tablename__ = "kb_approved_records"

    id = Column(Integer, primary_key=True, index=True)
    escalation_id = Column(Integer, ForeignKey("kb_escalations.id", ondelete="SET NULL"), nullable=True)
    question = Column(Text, nullable=False)
    approved_answer = Column(Text, nullable=False)
    version = Column(Integer, default=1)
    approved_by = Column(String(128), nullable=False)
    source_notes = Column(Text, default="")
    created_at = Column(DateTime(timezone=True), default=utcnow)


class QueryLog(Base):
    __tablename__ = "kb_query_logs"

    id = Column(Integer, primary_key=True, index=True)
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    confidence = Column(Float, default=0.0)
    insufficient_evidence = Column(Boolean, default=False)
    model_used = Column(String(128), nullable=False)
    is_demo = Column(Boolean, default=True)
    latency_ms = Column(Float, default=0.0)
    input_tokens = Column(Integer, default=0)
    output_tokens = Column(Integer, default=0)
    estimated_cost_usd = Column(Float, default=0.0)
    citations = Column(JSON, default=list)
    injection_detected = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)
