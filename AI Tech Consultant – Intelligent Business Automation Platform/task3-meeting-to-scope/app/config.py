from __future__ import annotations

import os
from pathlib import Path
from pydantic_settings import BaseSettings

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = ROOT_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)


class Settings(BaseSettings):
    service_name: str = "task3-meeting-to-scope"
    port: int = int(os.getenv("TASK3_PORT", "8003"))
    database_url: str = os.getenv("TASK3_DATABASE_URL", "") or os.getenv("DATABASE_URL", "") or f"sqlite:///{(DATA_DIR / 'meeting_scope.db').as_posix()}"
    task1_url: str = os.getenv("TASK1_URL", "http://127.0.0.1:8001")
    internal_api_key: str = os.getenv("INTERNAL_API_KEY", "dev-internal-key-change-me")
    default_hourly_rate: float = float(os.getenv("DEFAULT_HOURLY_RATE", "150"))
    default_currency: str = os.getenv("DEFAULT_CURRENCY", "USD")
    max_upload_mb: int = int(os.getenv("MAX_UPLOAD_MB", "10"))
    claude_primary_model: str = os.getenv("CLAUDE_PRIMARY_MODEL", "claude-sonnet-4-20250514")


settings = Settings()
