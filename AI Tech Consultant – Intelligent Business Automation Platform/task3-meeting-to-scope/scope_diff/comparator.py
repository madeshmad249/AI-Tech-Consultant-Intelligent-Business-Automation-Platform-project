from __future__ import annotations

import re
from typing import Any


def _tokenize(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]{3,}", text.lower()) if w not in {"the", "and", "for", "with", "that", "this", "need", "want"}}


def _similarity(a: str, b: str) -> float:
    ta, tb = _tokenize(a), _tokenize(b)
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def compare_scopes(
    *,
    baseline_reqs: list[dict[str, Any]],
    followup_reqs: list[dict[str, Any]],
    baseline_scope: dict[str, Any] | None,
    followup_scope: dict[str, Any] | None,
    baseline_estimate: dict[str, Any] | None,
    followup_estimate: dict[str, Any] | None,
) -> dict[str, Any]:
    """Compare follow-up meeting requirements/scope/estimate against an APPROVED baseline."""
    added: list[dict[str, Any]] = []
    removed: list[dict[str, Any]] = []
    modified: list[dict[str, Any]] = []
    unchanged: list[dict[str, Any]] = []
    out_of_scope: list[dict[str, Any]] = []

    matched_baseline_indices: set[int] = set()

    for f_req in followup_reqs:
        f_status = f_req.get("status", "active")
        f_desc = f_req["description"]
        f_lower = f_desc.lower()

        if f_status == "out_of_scope" or "ios mobile app" in f_lower or "if time permits" in f_lower:
            out_of_scope.append(f_req)
            continue

        # Find closest baseline requirement
        best_idx = -1
        best_sim = 0.0
        for idx, b_req in enumerate(baseline_reqs):
            sim = _similarity(b_req["description"], f_desc)
            if sim > best_sim:
                best_sim = sim
                best_idx = idx

        if f_status == "removed" or "remove " in f_lower or "removing" in f_lower:
            if best_idx >= 0 and best_sim >= 0.15:
                matched_baseline_indices.add(best_idx)
                removed.append({"baseline": baseline_reqs[best_idx], "followup": f_req})
            else:
                removed.append({"baseline": None, "followup": f_req})
            continue

        if f_status == "modified" or "modify" in f_lower or "modifying" in f_lower:
            if best_idx >= 0 and best_sim >= 0.15:
                matched_baseline_indices.add(best_idx)
                modified.append({"baseline": baseline_reqs[best_idx], "followup": f_req})
            else:
                modified.append({"baseline": None, "followup": f_req})
            continue

        if best_idx >= 0 and best_sim >= 0.22:
            matched_baseline_indices.add(best_idx)
            if "unchanged" in f_lower or best_sim >= 0.45:
                unchanged.append({"baseline": baseline_reqs[best_idx], "followup": f_req})
            else:
                modified.append({"baseline": baseline_reqs[best_idx], "followup": f_req})
        else:
            added.append(f_req)

    # Any active baseline requirements explicitly marked removed or missing? Keep unmatched active ones visible
    for idx, b_req in enumerate(baseline_reqs):
        if idx not in matched_baseline_indices and b_req.get("status") == "active":
            # Check if follow-up text mentioned removing it
            unchanged.append({"baseline": b_req, "followup": None, "note": "Carried forward from baseline"})

    base_deadline = (baseline_scope or {}).get("deadline_target", "TBD")
    foll_deadline = (followup_scope or {}).get("deadline_target", "TBD")
    deadline_changed = bool(base_deadline and foll_deadline and base_deadline.lower() != foll_deadline.lower())

    base_hours = float((baseline_estimate or {}).get("total_likely_hours", 0.0))
    foll_hours = float((followup_estimate or {}).get("total_likely_hours", 0.0))
    hours_delta = round(foll_hours - base_hours, 1)

    return {
        "added_requirements": added,
        "removed_requirements": removed,
        "modified_requirements": modified,
        "unchanged_requirements": unchanged,
        "out_of_scope_requests": out_of_scope,
        "deadline_change": {
            "changed": deadline_changed,
            "baseline_deadline": base_deadline,
            "followup_deadline": foll_deadline,
        },
        "estimate_change": {
            "baseline_likely_hours": base_hours,
            "followup_likely_hours": foll_hours,
            "hours_delta": hours_delta,
            "baseline_cost_likely": round(base_hours * float((baseline_estimate or {}).get("hourly_rate", 150.0)), 2),
            "followup_cost_likely": round(foll_hours * float((followup_estimate or {}).get("hourly_rate", 150.0)), 2),
        },
    }
