from __future__ import annotations

from typing import Any
import httpx
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.config import settings


class KnowledgeBrainClient:
    """REST client calling Task 1 Knowledge Brain API (never duplicates retrieval locally)."""

    def __init__(self, base_url: str | None = None, api_key: str | None = None) -> None:
        self.base_url = (base_url or settings.task1_url).rstrip("/")
        self.api_key = api_key or settings.internal_api_key

    def query(self, question: str, top_k: int = 4) -> dict[str, Any]:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["X-API-Key"] = self.api_key
        try:
            with httpx.Client(timeout=3.0) as client:
                resp = client.post(
                    f"{self.base_url}/query",
                    json={"question": question, "top_k": top_k, "auto_escalate": False},
                    headers=headers,
                )
                resp.raise_for_status()
                data = resp.json()
                data["kb_available"] = True
                return data
        except Exception as exc:
            return {
                "kb_available": False,
                "answer": "",
                "citations": [],
                "insufficient_evidence": True,
                "confidence": 0.0,
                "error": str(exc),
            }
