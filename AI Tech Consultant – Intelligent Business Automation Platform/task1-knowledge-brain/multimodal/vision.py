from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import httpx

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from shared.python_common.claude_adapter import ClaudeAdapter
from shared.python_common.prompt_manager import PromptManager


async def analyze_article_image(
    image_url: str,
    alt_text: str,
    caption: str,
    article_title: str,
    fetch_remote: bool = True,
) -> dict[str, Any]:
    """Retrieve screenshot and analyze visible UI labels, buttons, and settings via Claude Vision."""
    adapter = ClaudeAdapter()
    prompt_cfg = PromptManager().get_active_prompt("task1_vision_caption")

    image_bytes = b""
    media_type = "image/png"

    if fetch_remote and adapter.is_live_enabled:
        try:
            async with httpx.AsyncClient(timeout=12.0, follow_redirects=True) as client:
                resp = await client.get(image_url)
                resp.raise_for_status()
                ctype = resp.headers.get("content-type", "image/png").split(";")[0].strip().lower()
                if ctype in ("image/png", "image/jpeg", "image/webp", "image/gif"):
                    media_type = ctype
                    if len(resp.content) <= 4 * 1024 * 1024:
                        image_bytes = resp.content
        except Exception:
            image_bytes = b""

    demo_desc = json.dumps(
        {
            "description": (
                f"Screenshot from '{article_title}'. "
                + (f"Alt text: '{alt_text}'. " if alt_text else "")
                + (f"Caption: '{caption}'. " if caption else "")
                + "Live visual pixel inspection unavailable in demo mode; no UI details invented."
            ).strip(),
            "visible_labels": [lbl for lbl in [alt_text, caption] if lbl],
            "unclear_regions": ["Full image inspection requires live Claude Vision API key"],
        }
    )

    user_prompt = (
        f"Article: {article_title}\n"
        f"Image URL: {image_url}\n"
        f"Alt text: {alt_text or 'N/A'}\n"
        f"Caption: {caption or 'N/A'}\n"
        "Extract ONLY clearly visible interface labels, buttons, menu paths, settings, and instructions as JSON "
        'with keys: "description", "visible_labels" (list of strings), "unclear_regions" (list of strings).'
    )

    llm_resp = adapter.analyze_image(
        image_bytes=image_bytes,
        media_type=media_type,
        system_prompt=prompt_cfg["system_prompt"],
        user_prompt=user_prompt,
        model=prompt_cfg.get("model"),
        demo_description=demo_desc,
    )

    parsed: dict[str, Any] = {}
    try:
        parsed = json.loads(llm_resp.text)
    except Exception:
        parsed = {"description": llm_resp.text, "visible_labels": [alt_text] if alt_text else []}

    return {
        "image_url": image_url,
        "alt_text": alt_text,
        "caption": caption,
        "vision_description": parsed.get("description", llm_resp.text),
        "visible_labels": parsed.get("visible_labels", []),
        "is_demo_analysis": llm_resp.is_demo,
    }
