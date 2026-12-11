from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Optional
from urllib.parse import urljoin

import httpx
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential


@dataclass
class SitemapEntry:
    url: str
    lastmod: Optional[str] = None


@dataclass
class SitemapParseResult:
    entries: list[SitemapEntry]
    duplicate_urls_count: int
    raw_url_count: int


def parse_sitemap_xml(xml_content: str, base_url: str = "") -> tuple[list[SitemapEntry], list[str]]:
    """Parse <urlset> or <sitemapindex> XML content into entries and nested sitemap URLs."""
    root = ET.fromstring(xml_content.strip())
    tag = root.tag.lower()
    ns = ""
    if "}" in root.tag:
        ns = root.tag.split("}")[0] + "}"

    entries: list[SitemapEntry] = []
    nested_sitemaps: list[str] = []

    if tag.endswith("sitemapindex"):
        for sm in root.findall(f"{ns}sitemap"):
            loc = sm.findtext(f"{ns}loc")
            if loc:
                nested_sitemaps.append(urljoin(base_url, loc.strip()))
    else:
        for url_el in root.findall(f"{ns}url"):
            loc = url_el.findtext(f"{ns}loc")
            if not loc:
                continue
            lastmod = url_el.findtext(f"{ns}lastmod")
            entries.append(
                SitemapEntry(
                    url=urljoin(base_url, loc.strip()),
                    lastmod=lastmod.strip() if lastmod else None,
                )
            )
    return entries, nested_sitemaps


@retry(
    reraise=True,
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=8),
    retry=retry_if_exception_type((httpx.RequestError, httpx.HTTPStatusError)),
)
async def _fetch_xml(client: httpx.AsyncClient, url: str) -> str:
    resp = await client.get(url, timeout=20.0, follow_redirects=True)
    resp.raise_for_status()
    return resp.text


async def fetch_and_parse_sitemap(sitemap_url: str, max_nested: int = 5) -> SitemapParseResult:
    """Download sitemap XML asynchronously, resolve nested sitemaps, and deduplicate URLs."""
    seen: dict[str, SitemapEntry] = {}
    duplicates = 0
    raw_count = 0

    async with httpx.AsyncClient(
        headers={"User-Agent": "AITechConsultant-KnowledgeBrain/1.0"}
    ) as client:
        xml_text = await _fetch_xml(client, sitemap_url)
        entries, nested = parse_sitemap_xml(xml_text, base_url=sitemap_url)

        for nested_url in nested[:max_nested]:
            try:
                nested_xml = await _fetch_xml(client, nested_url)
                sub_entries, _ = parse_sitemap_xml(nested_xml, base_url=nested_url)
                entries.extend(sub_entries)
            except Exception:
                continue

        for entry in entries:
            raw_count += 1
            normalized = entry.url.rstrip("/")
            if normalized in seen:
                duplicates += 1
                # Keep newest lastmod if present
                if entry.lastmod and not seen[normalized].lastmod:
                    seen[normalized] = SitemapEntry(url=entry.url, lastmod=entry.lastmod)
            else:
                seen[normalized] = entry

    return SitemapParseResult(
        entries=list(seen.values()),
        duplicate_urls_count=duplicates,
        raw_url_count=raw_count,
    )


def diff_manifest(
    entries: list[SitemapEntry],
    existing_articles: dict[str, dict[str, Optional[str]]],
) -> dict[str, list[SitemapEntry]]:
    """Classify sitemap URLs against existing DB manifest into new, modified, unchanged, removed."""
    sitemap_map = {e.url.rstrip("/"): e for e in entries}
    new_items: list[SitemapEntry] = []
    modified_items: list[SitemapEntry] = []
    unchanged_items: list[SitemapEntry] = []
    removed_items: list[SitemapEntry] = []

    for norm_url, entry in sitemap_map.items():
        existing = existing_articles.get(norm_url)
        if not existing or existing.get("status") == "removed":
            new_items.append(entry)
        else:
            prev_lastmod = existing.get("sitemap_lastmod")
            if entry.lastmod and prev_lastmod and entry.lastmod != prev_lastmod:
                modified_items.append(entry)
            else:
                unchanged_items.append(entry)

    for norm_url, existing in existing_articles.items():
        if norm_url not in sitemap_map and existing.get("status") == "active":
            removed_items.append(
                SitemapEntry(url=existing.get("url") or norm_url, lastmod=existing.get("sitemap_lastmod"))
            )

    return {
        "new": new_items,
        "modified": modified_items,
        "unchanged": unchanged_items,
        "removed": removed_items,
    }
