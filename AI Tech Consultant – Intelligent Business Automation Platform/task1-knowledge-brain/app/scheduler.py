from __future__ import annotations

import asyncio
from typing import Optional

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from app.config import settings
from app.db import SessionLocal
from ingestion.pipeline import run_ingestion_pipeline

scheduler = AsyncIOScheduler()


async def _daily_sync_job() -> None:
    db = SessionLocal()
    try:
        await run_ingestion_pipeline(
            db,
            batch_size=settings.ingestion_batch_size,
            full_crawl=True,
            source_mode="auto",
            analyze_images=True,
            trigger_type="scheduled",
        )
    finally:
        db.close()


def start_scheduler() -> None:
    if scheduler.running:
        return
    scheduler.add_job(
        _daily_sync_job,
        trigger=CronTrigger(hour=settings.daily_sync_cron_hour, minute=settings.daily_sync_cron_minute),
        id="daily_sitemap_sync",
        replace_existing=True,
    )
    scheduler.start()


def stop_scheduler() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)


def get_next_run_iso() -> Optional[str]:
    job = scheduler.get_job("daily_sitemap_sync")
    if job and job.next_run_time:
        return job.next_run_time.isoformat()
    return None
