"""
Generic ATS/careers-page parser.

A deterministic, BeautifulSoup-based fallback parser for job-listing pages
that are not covered by a dedicated source-specific parser.

Strategy:
- Try a cascade of common CSS/structural heuristics used by major ATS
  platforms (Greenhouse, Lever, Workday, SmartRecruiters, Welcome to
  the Jungle, and generic career pages).
- Extract: title, URL, location, company (if available), and a short
  description snippet.
- Return an explicit reason string when nothing is found, so callers can
  log why the parse produced no results rather than silently dropping the
  source.
- Never performs network requests or LLM calls.
"""
from __future__ import annotations

import re
from typing import Any
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup, Tag


# ---------------------------------------------------------------------------
# Sentinel return type
# ---------------------------------------------------------------------------

class GenericAtsParseResult:
    """Container returned by parse_generic_ats.

    Attributes
    ----------
    jobs:
        List of extracted job dicts.  Each dict contains at minimum
        ``title`` and ``url``; other fields are ``None`` when unavailable.
    reason:
        Human-readable explanation of why ``jobs`` is empty, or ``None``
        when at least one job was extracted.
    """

    __slots__ = ("jobs", "reason")

    def __init__(self, jobs: list[dict[str, Any]], reason: str | None) -> None:
        self.jobs = jobs
        self.reason = reason


# ---------------------------------------------------------------------------
# Internal heuristics
# ---------------------------------------------------------------------------

# CSS selectors tried in priority order — first match wins for that page.
_JOB_LIST_SELECTORS: tuple[str, ...] = (
    # Greenhouse boards
    "div.opening",
    "li.opening",
    # Lever boards
    "div.posting",
    # SmartRecruiters
    "li.job-item",
    "article.job-item",
    # Welcome to the Jungle
    "li[data-id]",
    # Workday (rendered HTML fallback — works only if JS is pre-rendered)
    "li[class*='WJAX']",
    "li[class*='css-']",
    # Generic patterns seen across many career pages
    "li.job",
    "div.job",
    "article.job",
    "div.job-listing",
    "div.job-card",
    "li.job-listing",
    "tr.job",
    "[class*='job-list-item']",
    "[class*='job-card']",
    "[class*='job-item']",
    "[class*='vacancy']",
    "[class*='position-item']",
    "[class*='career-item']",
    "[class*='role-item']",
    # Table rows in older career sites
    "table.jobs tr",
    "table.openings tr",
)

# Fallback: collect <a> tags whose href or text suggests a job link.
_JOB_LINK_KEYWORDS_HREF = re.compile(
    r"/(job|jobs|career|careers|opening|position|vacancy|offer|offre|emploi|poste)/"
    r"|[?&](jobId|job_id|gh_jid|lever-job-id|p=)",
    re.IGNORECASE,
)

_JOB_LINK_KEYWORDS_TEXT = re.compile(
    r"\b(engineer|developer|devops|analyst|designer|manager|director|lead|"
    r"ingénieur|développeur|data|backend|frontend|fullstack|full.stack|"
    r"infrastructure|architect|consultant|senior|junior|stagiaire|alternant)\b",
    re.IGNORECASE,
)

# Title extractors within a matched container element, in preference order.
_TITLE_SELECTORS: tuple[str, ...] = (
    "h1", "h2", "h3", "h4",
    ".job-title", ".position-title", ".title",
    "[class*='job-title']", "[class*='position']",
    "a",
)

# Location extractors.
_LOCATION_SELECTORS: tuple[str, ...] = (
    ".location", ".job-location", ".city", ".place",
    "[class*='location']", "[class*='city']",
    "span[itemprop='addressLocality']",
)

# Company extractors.
_COMPANY_SELECTORS: tuple[str, ...] = (
    ".company", ".employer", ".company-name",
    "[class*='company']", "[class*='employer']",
    "span[itemprop='hiringOrganization']",
)

# Description / snippet extractors.
_SNIPPET_SELECTORS: tuple[str, ...] = (
    ".job-description", ".description", ".snippet",
    "[class*='description']", "[class*='excerpt']",
    "p",
)


def _safe_text(node: Tag | None) -> str | None:
    if node is None:
        return None
    text = node.get_text(" ", strip=True)
    return text or None


def _extract_field(container: Tag, selectors: tuple[str, ...]) -> str | None:
    for sel in selectors:
        node = container.select_one(sel)
        text = _safe_text(node)
        if text:
            return text
    return None


def _extract_link(container: Tag, base_url: str) -> str | None:
    link = container.select_one("a[href]")
    if link is None:
        return None
    href = str(link.get("href", "")).strip()
    if not href or href.startswith("#") or href.startswith("javascript"):
        return None
    if href.startswith("http"):
        return href
    return urljoin(base_url, href)


def _title_from_container(container: Tag) -> str | None:
    for sel in _TITLE_SELECTORS:
        node = container.select_one(sel)
        text = _safe_text(node)
        if text and 3 <= len(text) <= 200:
            return text
    # Last resort: the container's own text
    text = _safe_text(container)
    return text if (text and len(text) <= 200) else None


def _extract_jobs_from_containers(
    containers: list[Tag],
    base_url: str,
    *,
    max_jobs: int = 500,
) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    seen_urls: set[str] = set()

    for container in containers[:max_jobs]:
        title = _title_from_container(container)
        url = _extract_link(container, base_url)
        location = _extract_field(container, _LOCATION_SELECTORS)
        company = _extract_field(container, _COMPANY_SELECTORS)
        snippet = _extract_field(container, _SNIPPET_SELECTORS)

        if not title or not url:
            continue
        if url in seen_urls:
            continue
        seen_urls.add(url)

        results.append({
            "title": title,
            "url": url,
            "location": location,
            "company": company,
            "snippet": snippet,
        })

    return results


def _jobs_from_anchor_fallback(
    soup: BeautifulSoup,
    base_url: str,
    *,
    max_jobs: int = 500,
) -> list[dict[str, Any]]:
    """Fallback: scan all <a> tags whose href/text looks like a job link."""
    results: list[dict[str, Any]] = []
    seen_urls: set[str] = set()

    for link in soup.find_all("a", href=True):
        href = str(link.get("href", "")).strip()
        if not href or href.startswith("#") or href.startswith("javascript"):
            continue

        text = link.get_text(" ", strip=True)

        href_match = _JOB_LINK_KEYWORDS_HREF.search(href)
        text_match = _JOB_LINK_KEYWORDS_TEXT.search(text) if text else False

        if not href_match and not text_match:
            continue

        if href.startswith("http"):
            full_url = href
        else:
            full_url = urljoin(base_url, href)

        if full_url in seen_urls:
            continue
        seen_urls.add(full_url)

        title = text if (text and 3 <= len(text) <= 200) else None
        if not title:
            continue

        results.append({
            "title": title,
            "url": full_url,
            "location": None,
            "company": None,
            "snippet": None,
        })

        if len(results) >= max_jobs:
            break

    return results


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def parse_generic_ats(html: str, *, source_url: str = "") -> list[dict[str, Any]]:
    """Parse a careers/ATS HTML page and return a list of job dicts.

    This is the simple entry-point that mirrors the interface of other
    source-specific parsers (returns a plain list).  It wraps
    ``parse_generic_ats_full`` and discards the reason string.
    """
    result = parse_generic_ats_full(html, source_url=source_url)
    return result.jobs


def parse_generic_ats_full(
    html: str,
    *,
    source_url: str = "",
) -> GenericAtsParseResult:
    """Parse a careers/ATS HTML page and return a full result with reason.

    Parameters
    ----------
    html:
        Raw HTML content of the page to parse.
    source_url:
        Base URL of the source, used to resolve relative links.  May be
        empty; relative links will be returned as-is in that case.

    Returns
    -------
    GenericAtsParseResult
        ``.jobs`` contains the extracted job dicts; ``.reason`` is set when
        the list is empty.
    """
    if not html or not html.strip():
        return GenericAtsParseResult([], "empty HTML document")

    try:
        soup = BeautifulSoup(html, "html.parser")
    except Exception as exc:  # noqa: BLE001
        return GenericAtsParseResult([], f"HTML parse error: {exc}")

    base_url = source_url or ""

    # ---- Try structured-container selectors first ----
    for selector in _JOB_LIST_SELECTORS:
        try:
            containers = soup.select(selector)
        except Exception:  # noqa: BLE001
            continue
        if not containers:
            continue
        jobs = _extract_jobs_from_containers(containers, base_url)
        if jobs:
            return GenericAtsParseResult(jobs, None)

    # ---- Fallback: <a> tag heuristic scan ----
    jobs = _jobs_from_anchor_fallback(soup, base_url)
    if jobs:
        return GenericAtsParseResult(jobs, None)

    # ---- Nothing found — explain why ----
    all_links = soup.find_all("a", href=True)
    all_text = soup.get_text(" ", strip=True)
    if not all_links:
        reason = "no <a> tags with href found in page"
    elif len(all_text) < 200:
        reason = "page content appears empty or near-empty (possibly JS-rendered)"
    else:
        reason = (
            f"no job listings found using {len(_JOB_LIST_SELECTORS)} CSS selectors "
            f"or anchor heuristics ({len(all_links)} links scanned); "
            "page structure may require a dedicated parser"
        )

    return GenericAtsParseResult([], reason)
