from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ChunkRecord:
    chunk_uid: str
    article_title: str
    article_url: str
    section: str
    chunk_index: int
    content: str
    image_references: list[dict[str, Any]] = field(default_factory=list)


def _split_large_table(table_lines: list[str], max_chars: int) -> list[str]:
    """Split a markdown table across chunks while preserving header and separator rows."""
    if len(table_lines) <= 2:
        return ["\n".join(table_lines)]

    header = table_lines[0]
    separator = table_lines[1] if "---" in table_lines[1] else ""
    body_start = 2 if separator else 1
    header_block = f"{header}\n{separator}" if separator else header

    chunks: list[str] = []
    current_rows = [header_block]
    current_len = len(header_block)

    for row in table_lines[body_start:]:
        if current_len + len(row) + 1 > max_chars and len(current_rows) > 1:
            chunks.append("\n".join(current_rows))
            current_rows = [header_block, row]
            current_len = len(header_block) + len(row) + 1
        else:
            current_rows.append(row)
            current_len += len(row) + 1

    if current_rows:
        chunks.append("\n".join(current_rows))
    return chunks


def chunk_article(
    *,
    article_id: int,
    title: str,
    url: str,
    content_text: str,
    images: list[dict[str, Any]] | None = None,
    max_chunk_chars: int = 900,
    overlap_chars: int = 120,
) -> list[ChunkRecord]:
    """Chunk article along heading & semantic boundaries, preserving steps and table headers."""
    lines = [ln.rstrip() for ln in content_text.splitlines() if ln.strip()]
    sections: list[tuple[str, list[str]]] = []
    current_section = "Overview"
    current_lines: list[str] = []

    for line in lines:
        if line.startswith("## ") or line.startswith("# "):
            if current_lines:
                sections.append((current_section, current_lines))
            current_section = line.lstrip("#").strip() or "Overview"
            current_lines = [line]
        else:
            current_lines.append(line)

    if current_lines:
        sections.append((current_section, current_lines))

    if not sections:
        sections = [("Overview", [title])]

    image_refs = images or []
    records: list[ChunkRecord] = []
    chunk_counter = 0

    for sec_name, sec_lines in sections:
        # Group table lines vs regular/step lines so tables keep their headers
        blocks: list[str] = []
        idx = 0
        while idx < len(sec_lines):
            ln = sec_lines[idx]
            if "|" in ln and idx + 1 < len(sec_lines) and "---" in sec_lines[idx + 1]:
                tbl_lines = [ln, sec_lines[idx + 1]]
                idx += 2
                while idx < len(sec_lines) and "|" in sec_lines[idx]:
                    tbl_lines.append(sec_lines[idx])
                    idx += 1
                blocks.extend(_split_large_table(tbl_lines, max_chunk_chars))
            elif ln[:2].isdigit() or (len(ln) > 2 and ln[0].isdigit() and ln[1] in (".", ")")):
                # Keep consecutive numbered steps together as one instruction block when possible
                step_group = [ln]
                idx += 1
                while idx < len(sec_lines) and (
                    sec_lines[idx][0].isdigit() and (len(sec_lines[idx]) > 1 and sec_lines[idx][1] in (".", ")"))
                ):
                    if sum(len(s) for s in step_group) + len(sec_lines[idx]) > max_chunk_chars:
                        break
                    step_group.append(sec_lines[idx])
                    idx += 1
                blocks.append("\n".join(step_group))
            else:
                blocks.append(ln)
                idx += 1

        # Pack blocks into chunks with overlap
        buffer = ""
        for blk in blocks:
            candidate = f"{buffer}\n{blk}".strip() if buffer else blk
            if len(candidate) > max_chunk_chars and buffer:
                records.append(
                    ChunkRecord(
                        chunk_uid=f"art-{article_id}-chk-{chunk_counter}",
                        article_title=title,
                        article_url=url,
                        section=sec_name,
                        chunk_index=chunk_counter,
                        content=f"[{title} — {sec_name}]\n{buffer}",
                        image_references=image_refs,
                    )
                )
                chunk_counter += 1
                tail = buffer[-overlap_chars:] if overlap_chars > 0 else ""
                buffer = f"{tail}\n{blk}".strip() if tail else blk
            else:
                buffer = candidate

        if buffer:
            records.append(
                ChunkRecord(
                    chunk_uid=f"art-{article_id}-chk-{chunk_counter}",
                    article_title=title,
                    article_url=url,
                    section=sec_name,
                    chunk_index=chunk_counter,
                    content=f"[{title} — {sec_name}]\n{buffer}",
                    image_references=image_refs,
                )
            )
            chunk_counter += 1

    return records
