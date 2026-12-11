from __future__ import annotations

import io
import re
from dataclasses import dataclass
from typing import Any


SPEAKER_LINE_RE = re.compile(
    r"^(?:\[(?P<ts>\d{1,2}:\d{2}(?::\d{2})?)\]\s*)?(?P<speaker>[A-Za-z][A-Za-z0-9 ._-]{1,40}):\s*(?P<utterance>.+)$"
)


@dataclass
class TranscriptSegment:
    segment_id: int
    timestamp: str
    speaker: str
    text: str


def extract_text_from_upload(filename: str, content_bytes: bytes) -> str:
    """Safely extract text from TXT, PDF, or DOCX transcript uploads."""
    lower = filename.lower()
    if lower.endswith(".txt") or lower.endswith(".md"):
        return content_bytes.decode("utf-8", errors="replace")
    if lower.endswith(".pdf"):
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(content_bytes))
        return "\n".join(page.extract_text() or "" for page in reader.pages).strip()
    if lower.endswith(".docx"):
        from docx import Document

        doc = Document(io.BytesIO(content_bytes))
        return "\n".join(p.text for p in doc.paragraphs if p.text.strip()).strip()
    raise ValueError("Unsupported file type. Allowed: .txt, .md, .pdf, .docx")


def parse_and_chunk_transcript(raw_text: str, max_chunk_chars: int = 1800) -> dict[str, Any]:
    """Identify speakers, preserve timestamps, and chunk long transcripts safely."""
    segments: list[TranscriptSegment] = []
    speakers: list[str] = []
    seen_speakers: set[str] = set()
    last_ts = "00:00"
    last_speaker = "Narrator"

    for idx, raw_line in enumerate(raw_text.splitlines()):
        line = raw_line.strip()
        if not line:
            continue
        match = SPEAKER_LINE_RE.match(line)
        if match:
            ts = match.group("ts") or last_ts
            spk = match.group("speaker").strip()
            utt = match.group("utterance").strip()
            last_ts = ts
            last_speaker = spk
        else:
            ts = last_ts
            spk = last_speaker
            utt = line

        if spk not in seen_speakers:
            seen_speakers.add(spk)
            speakers.append(spk)

        segments.append(
            TranscriptSegment(
                segment_id=len(segments) + 1,
                timestamp=ts,
                speaker=spk,
                text=utt,
            )
        )

    chunks: list[dict[str, Any]] = []
    buf: list[TranscriptSegment] = []
    buf_len = 0

    for seg in segments:
        line_str = f"[{seg.timestamp}] {seg.speaker}: {seg.text}"
        if buf and buf_len + len(line_str) > max_chunk_chars:
            chunks.append(
                {
                    "chunk_index": len(chunks),
                    "start_timestamp": buf[0].timestamp,
                    "end_timestamp": buf[-1].timestamp,
                    "speakers": sorted({s.speaker for s in buf}),
                    "text": "\n".join(f"[{s.timestamp}] {s.speaker}: {s.text}" for s in buf),
                }
            )
            # 1-segment overlap for continuity
            buf = [buf[-1], seg]
            buf_len = sum(len(f"[{s.timestamp}] {s.speaker}: {s.text}") for s in buf)
        else:
            buf.append(seg)
            buf_len += len(line_str)

    if buf:
        chunks.append(
            {
                "chunk_index": len(chunks),
                "start_timestamp": buf[0].timestamp,
                "end_timestamp": buf[-1].timestamp,
                "speakers": sorted({s.speaker for s in buf}),
                "text": "\n".join(f"[{s.timestamp}] {s.speaker}: {s.text}" for s in buf),
            }
        )

    return {
        "speakers": speakers,
        "segments": [
            {"segment_id": s.segment_id, "timestamp": s.timestamp, "speaker": s.speaker, "text": s.text}
            for s in segments
        ],
        "chunks": chunks,
    }


def detect_contradictions(segments: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Detect timeline, scope, or technology contradictions across transcript utterances."""
    contradictions: list[dict[str, str]] = []
    texts = [f"[{s['timestamp']}] {s['speaker']}: {s['text']}" for s in segments]
    joined = "\n".join(texts).lower()

    if ("no custom code" in joined or "out of the box only" in joined) and (
        "custom api" in joined or "custom widget" in joined or "custom integration" in joined
    ):
        contradictions.append(
            {
                "topic": "Customization Constraint vs Feature Request",
                "detail": "Transcript mentions avoiding custom code while also requesting custom API/widget work.",
            }
        )

    if ("launch next week" in joined or "2 weeks" in joined) and ("phase 2" in joined or "6 weeks" in joined or "end of next month" in joined):
        contradictions.append(
            {
                "topic": "Conflicting Delivery Deadlines",
                "detail": "Multiple incompatible launch timelines were referenced during the call.",
            }
        )

    if ("drop" in joined or "remove" in joined or "hold off on" in joined) and ("must have" in joined):
        contradictions.append(
            {
                "topic": "Priority / Scope Reversal",
                "detail": "A previously prioritized item may have been deferred or removed later in the discussion.",
            }
        )

    return contradictions
