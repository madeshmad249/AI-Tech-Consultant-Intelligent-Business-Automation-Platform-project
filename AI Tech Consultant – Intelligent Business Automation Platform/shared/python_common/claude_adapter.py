import base64
import json
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Optional


# Approximate public Anthropic pricing per 1M tokens (USD) for cost estimation
MODEL_PRICING_PER_1M: dict[str, dict[str, float]] = {
    "claude-sonnet-4-20250514": {"input": 3.00, "output": 15.00},
    "claude-3-7-sonnet-20250219": {"input": 3.00, "output": 15.00},
    "claude-3-5-sonnet-20241022": {"input": 3.00, "output": 15.00},
    "claude-3-5-haiku-20241022": {"input": 0.80, "output": 4.00},
    "claude-3-haiku-20240307": {"input": 0.25, "output": 1.25},
}


@dataclass
class LLMResponse:
    text: str
    model: str
    provider: str  # "anthropic" or "demo-fallback"
    is_demo: bool
    input_tokens: int
    output_tokens: int
    latency_ms: float
    estimated_cost_usd: float
    raw_metadata: dict[str, Any] = field(default_factory=dict)


def estimate_cost_usd(model: str, input_tokens: int, output_tokens: int, is_demo: bool) -> float:
    if is_demo:
        return 0.0
    pricing = MODEL_PRICING_PER_1M.get(model, {"input": 3.00, "output": 15.00})
    return round((input_tokens / 1_000_000) * pricing["input"] + (output_tokens / 1_000_000) * pricing["output"], 6)


class ClaudeAdapter:
    """Unified adapter supporting live Anthropic Claude models and explicit Demo Mode."""

    def __init__(self, default_model: Optional[str] = None) -> None:
        self.api_key = os.getenv("ANTHROPIC_API_KEY", "").strip()
        self.llm_mode = os.getenv("LLM_MODE", "auto").strip().lower()
        self.default_model = default_model or os.getenv("CLAUDE_PRIMARY_MODEL", "claude-sonnet-4-20250514")
        self.timeout_seconds = float(os.getenv("LLM_TIMEOUT_SECONDS", "45"))
        self.max_tokens = int(os.getenv("LLM_MAX_TOKENS", "2048"))

    @property
    def is_live_enabled(self) -> bool:
        if self.llm_mode == "demo":
            return False
        return bool(self.api_key and not self.api_key.startswith("your-"))

    def complete(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        model: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: float = 0.2,
        demo_builder: Optional[Callable[[str], str]] = None,
    ) -> LLMResponse:
        chosen_model = model or self.default_model
        start = time.perf_counter()

        if self.is_live_enabled:
            try:
                import anthropic

                client = anthropic.Anthropic(api_key=self.api_key, timeout=self.timeout_seconds)
                message = client.messages.create(
                    model=chosen_model,
                    max_tokens=max_tokens or self.max_tokens,
                    temperature=temperature,
                    system=system_prompt,
                    messages=[{"role": "user", "content": user_prompt}],
                )
                text_parts = [block.text for block in message.content if getattr(block, "type", "") == "text"]
                text = "\n".join(text_parts).strip()
                in_tok = int(getattr(message.usage, "input_tokens", 0))
                out_tok = int(getattr(message.usage, "output_tokens", 0))
                latency_ms = round((time.perf_counter() - start) * 1000, 2)
                return LLMResponse(
                    text=text,
                    model=chosen_model,
                    provider="anthropic",
                    is_demo=False,
                    input_tokens=in_tok,
                    output_tokens=out_tok,
                    latency_ms=latency_ms,
                    estimated_cost_usd=estimate_cost_usd(chosen_model, in_tok, out_tok, False),
                )
            except Exception as exc:
                # Fall back explicitly if live call errors only when mode == auto?
                # Better: surface error metadata clearly in demo fallback if auto, or raise if strictly live.
                if self.llm_mode == "live":
                    raise
                fallback_text = demo_builder(chosen_model) if demo_builder else json.dumps(
                    {"demo_mode": True, "error": str(exc), "note": "Live Claude call failed; demo fallback used."}
                )
                latency_ms = round((time.perf_counter() - start) * 1000, 2)
                return LLMResponse(
                    text=fallback_text,
                    model=f"demo-fallback ({chosen_model})",
                    provider="demo-fallback",
                    is_demo=True,
                    input_tokens=max(1, len(user_prompt) // 4),
                    output_tokens=max(1, len(fallback_text) // 4),
                    latency_ms=latency_ms,
                    estimated_cost_usd=0.0,
                    raw_metadata={"fallback_reason": str(exc)},
                )

        # Explicit Demo Mode (no API key configured or LLM_MODE=demo)
        fallback_text = demo_builder(chosen_model) if demo_builder else json.dumps(
            {
                "demo_mode": True,
                "requested_model": chosen_model,
                "note": "ANTHROPIC_API_KEY not set; deterministic demo mode response.",
            }
        )
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        return LLMResponse(
            text=fallback_text,
            model=f"demo-fallback ({chosen_model})",
            provider="demo-fallback",
            is_demo=True,
            input_tokens=max(1, (len(system_prompt) + len(user_prompt)) // 4),
            output_tokens=max(1, len(fallback_text) // 4),
            latency_ms=latency_ms,
            estimated_cost_usd=0.0,
            raw_metadata={"reason": "ANTHROPIC_API_KEY missing or LLM_MODE=demo"},
        )

    def analyze_image(
        self,
        *,
        image_bytes: bytes,
        media_type: str,
        system_prompt: str,
        user_prompt: str,
        model: Optional[str] = None,
        demo_description: Optional[str] = None,
    ) -> LLMResponse:
        chosen_model = model or os.getenv("CLAUDE_VISION_MODEL", self.default_model)
        start = time.perf_counter()

        if self.is_live_enabled and image_bytes:
            try:
                import anthropic

                client = anthropic.Anthropic(api_key=self.api_key, timeout=self.timeout_seconds)
                encoded = base64.b64encode(image_bytes).decode("utf-8")
                message = client.messages.create(
                    model=chosen_model,
                    max_tokens=1024,
                    system=system_prompt,
                    messages=[
                        {
                            "role": "user",
                            "content": [
                                {
                                    "type": "image",
                                    "source": {"type": "base64", "media_type": media_type, "data": encoded},
                                },
                                {"type": "text", "text": user_prompt},
                            ],
                        }
                    ],
                )
                text_parts = [block.text for block in message.content if getattr(block, "type", "") == "text"]
                text = "\n".join(text_parts).strip()
                in_tok = int(getattr(message.usage, "input_tokens", 0))
                out_tok = int(getattr(message.usage, "output_tokens", 0))
                latency_ms = round((time.perf_counter() - start) * 1000, 2)
                return LLMResponse(
                    text=text,
                    model=chosen_model,
                    provider="anthropic",
                    is_demo=False,
                    input_tokens=in_tok,
                    output_tokens=out_tok,
                    latency_ms=latency_ms,
                    estimated_cost_usd=estimate_cost_usd(chosen_model, in_tok, out_tok, False),
                )
            except Exception as exc:
                if self.llm_mode == "live":
                    raise
                text = demo_description or json.dumps({"demo_mode": True, "error": str(exc)})
                return LLMResponse(
                    text=text,
                    model=f"demo-fallback ({chosen_model})",
                    provider="demo-fallback",
                    is_demo=True,
                    input_tokens=120,
                    output_tokens=max(1, len(text) // 4),
                    latency_ms=round((time.perf_counter() - start) * 1000, 2),
                    estimated_cost_usd=0.0,
                    raw_metadata={"fallback_reason": str(exc)},
                )

        text = demo_description or json.dumps(
            {
                "demo_mode": True,
                "description": "Demo mode image metadata analysis (no live Claude Vision call).",
                "visible_labels": [],
                "unclear_regions": ["Live vision analysis requires ANTHROPIC_API_KEY"],
            }
        )
        return LLMResponse(
            text=text,
            model=f"demo-fallback ({chosen_model})",
            provider="demo-fallback",
            is_demo=True,
            input_tokens=120,
            output_tokens=max(1, len(text) // 4),
            latency_ms=round((time.perf_counter() - start) * 1000, 2),
            estimated_cost_usd=0.0,
            raw_metadata={"reason": "ANTHROPIC_API_KEY missing or LLM_MODE=demo"},
        )
