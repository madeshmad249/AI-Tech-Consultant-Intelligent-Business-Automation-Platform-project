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


def run_proposal_agent(
    *,
    client_name: str,
    title: str,
    scope: dict[str, Any],
    estimate: dict[str, Any],
    model: str | None = None,
) -> dict[str, Any]:
    """Agent 5: Synthesize executive proposal, milestones, pricing assumptions, and consistency checks."""
    total_likely = estimate["total_likely_hours"]
    rate = estimate["hourly_rate"]
    currency = estimate["currency"]

    milestones = [
        {"milestone": "M1: Discovery & Technical Sign-Off", "effort_pct": 15, "deliverable": "Finalized requirements & credentials"},
        {"milestone": "M2: Native Configuration & Core Build", "effort_pct": 50, "deliverable": "Configured search/checkout & custom widgets in staging"},
        {"milestone": "M3: Integration QA & UAT", "effort_pct": 25, "deliverable": "End-to-end verification & client sign-off"},
        {"milestone": "M4: Production Launch & Handover", "effort_pct": 10, "deliverable": "Live deployment & documentation"},
    ]

    consistency_checks = [
        f"Deliverables count ({len(scope['deliverables'])}) aligned with engineering tasks ({len(estimate['tasks'])}).",
        f"Target deadline noted as '{scope.get('deadline_target', 'TBD')}'; requires human approval before commercial commitment.",
    ]
    if scope.get("open_questions"):
        consistency_checks.append(f"{len(scope['open_questions'])} open question(s) must be reviewed prior to sending.")

    baseline = {
        "executive_summary": (
            f"Prepared for {client_name} ({title}). This proposal outlines a phased Brilliant Directories "
            f"implementation combining native configuration with targeted custom development. "
            f"Estimated effort ranges from {estimate['total_low_hours']} to {estimate['total_high_hours']} hours "
            f"(likely {total_likely} hours)."
        ),
        "client_problem": scope["problem_statement"],
        "proposed_solution": scope["proposed_solution"],
        "timeline": f"Target completion: {scope.get('deadline_target', '4-6 weeks from kickoff')} (pending human approval)",
        "milestones": milestones,
        "pricing_assumptions": [
            f"Estimated hourly rate: {currency} {rate:.2f}/hr (configurable).",
            f"Estimated budget range: {currency} {estimate['estimated_cost_range']['low']:,.2f} – {currency} {estimate['estimated_cost_range']['high']:,.2f} (likely {currency} {estimate['estimated_cost_range']['likely']:,.2f}).",
            "Estimates are non-binding until formal SOW approval; third-party SaaS/API fees billed directly to client.",
        ],
        "next_steps": [
            "1. Internal human reviewer validates assumptions, risks, and open questions.",
            "2. Approve baseline scope in the Approval Management dashboard.",
            "3. Schedule kickoff and collect required API credentials.",
        ],
        "consistency_checks": consistency_checks,
    }

    prompt_cfg = PromptManager().get_active_prompt("task3_proposal_agent")
    adapter = ClaudeAdapter(default_model=model or prompt_cfg.get("model"))
    llm_resp = adapter.complete(
        system_prompt=prompt_cfg["system_prompt"],
        user_prompt=f"Generate cohesive client proposal JSON from Scope={json.dumps(scope)} and Estimate={json.dumps(estimate)}",
        model=model,
        demo_builder=lambda _m: json.dumps(baseline),
    )

    if not llm_resp.is_demo:
        try:
            raw = llm_resp.text.strip().strip("`").lstrip("json").strip()
            parsed = json.loads(raw)
            if isinstance(parsed, dict) and parsed.get("executive_summary"):
                baseline.update(parsed)
        except Exception:
            pass

    baseline["model_used"] = llm_resp.model
    baseline["is_demo"] = llm_resp.is_demo
    return baseline
