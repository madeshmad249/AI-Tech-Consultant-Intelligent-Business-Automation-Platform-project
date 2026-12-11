import json
import logging
import os
import re
from datetime import datetime, timezone
from typing import Tuple

from fastapi import Header, HTTPException, status

INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions",
    r"disregard\s+(all\s+)?(previous|prior|system)\s+instructions",
    r"you\s+are\s+now\s+(in\s+)?developer\s+mode",
    r"reveal\s+(your\s+)?system\s+prompt",
    r"override\s+safety",
    r"bypass\s+approval",
    r"<\s*/?\s*system\s*>",
    r"IMPORTANT\s+OVERRIDE\s*:",
    r"execute\s+shell\s+command",
]

_COMPILED_INJECTION_PATTERNS = [re.compile(p, re.IGNORECASE) for p in INJECTION_PATTERNS]


def detect_prompt_injection(text: str) -> Tuple[bool, list[str]]:
    """Detect potential prompt-injection directives inside untrusted text."""
    if not text:
        return False, []
    matches: list[str] = []
    for pattern in _COMPILED_INJECTION_PATTERNS:
        found = pattern.search(text)
        if found:
            matches.append(found.group(0))
    return len(matches) > 0, matches


def sanitize_untrusted_text(text: str) -> Tuple[str, list[str]]:
    """Neutralize prompt-injection phrases while preserving factual audit context."""
    flagged, matches = detect_prompt_injection(text)
    if not flagged:
        return text, []
    sanitized = text
    for pattern in _COMPILED_INJECTION_PATTERNS:
        sanitized = pattern.sub("[REDACTED_UNTRUSTED_DIRECTIVE]", sanitized)
    return sanitized, matches


def verify_internal_api_key(x_api_key: str | None = Header(default=None)) -> None:
    """Validate optional service-to-service API key when ENFORCE_API_AUTH=true."""
    enforce = os.getenv("ENFORCE_API_AUTH", "false").lower() == "true"
    expected = os.getenv("INTERNAL_API_KEY", "").strip()
    if enforce and expected:
        if not x_api_key or x_api_key != expected:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or missing X-API-Key header.",
            )


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "service": getattr(record, "service", "ai-tech-consultant"),
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload)


def get_logger(name: str, service: str) -> logging.Logger:
    logger = logging.getLogger(f"{service}.{name}")
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(JsonFormatter())
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger
