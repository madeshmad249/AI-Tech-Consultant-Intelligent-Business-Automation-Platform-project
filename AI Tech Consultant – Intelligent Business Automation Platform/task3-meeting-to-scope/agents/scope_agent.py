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


def run_scope_agent(
    *,
    title: str,
    client_name: str,
    analysis: dict[str, Any],
    assessed_requirements: list[dict[str, Any]],
    model: str | None = None,
) -> dict[str, Any]:
    """Agent 3: Build structured Scope of Work separating explicit requirements from AI assumptions."""
    active_reqs = [r for r in assessed_requirements if r.get("status") not in ("removed", "out_of_scope")]
    removed_reqs = [r for r in assessed_requirements if r.get("status") == "removed"]
    oos_reqs = [r for r in assessed_requirements if r.get("status") == "out_of_scope"]

    deliverables = [
        f"[{r['req_code']}] {r['description']} ({r['feasibility_classification']})"
        for r in active_reqs
    ]
    exclusions = [
        f"Excluded / Removed: {r['description']}" for r in (removed_reqs + oos_reqs)
    ] or ["Native iOS/Android mobile app development is excluded unless contracted separately."]

    assumptions = [
        "[AI Assumption] Client will provide admin dashboard access and sandbox staging approval before production deployment.",
        "[AI Assumption] Third-party API keys (Stripe, Google Maps, Twilio/Zapier) will be supplied and billed directly to the client.",
    ]
    if any(r["feasibility_classification"] == "needs_clarification" for r in active_reqs):
        assumptions.append("[AI Assumption] Items flagged 'needs_clarification' require discovery sign-off prior to development sprint.")

    dependencies = list(analysis.get("constraints", []))
    for r in active_reqs:
        if "google maps" in r["description"].lower():
            dependencies.append("Google Cloud Maps API key with billing enabled.")
        if "stripe" in r["description"].lower():
            dependencies.append("Active verified Stripe merchant account.")

    acceptance_criteria = []
    for r in active_reqs:
        crit = f"{r['req_code']} verified in staging against source requirement ({r['timestamp_ref']})."
        acceptance_criteria.append(crit)
        r["acceptance_criteria"] = [crit]
        r["dependencies"] = dependencies[:2]

    baseline = {
        "project_objective": f"Deliver validated Brilliant Directories enhancements for {client_name} based on {title}.",
        "problem_statement": "Client requires structured search, workflow, and integration improvements while maintaining existing SEO URLs and data integrity.",
        "proposed_solution": "Combine native Brilliant Directories configuration where documented by Knowledge Brain with targeted custom widgets/middleware only where platform limitations exist.",
        "deliverables": deliverables,
        "exclusions": exclusions,
        "assumptions": assumptions,
        "dependencies": list(dict.fromkeys(dependencies)) or ["Client admin access"],
        "acceptance_criteria": acceptance_criteria,
        "client_responsibilities": analysis.get("client_commitments") or ["Provide timely staging feedback and API credentials."],
        "risks": [
            f"Contradiction detected: {c['topic']} — {c['detail']}" for c in analysis.get("contradictions", [])
        ] or ["Third-party API rate limits or unconfirmed custom facet fields may extend timeline."],
        "open_questions": analysis.get("missing_information") or ["Confirm final acceptance criteria for all custom integrations."],
        "contradictions": analysis.get("contradictions", []),
        "deadline_target": analysis.get("deadline_target", "TBD"),
    }

    prompt_cfg = PromptManager().get_active_prompt("task3_scope_agent")
    adapter = ClaudeAdapter(default_model=model or prompt_cfg.get("model"))
    user_prompt = (
        f"Client: {client_name}\nRequirements: {json.dumps(assessed_requirements)}\n"
        f"Analysis: {json.dumps(analysis)}\nReturn strictly JSON matching Scope of Work fields."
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
            if isinstance(parsed, dict) and parsed.get("deliverables"):
                baseline.update(parsed)
        except Exception:
            pass

    baseline["model_used"] = llm_resp.model
    baseline["is_demo"] = llm_resp.is_demo
    return baseline
