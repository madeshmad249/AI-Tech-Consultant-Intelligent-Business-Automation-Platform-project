from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Any, Optional

import httpx
from sqlalchemy.orm import Session
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.config import settings
from app.models import Article, ArticleChunk, ArticleImage, IngestionManifestItem, IngestionRun
from ingestion.chunker import chunk_article
from ingestion.extractor import extract_article
from ingestion.seed_articles import OFFLINE_SEED_ARTICLES
from ingestion.sitemap import SitemapEntry, diff_manifest, fetch_and_parse_sitemap
from multimodal.vision import analyze_article_image
from retrieval.vector_store import VectorStore, compute_embedding


@retry(
    reraise=True,
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=0.8, min=1, max=6),
    retry=retry_if_exception_type((httpx.RequestError, httpx.HTTPStatusError)),
)
async def _fetch_article_html(client: httpx.AsyncClient, url: str) -> str:
    resp = await client.get(url, timeout=20.0, follow_redirects=True)
    resp.raise_for_status()
    return resp.text


async def run_ingestion_pipeline(
    db: Session,
    *,
    batch_size: int = 15,
    full_crawl: bool = False,
    resume_run_id: Optional[int] = None,
    source_mode: str = "auto",
    analyze_images: bool = True,
    sitemap_url: Optional[str] = None,
    trigger_type: str = "manual",
) -> IngestionRun:
    """Execute resumable, rate-limited, fault-isolated sitemap ingestion."""
    target_sitemap = sitemap_url or settings.sitemap_url
    vector_store = VectorStore()

    run: Optional[IngestionRun] = None
    already_processed_urls: set[str] = set()
    if resume_run_id is not None:
        run = db.query(IngestionRun).filter(IngestionRun.id == resume_run_id).first()
        if run:
            run.status = "running"
            run.trigger_type = "resume"
            done_items = (
                db.query(IngestionManifestItem)
                .filter(
                    IngestionManifestItem.run_id == run.id,
                    IngestionManifestItem.action.in_(["added", "updated", "unchanged"]),
                )
                .all()
            )
            already_processed_urls = {item.url.rstrip("/") for item in done_items}
            db.commit()

    if run is None:
        run = IngestionRun(
            trigger_type=trigger_type,
            source_mode=source_mode,
            status="running",
            started_at=datetime.now(timezone.utc),
        )
        db.add(run)
        db.commit()
        db.refresh(run)

    # Step 1: Load sitemap entries or fallback seed
    entries: list[SitemapEntry] = []
    seed_html_map: dict[str, str] = {}
    duplicates_skipped = 0
    resolved_mode = source_mode

    if source_mode == "offline_seed":
        entries = [SitemapEntry(url=item["url"], lastmod=item.get("lastmod")) for item in OFFLINE_SEED_ARTICLES]
        seed_html_map = {item["url"].rstrip("/"): item["html"] for item in OFFLINE_SEED_ARTICLES}
    else:
        try:
            sm_result = await fetch_and_parse_sitemap(target_sitemap)
            entries = sm_result.entries
            duplicates_skipped = sm_result.duplicate_urls_count
            resolved_mode = "live"
        except Exception as exc:
            if source_mode == "live":
                run.status = "failed"
                run.error_summary = f"Live sitemap fetch failed: {exc}"
                run.finished_at = datetime.now(timezone.utc)
                db.commit()
                return run
            # Auto mode falls back explicitly to built-in seed when network is unavailable
            resolved_mode = "offline_seed"
            entries = [SitemapEntry(url=item["url"], lastmod=item.get("lastmod")) for item in OFFLINE_SEED_ARTICLES]
            seed_html_map = {item["url"].rstrip("/"): item["html"] for item in OFFLINE_SEED_ARTICLES}
            run.error_summary = f"Live network unreachable ({exc}); used offline_seed fallback."

    run.source_mode = resolved_mode
    run.duplicate_urls_skipped = duplicates_skipped

    # Step 2: Diff manifest against DB
    existing_rows = db.query(Article).all()
    existing_map = {
        art.url.rstrip("/"): {
            "url": art.url,
            "sitemap_lastmod": art.sitemap_lastmod,
            "status": art.status,
            "content_hash": art.content_hash,
        }
        for art in existing_rows
    }
    diff = diff_manifest(entries, existing_map)

    # Deactivate removed articles (only when running full crawl or all seed entries present)
    if full_crawl or resolved_mode == "offline_seed":
        for rem in diff["removed"]:
            art = db.query(Article).filter(Article.url == rem.url).first()
            if art and art.status != "removed":
                art.status = "removed"
                for chk in art.chunks:
                    chk.is_active = False
                    vector_store.delete_chunk(chk.chunk_uid)
                run.removed_count += 1
                db.add(
                    IngestionManifestItem(
                        run_id=run.id,
                        url=rem.url,
                        action="removed",
                        sitemap_lastmod=rem.lastmod,
                    )
                )

    for unch in diff["unchanged"]:
        if unch.url.rstrip("/") not in already_processed_urls:
            run.unchanged_count += 1
            db.add(
                IngestionManifestItem(
                    run_id=run.id,
                    url=unch.url,
                    action="unchanged",
                    sitemap_lastmod=unch.lastmod,
                )
            )

    work_queue = [
        e for e in (diff["new"] + diff["modified"]) if e.url.rstrip("/") not in already_processed_urls
    ]
    if not full_crawl:
        work_queue = work_queue[:batch_size]

    run.total_urls = len(work_queue) + run.unchanged_count
    db.commit()

    delay_seconds = 1.0 / max(settings.ingestion_rate_limit_rps, 0.2)

    async with httpx.AsyncClient(headers={"User-Agent": "AITechConsultant-KnowledgeBrain/1.0"}) as client:
        for idx, entry in enumerate(work_queue):
            norm = entry.url.rstrip("/")
            try:
                if resolved_mode == "offline_seed" and norm in seed_html_map:
                    html = seed_html_map[norm]
                else:
                    if idx > 0:
                        await asyncio.sleep(delay_seconds)
                    html = await _fetch_article_html(client, entry.url)

                extracted = extract_article(html, entry.url, lastmod=entry.lastmod)
                existing_art = db.query(Article).filter(Article.url == entry.url).first()

                # Skip re-chunking if content hash is identical and active
                if existing_art and existing_art.content_hash == extracted.content_hash and existing_art.status == "active":
                    run.unchanged_count += 1
                    run.processed_count += 1
                    run.last_processed_url = entry.url
                    db.add(
                        IngestionManifestItem(
                            run_id=run.id,
                            url=entry.url,
                            action="unchanged",
                            sitemap_lastmod=entry.lastmod,
                        )
                    )
                    db.commit()
                    continue

                is_update = existing_art is not None
                if existing_art is None:
                    existing_art = Article(
                        url=entry.url,
                        title=extracted.title,
                        content_text=extracted.content_text,
                        headings=extracted.headings,
                        paragraphs=extracted.paragraphs,
                        tables=extracted.tables,
                        lists=extracted.lists,
                        steps=extracted.steps,
                        metadata_json=extracted.metadata,
                        content_hash=extracted.content_hash,
                        sitemap_lastmod=entry.lastmod,
                        status="active",
                    )
                    db.add(existing_art)
                    db.flush()
                else:
                    # Clean old chunks & images before replacing
                    for old_chk in existing_art.chunks:
                        vector_store.delete_chunk(old_chk.chunk_uid)
                    existing_art.chunks.clear()
                    existing_art.images.clear()
                    existing_art.title = extracted.title
                    existing_art.content_text = extracted.content_text
                    existing_art.headings = extracted.headings
                    existing_art.paragraphs = extracted.paragraphs
                    existing_art.tables = extracted.tables
                    existing_art.lists = extracted.lists
                    existing_art.steps = extracted.steps
                    existing_art.metadata_json = extracted.metadata
                    existing_art.content_hash = extracted.content_hash
                    existing_art.sitemap_lastmod = entry.lastmod
                    existing_art.status = "active"
                    existing_art.updated_at = datetime.now(timezone.utc)
                    db.flush()

                # Analyze images & store metadata
                image_refs_for_chunks: list[dict[str, Any]] = []
                vision_notes: list[str] = []
                if analyze_images and extracted.images:
                    for img in extracted.images[:5]:
                        img_meta = await analyze_article_image(
                            image_url=img.url,
                            alt_text=img.alt_text,
                            caption=img.caption,
                            article_title=extracted.title,
                            fetch_remote=(resolved_mode == "live"),
                        )
                        db.add(
                            ArticleImage(
                                article_id=existing_art.id,
                                image_url=img_meta["image_url"],
                                alt_text=img_meta["alt_text"],
                                caption=img_meta["caption"],
                                vision_description=img_meta["vision_description"],
                                visible_labels=img_meta["visible_labels"],
                                is_demo_analysis=img_meta["is_demo_analysis"],
                            )
                        )
                        image_refs_for_chunks.append(
                            {
                                "image_url": img_meta["image_url"],
                                "alt_text": img_meta["alt_text"],
                                "caption": img_meta["caption"],
                                "vision_description": img_meta["vision_description"],
                                "visible_labels": img_meta["visible_labels"],
                            }
                        )
                        if img_meta["visible_labels"] or img_meta["caption"]:
                            vision_notes.append(
                                f"Screenshot ({img_meta['image_url']}): {img_meta['vision_description']} "
                                f"Visible UI labels: {', '.join(img_meta['visible_labels'])}"
                            )

                augmented_text = extracted.content_text
                if vision_notes:
                    augmented_text += "\n\n## Visual Screenshot Guide\n" + "\n".join(vision_notes)

                chunks = chunk_article(
                    article_id=existing_art.id,
                    title=extracted.title,
                    url=existing_art.url,
                    content_text=augmented_text,
                    images=image_refs_for_chunks,
                )

                for chk in chunks:
                    emb = compute_embedding(chk.content)
                    db_chk = ArticleChunk(
                        chunk_uid=chk.chunk_uid,
                        article_id=existing_art.id,
                        article_title=chk.article_title,
                        article_url=chk.article_url,
                        section=chk.section,
                        chunk_index=chk.chunk_index,
                        content=chk.content,
                        image_references=chk.image_references,
                        embedding=emb,
                        is_active=True,
                    )
                    db.add(db_chk)
                    vector_store.upsert_chunk(
                        chunk_uid=chk.chunk_uid,
                        content=chk.content,
                        embedding=emb,
                        metadata={
                            "article_id": existing_art.id,
                            "article_title": chk.article_title,
                            "article_url": chk.article_url,
                            "section": chk.section,
                        },
                    )

                if is_update:
                    run.updated_count += 1
                    action = "updated"
                else:
                    run.added_count += 1
                    action = "added"

                run.processed_count += 1
                run.last_processed_url = entry.url
                db.add(
                    IngestionManifestItem(
                        run_id=run.id,
                        url=entry.url,
                        action=action,
                        sitemap_lastmod=entry.lastmod,
                    )
                )
                db.commit()

            except Exception as page_exc:
                # Isolate individual page failures without halting the crawl
                db.rollback()
                run.failed_count += 1
                run.processed_count += 1
                run.last_processed_url = entry.url
                db.add(
                    IngestionManifestItem(
                        run_id=run.id,
                        url=entry.url,
                        action="failed",
                        sitemap_lastmod=entry.lastmod,
                        error_message=str(page_exc)[:500],
                    )
                )
                db.commit()

    run.status = "completed" if run.failed_count == 0 else "partial"
    run.finished_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(run)
    return run
