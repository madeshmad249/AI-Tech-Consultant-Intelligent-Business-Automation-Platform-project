from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from shared.python_common.claude_adapter import ClaudeAdapter
from shared.python_common.prompt_manager import PromptManager

FEASIBILITY_HOUR_BANDS = {
    "existing_configuration": (2.0, 4.0, 6.0, "High"),
    "existing_feature_with_limitations": (6.0, 10.0, 16.0, "Medium"),
    "potential_custom_development": (14.0, 22.0, 34.0, "Low"),
    "needs_clarification": (8.0, 14.0, 24.0, "Low"),
}


def run_estimation_agent(
    *,
    assessed_requirements: list[dict[str, Any]],
    hourly_rate: float = 150.0,
    currency: str = "USD",
    model: str | None = None,
) -> dict[str, Any]:
    """Agent 4: Break active requirements into Low/Likely/High engineering hour estimates."""
    tasks: list[dict[str, Any]] = []
    active_reqs = [r for r in assessed_requirements if r.get("status") not in ("removed", "out_of_scope")]

    for idx, req in enumerate(active_reqs, start=1):
        cls_name = req.get("feasibility_classification", "needs_clarification")
        low, likely, high, conf = FEASIBILITY_HOUR_BANDS.get(cls_name, (6.0, 12.0, 20.0, "Low"))
        if req.get("status") == "modified":
            low += 2.0
            likely += 4.0
            high += 6.0

        tasks.append(
            {
                "task_id": f"TASK-{idx:02d}",
                "req_code": req["req_code"],
                "task": f"Implement & QA {req['req_code']}: {req['description'][:95]}",
                "low_hours": low,
                "likely_hours": likely,
                "high_hours": high,
                "reasoning": f"Classified as '{cls_name}'. Includes configuration/code, integration testing, and staging review.",
                "dependencies": req.get("dependencies") or ["Staging access"],
                "confidence": conf,
            }
        )
        req["estimate_status"] = "estimated"

    # Add QA & deployment buffer task
    if tasks:
        tasks.append(
            {
                "task_id": f"TASK-{len(tasks) + 1:02d}",
                "req_code": "QA-REL",
                "task": "End-to-End Regression QA, SEO URL Check & Production Cutover",
                "low_hours": 3.0,
                "likely_hours": 5.0,
                "high_hours": 8.0,
                "reasoning": "Cross-browser mobile QA and deployment verification.",
                "dependencies": [t["task_id"] for t in tasks],
                "confidence": "High",
            }
        )

    total_low = round(sum(t["low_hours"] for t in tasks), 1)
    total_likely = round(sum(t["likely_hours"] for t in tasks), 1)
    total_high = round(sum(t["high_hours"] for t in tasks), 1)

    baseline = {
        "tasks": tasks,
        "total_low_hours": total_low,
        "total_likely_hours": total_likely,
        "total_high_hours": total_high,
        "hourly_rate": hourly_rate,
        "currency": currency,
        "estimated_cost_range": {
            "low": round(total_low * hourly_rate, 2),
            "likely": round(total_likely * hourly_rate, 2),
            "high": round(total_high * hourly_rate, 2),
        },
        "note": "Non-binding engineering effort estimate subject to human review and formal SOW sign-off.",
    }

    prompt_cfg = PromptManager().get_active_prompt("task3_estimation_agent")
    adapter = ClaudeAdapter(default_model=model or prompt_cfg.get("model"))
    llm_resp = adapter.complete(
        system_prompt=prompt_cfg["system_prompt"],
        user_prompt=f"Validate or refine engineering task estimates for: {json.dumps(active_reqs)}",
        model=model,
        demo_builder=lambda _m: json.dumps(baseline),
    )

    if not llm_resp.is_demo:
        try:
            raw = llm_resp.text.strip().strip("`").lstrip("json").strip()
            parsed = json.loads(raw)
            if isinstance(parsed, dict) and parsed.get("tasks"):
                baseline["tasks"] = parsed["tasks"]
                baseline["total_low_hours"] = round(sum(float(t["low_hours"]) for t in parsed["tasks"]), 1)
                baseline["total_likely_hours"] = round(sum(float(t["likely_hours"]) for t in parsed["tasks"]), 1)
                baseline["total_high_hours"] = round(sum(float(t["high_hours"]) for t in parsed["tasks"]), 1)
        except Exception:
            pass

    baseline["model_used"] = llm_resp.model
    baseline["is_demo"] = llm_resp.is_demo
    return baseline
