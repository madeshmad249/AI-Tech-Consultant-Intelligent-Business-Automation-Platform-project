from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.kb_client import KnowledgeBrainClient
from shared.python_common.claude_adapter import ClaudeAdapter
from shared.python_common.prompt_manager import PromptManager


def _classify_from_kb(req: dict[str, Any], kb_result: dict[str, Any]) -> dict[str, Any]:
    desc_lower = req["description"].lower()
    kb_available = kb_result.get("kb_available", False)
    insufficient = kb_result.get("insufficient_evidence", True)
    citations = kb_result.get("citations", [])
    kb_answer = kb_result.get("answer", "")
    combined_kb = (kb_answer + " " + " ".join(c.get("excerpt", "") for c in citations)).lower()

    if not kb_available or insufficient or not citations:
        return {
            "feasibility_classification": "needs_clarification",
            "existing_solution": "Knowledge Brain evidence insufficient or service unavailable; requires manual technical verification (missing docs do not imply impossible).",
            "evidence": citations[:3],
            "kb_available": kb_available,
        }

    # Check if custom development / limitation is explicitly indicated in KB or requirement
    if any(k in desc_lower for k in ("split payout", "stripe connect", "fedex", "shipping rate", "ajax", "multi-select", "whatsapp", "sms", "ios app")):
        if "custom" in combined_kb or "not native" in combined_kb or "external" in combined_kb or "require" in combined_kb:
            return {
                "feasibility_classification": "potential_custom_development",
                "existing_solution": f"Requires custom widget/middleware or external API integration per KB evidence ({citations[0]['article_title']}).",
                "evidence": citations[:3],
                "kb_available": kb_available,
            }
        return {
            "feasibility_classification": "existing_feature_with_limitations",
            "existing_solution": f"Partially supported via {citations[0]['article_title']}; check documented limits before committing.",
            "evidence": citations[:3],
            "kb_available": kb_available,
        }

    if any(k in combined_kb for k in ("native", "built-in", "admin dashboard", "toolbox", "finance >", "settings >", "emails >", "webhooks")):
        if any(k in desc_lower for k in ("custom", "overhaul", "cramped", "sync")):
            return {
                "feasibility_classification": "existing_feature_with_limitations",
                "existing_solution": f"Core capability exists in {citations[0]['article_title']}; minor styling/config extensions may be needed.",
                "evidence": citations[:3],
                "kb_available": kb_available,
            }
        return {
            "feasibility_classification": "existing_configuration",
            "existing_solution": f"Supported natively via configuration documented in {citations[0]['article_title']}.",
            "evidence": citations[:3],
            "kb_available": kb_available,
        }

    return {
        "feasibility_classification": "existing_feature_with_limitations",
        "existing_solution": f"Related documentation found in {citations[0]['article_title']}; verify edge cases.",
        "evidence": citations[:3],
        "kb_available": kb_available,
    }


def run_feasibility_agent(
    *,
    requirements: list[dict[str, Any]],
    kb_client: KnowledgeBrainClient,
    model: str | None = None,
) -> dict[str, Any]:
    """Agent 2: Check every requirement against Task 1 Knowledge Brain REST API."""
    prompt_cfg = PromptManager().get_active_prompt("task3_feasibility_agent")
    adapter = ClaudeAdapter(default_model=model or prompt_cfg.get("model"))

    assessed: list[dict[str, Any]] = []
    kb_calls = 0
    kb_online = True

    for req in requirements:
        kb_res = kb_client.query(f"Brilliant Directories support for: {req['description']}", top_k=3)
        kb_calls += 1
        if not kb_res.get("kb_available", False):
            kb_online = False

        baseline = _classify_from_kb(req, kb_res)

        if adapter.is_live_enabled and kb_res.get("kb_available"):
            user_prompt = (
                f"Requirement: {req['description']}\n"
                f"Knowledge Brain Answer: {kb_res.get('answer', '')}\n"
                f"Citations: {json.dumps(kb_res.get('citations', [])[:3])}\n"
                'Classify strictly as JSON: {"feasibility_classification": "existing_configuration|existing_feature_with_limitations|potential_custom_development|needs_clarification", "existing_solution": "..."}'
            )
            llm_resp = adapter.complete(
                system_prompt=prompt_cfg["system_prompt"],
                user_prompt=user_prompt,
                model=model,
                demo_builder=lambda _m: json.dumps(baseline),
            )
            if not llm_resp.is_demo:
                try:
                    raw = llm_resp.text.strip().strip("`").lstrip("json").strip()
                    parsed = json.loads(raw)
                    if parsed.get("feasibility_classification"):
                        baseline["feasibility_classification"] = parsed["feasibility_classification"]
                        baseline["existing_solution"] = parsed.get("existing_solution", baseline["existing_solution"])
                except Exception:
                    pass

        assessed.append(
            {
                **req,
                "feasibility_classification": baseline["feasibility_classification"],
                "existing_solution": baseline["existing_solution"],
                "feasibility_evidence": baseline["evidence"],
            }
        )

    return {
        "requirements": assessed,
        "kb_calls": kb_calls,
        "kb_online": kb_online,
    }
