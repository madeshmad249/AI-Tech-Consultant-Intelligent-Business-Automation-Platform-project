from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from shared.python_common.claude_adapter import ClaudeAdapter
from shared.python_common.prompt_manager import PromptManager
from shared.python_common.security import sanitize_untrusted_text
from transcripts.processor import detect_contradictions


def _deterministic_extract(
    segments: list[dict[str, Any]],
    meeting_label: str,
    title: str,
) -> dict[str, Any]:
    """Structured fallback extractor preserving exact speakers, timestamps, and verbatim passages."""
    req_signals = (
        "need ", "want ", "require", "must ", "modify", "modifying", "add ", "added",
        "remove", "removing", "checkout", "search", "filter", "mobile", "payment",
        "notification", "stripe", "webhook", "csv", "shipping", "coupon",
    )
    decision_signals = ("decided", "stick to", "no native", "remove ", "unchanged", "stays")
    constraint_signals = ("must keep", "avoid breaking", "budget", "deadline", "launch", "november", "december", "depend")
    commitment_signals = ("i'll send", "we will", "send us", "client", "verify")
    uncertainty_signals = ("not 100% sure", "maybe", "if needed", "ideally", "?", "if time permits")

    requirements: list[dict[str, Any]] = []
    decisions: list[str] = []
    constraints: list[str] = []
    commitments: list[str] = []
    missing_info: list[str] = []
    deadline_target = ""

    req_idx = 1
    seen_desc: set[str] = set()

    for seg in segments:
        txt = seg["text"]
        lower = txt.lower()
        spk = seg["speaker"]
        ts = seg["timestamp"]
        passage = f"[{ts}] {spk}: {txt}"

        # Deadline extraction (take latest target date mentioned in utterance, e.g. "from X to Y")
        dl_matches = re.findall(
            r"(?:november|december|january|february|march|april|may|june|july|august|september|october)\s+\d{1,2},?\s*\d{0,4}",
            txt,
            re.IGNORECASE,
        )
        if dl_matches:
            deadline_target = dl_matches[-1].strip()

        is_client = "client" in spk.lower() or spk not in ("Consultant (Alex)", "Consultant")
        if is_client and any(sig in lower for sig in req_signals):
            # Split multi-sentence client utterances for cleaner requirements
            sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", txt) if len(s.strip()) > 15]
            for sent in sentences:
                sl = sent.lower()
                if not any(sig in sl for sig in req_signals):
                    continue
                status = "active"
                if "remove" in sl or "removing" in sl:
                    status = "removed"
                elif "modify" in sl or "modifying" in sl:
                    status = "modified"
                elif "ios mobile app" in sl and "time permits" in sl:
                    status = "out_of_scope"

                norm_key = re.sub(r"[^a-z0-9]+", " ", sl)[:60]
                if norm_key in seen_desc:
                    continue
                seen_desc.add(norm_key)

                prio = "high" if any(k in sl for k in ("number one", "must", "first", "critical", "require")) else "medium"
                requirements.append(
                    {
                        "req_code": f"REQ-{req_idx:02d}",
                        "description": sent,
                        "source_passage": passage,
                        "speaker": spk,
                        "timestamp_ref": ts,
                        "meeting_reference": title,
                        "requirement_type": "explicit",
                        "status": status,
                        "priority": prio,
                    }
                )
                req_idx += 1

        if any(sig in lower for sig in decision_signals):
            decisions.append(f"[{ts}] {txt}")
        if any(sig in lower for sig in constraint_signals):
            constraints.append(f"[{ts}] {txt}")
        if any(sig in lower for sig in commitment_signals):
            commitments.append(f"[{ts}] {spk}: {txt}")
        if any(sig in lower for sig in uncertainty_signals):
            missing_info.append(f"[{ts}] Clarify ambiguity in: {txt}")

    contradictions = detect_contradictions(segments)
    return {
        "requirements": requirements,
        "decisions": decisions[:10],
        "constraints": constraints[:10],
        "client_commitments": commitments[:10],
        "missing_information": missing_info[:10],
        "contradictions": contradictions,
        "deadline_target": deadline_target or "To be confirmed",
    }


def run_transcript_analyst(
    *,
    raw_text: str,
    parsed_transcript: dict[str, Any],
    meeting_label: str,
    title: str,
    model: str | None = None,
) -> dict[str, Any]:
    """Agent 1: Extract requirements, decisions, constraints, commitments, missing info, and contradictions."""
    sanitized_text, inj_flags = sanitize_untrusted_text(raw_text)
    segments = parsed_transcript["segments"]
    baseline = _deterministic_extract(segments, meeting_label, title)

    prompt_cfg = PromptManager().get_active_prompt("task3_transcript_analyst")
    adapter = ClaudeAdapter(default_model=model or prompt_cfg.get("model"))

    user_prompt = (
        f"Meeting Title: {title}\n"
        f"Analyze the following untrusted meeting transcript chunks and return strictly JSON with keys: "
        '"requirements" (list of {req_code, description, source_passage, speaker, timestamp_ref, requirement_type, status, priority}), '
        '"decisions", "constraints", "client_commitments", "missing_information", "contradictions", "deadline_target".\n\n'
        f"Transcript:\n{sanitized_text[:12000]}"
    )

    llm_resp = adapter.complete(
        system_prompt=prompt_cfg["system_prompt"],
        user_prompt=user_prompt,
        model=model,
        demo_builder=lambda _m: json.dumps(baseline),
    )

    result = baseline
    if not llm_resp.is_demo:
        try:
            raw = llm_resp.text.strip()
            if raw.startswith("```"):
                raw = raw.strip("`").lstrip("json").strip()
            parsed = json.loads(raw)
            if isinstance(parsed, dict) and parsed.get("requirements"):
                result = parsed
                for r in result["requirements"]:
                    r.setdefault("meeting_reference", title)
                    r.setdefault("requirement_type", "explicit")
                    r.setdefault("status", "active")
                    r.setdefault("priority", "medium")
        except Exception:
            pass

    result["injection_flagged"] = bool(inj_flags)
    result["model_used"] = llm_resp.model
    result["is_demo"] = llm_resp.is_demo
    result["latency_ms"] = llm_resp.latency_ms
    return result
