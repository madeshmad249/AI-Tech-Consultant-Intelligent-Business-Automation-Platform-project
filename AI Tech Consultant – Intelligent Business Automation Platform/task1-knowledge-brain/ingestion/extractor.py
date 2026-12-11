from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urljoin

from bs4 import BeautifulSoup, Tag


NOISE_SELECTORS = [
    "nav",
    "header",
    "footer",
    "aside",
    "script",
    "style",
    "noscript",
    "iframe",
    ".advertisement",
    ".ad-banner",
    ".cookie-banner",
    ".sidebar",
    ".breadcrumb",
    ".related-articles-sidebar",
    ".footer-links",
]


@dataclass
class ExtractedImage:
    url: str
    alt_text: str = ""
    caption: str = ""


@dataclass
class ExtractedTable:
    headers: list[str]
    rows: list[list[str]]
    markdown: str


@dataclass
class ExtractedArticle:
    url: str
    title: str
    content_text: str
    headings: list[dict[str, str]]
    paragraphs: list[str]
    tables: list[dict[str, Any]]
    lists: list[dict[str, Any]]
    steps: list[str]
    images: list[ExtractedImage]
    metadata: dict[str, Any]
    content_hash: str
    ingestion_timestamp: str


def _table_to_structured(table: Tag) -> ExtractedTable:
    headers: list[str] = []
    rows: list[list[str]] = []

    thead = table.find("thead")
    if thead:
        headers = [th.get_text(" ", strip=True) for th in thead.find_all(["th", "td"])]

    for tr in table.find_all("tr"):
        cells = [c.get_text(" ", strip=True) for c in tr.find_all(["th", "td"])]
        if not cells:
            continue
        if not headers and tr.find("th"):
            headers = cells
            continue
        rows.append(cells)

    if not headers and rows:
        headers = [f"Column {i + 1}" for i in range(len(rows[0]))]

    lines: list[str] = []
    if headers:
        lines.append(" | ".join(headers))
        lines.append(" | ".join(["---"] * len(headers)))
    for r in rows:
        lines.append(" | ".join(r))

    return ExtractedTable(headers=headers, rows=rows, markdown="\n".join(lines))


def extract_article(html: str, url: str, lastmod: str | None = None) -> ExtractedArticle:
    """Clean HTML and extract structured article content, tables, steps, and images."""
    soup = BeautifulSoup(html, "lxml")

    for selector in NOISE_SELECTORS:
        for el in soup.select(selector):
            el.decompose()

    title_el = soup.find("h1") or soup.find("title")
    title = title_el.get_text(" ", strip=True) if title_el else url.split("/")[-1].replace("-", " ").title()

    main_container = (
        soup.find("article")
        or soup.find("main")
        or soup.select_one(".article-body, .kb-article, .support-article, #main-content")
        or soup.body
        or soup
    )

    headings: list[dict[str, str]] = []
    for h in main_container.find_all(["h1", "h2", "h3", "h4"]):
        txt = h.get_text(" ", strip=True)
        if txt:
            headings.append({"level": h.name, "text": txt})

    paragraphs: list[str] = []
    for p in main_container.find_all("p"):
        txt = p.get_text(" ", strip=True)
        if txt and len(txt) > 5:
            paragraphs.append(txt)

    tables_out: list[dict[str, Any]] = []
    for tbl in main_container.find_all("table"):
        structured = _table_to_structured(tbl)
        if structured.rows or structured.headers:
            tables_out.append(
                {
                    "headers": structured.headers,
                    "rows": structured.rows,
                    "markdown": structured.markdown,
                }
            )

    lists_out: list[dict[str, Any]] = []
    steps: list[str] = []
    for lst in main_container.find_all(["ol", "ul"]):
        items = [li.get_text(" ", strip=True) for li in lst.find_all("li", recursive=False)]
        items = [i for i in items if i]
        if not items:
            continue
        lists_out.append({"ordered": lst.name == "ol", "items": items})
        if lst.name == "ol":
            for idx, item in enumerate(items, start=1):
                steps.append(f"Step {idx}: {item}")

    images: list[ExtractedImage] = []
    seen_imgs: set[str] = set()
    for img in main_container.find_all("img"):
        src = img.get("src") or img.get("data-src") or ""
        if not src or src.startswith("data:image/svg"):
            continue
        abs_url = urljoin(url, src.strip())
        if abs_url in seen_imgs:
            continue
        seen_imgs.add(abs_url)
        caption = ""
        fig = img.find_parent("figure")
        if fig:
            cap = fig.find("figcaption")
            if cap:
                caption = cap.get_text(" ", strip=True)
        images.append(
            ExtractedImage(
                url=abs_url,
                alt_text=(img.get("alt") or "").strip(),
                caption=caption,
            )
        )

    # Compose ordered readable text preserving sections, tables, and steps
    ordered_blocks: list[str] = []
    for el in main_container.find_all(["h1", "h2", "h3", "h4", "p", "ol", "ul", "table"], recursive=True):
        if el.name in ("h1", "h2", "h3", "h4"):
            txt = el.get_text(" ", strip=True)
            if txt:
                ordered_blocks.append(f"\n## {txt}" if el.name != "h1" else f"# {txt}")
        elif el.name == "p":
            if el.find_parent(["li", "table"]):
                continue
            txt = el.get_text(" ", strip=True)
            if txt:
                ordered_blocks.append(txt)
        elif el.name in ("ol", "ul"):
            if el.find_parent(["li", "table"]):
                continue
            items = [li.get_text(" ", strip=True) for li in el.find_all("li", recursive=False)]
            for idx, item in enumerate(items, start=1):
                if item:
                    prefix = f"{idx}." if el.name == "ol" else "-"
                    ordered_blocks.append(f"{prefix} {item}")
        elif el.name == "table":
            structured = _table_to_structured(el)
            if structured.markdown:
                ordered_blocks.append(structured.markdown)

    content_text = "\n".join(ordered_blocks).strip()
    if not content_text:
        content_text = main_container.get_text("\n", strip=True)

    meta_desc = ""
    meta_tag = soup.find("meta", attrs={"name": "description"})
    if meta_tag and meta_tag.get("content"):
        meta_desc = str(meta_tag["content"]).strip()

    content_hash = hashlib.sha256(f"{title}\n{content_text}".encode("utf-8")).hexdigest()
    now_iso = datetime.now(timezone.utc).isoformat()

    return ExtractedArticle(
        url=url,
        title=title,
        content_text=content_text,
        headings=headings,
        paragraphs=paragraphs,
        tables=tables_out,
        lists=lists_out,
        steps=steps,
        images=images,
        metadata={
            "description": meta_desc,
            "sitemap_lastmod": lastmod,
            "heading_count": len(headings),
            "table_count": len(tables_out),
            "image_count": len(images),
        },
        content_hash=content_hash,
        ingestion_timestamp=now_iso,
    )
