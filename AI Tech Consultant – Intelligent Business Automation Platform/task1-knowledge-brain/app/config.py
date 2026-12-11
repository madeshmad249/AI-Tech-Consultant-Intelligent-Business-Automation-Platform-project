from __future__ import annotations

import os
from pathlib import Path
from pydantic_settings import BaseSettings

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = ROOT_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)


class Settings(BaseSettings):
    service_name: str = "task1-knowledge-brain"
    port: int = int(os.getenv("TASK1_PORT", "8001"))
    database_url: str = os.getenv("DATABASE_URL", "") or f"sqlite:///{(DATA_DIR / 'knowledge_brain.db').as_posix()}"
    chroma_persist_dir: str = os.getenv("CHROMA_PERSIST_DIR", str(DATA_DIR / "chroma"))
    sitemap_url: str = os.getenv(
        "SITEMAP_URL", "https://support.brilliantdirectories.com/support/sitemap.xml"
    )
    ingestion_batch_size: int = int(os.getenv("INGESTION_BATCH_SIZE", "15"))
    ingestion_rate_limit_rps: float = float(os.getenv("INGESTION_RATE_LIMIT_RPS", "2.0"))
    daily_sync_cron_hour: int = int(os.getenv("DAILY_SYNC_CRON_HOUR", "2"))
    daily_sync_cron_minute: int = int(os.getenv("DAILY_SYNC_CRON_MINUTE", "0"))
    claude_primary_model: str = os.getenv("CLAUDE_PRIMARY_MODEL", "claude-sonnet-4-20250514")
    claude_fast_model: str = os.getenv("CLAUDE_FAST_MODEL", "claude-3-5-haiku-20241022")
    claude_vision_model: str = os.getenv("CLAUDE_VISION_MODEL", "claude-sonnet-4-20250514")
    internal_api_key: str = os.getenv("INTERNAL_API_KEY", "dev-internal-key-change-me")


settings = Settings()
