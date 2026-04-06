"""LLM-based careers URL auto-discovery.

For companies with a known domain but no careers_url, fetches the homepage
and asks the LLM to identify the careers/jobs link.  Falls back to regex
patterns when the LLM cannot help.

The module follows the same pluggable-fetcher and generate_fn patterns used
elsewhere (company_evidence_harvest, llm_careers, company_analyst).
"""

from __future__ import annotations

import json
import logging
import re
import sqlite3
from dataclasses import dataclass, field
from typing import Callable, Sequence
from urllib.parse import urljoin, urlparse

log = logging.getLogger(__name__)

# Type aliases matching existing conventions
FetcherFn = Callable[[str], str | None]
GenerateFn = Callable[..., str]


# ---------------------------------------------------------------------------
# Result dataclass
# ---------------------------------------------------------------------------

@dataclass(slots=True)
class CareersDiscoveryResult:
    """Result of careers URL discovery for one company."""
    company_id: int
    domain: str
    discovered_url: str | None = None
    method: str = ""          # "llm", "regex", or ""
    candidates_found: int = 0
    error: str | None = None


# ---------------------------------------------------------------------------
# LLM prompt
# ---------------------------------------------------------------------------

_SYSTEM_PROMPT = (
    "You are a structured data extraction assistant. You identify careers "
    "and jobs page links from website homepages. You ONLY output valid JSON "
    "— no markdown fences, no explanation, no commentary."
)

_DISCOVERY_PROMPT = """\
Analyze this company homepage and find the link to their careers or jobs page.

Look for links that lead to:
- A careers page listing job openings
- A jobs board or recruitment page
- A "join us" or "we're hiring" page
- An ATS (applicant tracking system) page
- A "recrutement", "emploi", "offres", "postes" page (French companies)

Return a JSON object with:
- "careers_url": the absolute URL of the careers/jobs page (string or null)
- "confidence": how confident you are this is correct: "high", "medium", or "low"
- "reasoning": one sentence explaining why you chose this link

If no careers/jobs page link is found, return:
{{"careers_url": null, "confidence": "low", "reasoning": "No careers link found"}}

Output ONLY the JSON object, nothing else.

Company: {company_name}
Homepage URL: {homepage_url}

Page content:
{content}"""


# ---------------------------------------------------------------------------
# Link extraction from HTML (reused pattern from evidence harvest)
# ---------------------------------------------------------------------------

_LINK_RE = re.compile(
    r'<a\s[^>]*href=["\']([^"\']+)["\'][^>]*>(.*?)</a>',
    re.IGNORECASE | re.DOTALL,
)
_TAG_RE = re.compile(r"<[^>]+>")

_CAREERS_PATH_RE = re.compile(
    r"(/careers?\b|/jobs?\b|/openings?\b|/vacancies\b|/emploi\b"
    r"|/offres\b|/recrutement\b|/hiring\b|/postes?\b"
    r"|/join[-_]?us\b|/work[-_]?with[-_]?us\b|/join[-_]?our[-_]?team\b"
    r"|/we-are-hiring\b|/nous-recrutons\b)",
    re.IGNORECASE,
)

_CAREERS_ANCHOR_RE = re.compile(
    r"\b(careers?\b|jobs?\b|openings?\b|hiring\b|join\s+us\b"
    r"|recrutement\b|emploi\b|offres?\b|postes?\b"
    r"|nous\s+recrutons\b|rejoignez[\s-]nous\b"
    r"|we.re\s+hiring\b|work\s+with\s+us\b)",
    re.IGNORECASE,
)


def _extract_links(html: str, base_url: str,
                   limit: int = 200) -> list[tuple[str, str]]:
    """Extract (absolute_url, anchor_text) from HTML."""
    results: list[tuple[str, str]] = []
    seen: set[str] = set()
    for match in _LINK_RE.finditer(html):
        if len(results) >= limit:
            break
        href = match.group(1).strip()
        if not href or href.startswith(("#", "mailto:", "javascript:", "tel:")):
            continue
        absolute = urljoin(base_url, href)
        lower = absolute.lower()
        if lower in seen:
            continue
        seen.add(lower)
        text = _TAG_RE.sub("", match.group(2)).strip()[:300]
        results.append((absolute, text))
    return results


def _regex_find_careers_url(html: str, base_url: str) -> str | None:
    """Find careers URL using regex patterns on path and anchor text."""
    links = _extract_links(html, base_url, limit=200)
    for link_url, anchor in links:
        path = urlparse(link_url).path
        if _CAREERS_PATH_RE.search(path):
            return link_url
        if _CAREERS_ANCHOR_RE.search(anchor):
            return link_url
    return None


# ---------------------------------------------------------------------------
# LLM JSON parsing (reused pattern from llm_careers)
# ---------------------------------------------------------------------------

def _parse_llm_json(text: str) -> dict:
    """Best-effort extraction of a JSON object from LLM output."""
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*\n?", "", text)
    text = re.sub(r"\n?```\s*$", "", text)
    text = text.strip()

    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
        return {}
    except json.JSONDecodeError:
        pass

    match = re.search(r"\{.*\}", text, flags=re.DOTALL)
    if match:
        try:
            parsed = json.loads(match.group())
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass

    return {}


# ---------------------------------------------------------------------------
# HTML simplification (lightweight, for homepage — not full llm_careers)
# ---------------------------------------------------------------------------

def _simplify_for_discovery(html: str, base_url: str,
                            max_chars: int = 8000) -> str:
    """Simplify HTML to link-focused text for careers URL discovery.

    Extracts all links with their anchor text, plus a brief text summary.
    Optimized for link discovery (not job extraction).
    """
    links = _extract_links(html, base_url, limit=200)
    parts: list[str] = []
    parts.append("Links found on the page:")
    for url, anchor in links:
        if anchor:
            parts.append(f"- {anchor} → {url}")
        else:
            parts.append(f"- {url}")

    result = "\n".join(parts)
    if len(result) > max_chars:
        result = result[:max_chars] + "\n[... truncated ...]"
    return result


# ---------------------------------------------------------------------------
# Core discovery function
# ---------------------------------------------------------------------------

def discover_careers_url(
    html: str,
    base_url: str,
    company_name: str,
    *,
    generate_fn: GenerateFn | None = None,
) -> tuple[str | None, str]:
    """Discover the careers page URL from a homepage's HTML.

    Tries regex first (fast, no LLM cost). Falls back to LLM if regex
    fails and a generate_fn is provided.

    Args:
        html: Raw HTML of the homepage.
        base_url: The homepage URL (for resolving relative links).
        company_name: Company name for the LLM prompt.
        generate_fn: Callable matching ollama_client.generate signature.

    Returns:
        (url_or_none, method) where method is "regex", "llm", or "".
    """
    if not html or not html.strip():
        return None, ""

    # Try regex first — fast and deterministic
    regex_url = _regex_find_careers_url(html, base_url)
    if regex_url:
        return regex_url, "regex"

    # Fall back to LLM
    if generate_fn is None:
        return None, ""

    content = _simplify_for_discovery(html, base_url)
    prompt = _DISCOVERY_PROMPT.format(
        company_name=company_name,
        homepage_url=base_url,
        content=content,
    )

    try:
        raw = generate_fn(
            prompt,
            model="qwen3:8b",
            system=_SYSTEM_PROMPT,
            temperature=0.1,
        )
    except Exception as exc:
        log.warning("LLM careers discovery failed for %s: %s", company_name, exc)
        return None, ""

    parsed = _parse_llm_json(raw)
    url = parsed.get("careers_url")
    confidence = parsed.get("confidence", "low")

    if not url or not isinstance(url, str) or not url.strip():
        return None, ""

    url = url.strip()

    # Validate URL has a scheme
    if not url.startswith(("http://", "https://")):
        url = urljoin(base_url, url)

    # Reject low-confidence results that look like the homepage itself
    parsed_discovered = urlparse(url)
    parsed_home = urlparse(base_url)
    if (parsed_discovered.netloc == parsed_home.netloc
            and parsed_discovered.path.rstrip("/") == parsed_home.path.rstrip("/")):
        return None, ""

    return url, "llm"


# ---------------------------------------------------------------------------
# Batch discovery pipeline
# ---------------------------------------------------------------------------

def run_careers_discovery(
    connection: sqlite3.Connection,
    *,
    fetcher: FetcherFn | None = None,
    generate_fn: GenerateFn | None = None,
    limit: int | None = None,
    dry_run: bool = False,
) -> dict:
    """Discover careers URLs for companies missing them.

    Selects companies where domain IS NOT NULL and careers_url IS NULL,
    fetches home pages, and runs LLM + regex discovery.

    Returns a summary dict.
    """
    query = (
        "SELECT id, canonical_name, domain FROM companies "
        "WHERE domain IS NOT NULL "
        "AND (careers_url IS NULL OR careers_url = '') "
        "ORDER BY id ASC"
    )
    params: list[object] = []
    if limit is not None and limit > 0:
        query += " LIMIT ?"
        params.append(limit)

    rows = connection.execute(query, params).fetchall()

    results: list[CareersDiscoveryResult] = []
    discovered_count = 0

    for company_id, canonical_name, domain in rows:
        homepage = f"https://{domain}"
        name = canonical_name or domain

        result = CareersDiscoveryResult(
            company_id=company_id,
            domain=domain,
        )

        # Fetch homepage
        html: str | None = None
        if fetcher is not None:
            try:
                html = fetcher(homepage)
            except Exception as exc:
                result.error = f"fetch_failed: {exc}"
                results.append(result)
                continue

        if not html:
            result.error = "no_html"
            results.append(result)
            continue

        # Discover
        url, method = discover_careers_url(
            html, homepage, name, generate_fn=generate_fn,
        )

        if url:
            result.discovered_url = url
            result.method = method
            discovered_count += 1

            if not dry_run:
                connection.execute(
                    "UPDATE companies SET careers_url = ?, updated_at = CURRENT_TIMESTAMP "
                    "WHERE id = ? AND (careers_url IS NULL OR careers_url = '');",
                    (url, company_id),
                )
                connection.commit()

        results.append(result)

    return {
        "companies_checked": len(rows),
        "careers_discovered": discovered_count,
        "results": [
            {
                "company_id": r.company_id,
                "domain": r.domain,
                "discovered_url": r.discovered_url,
                "method": r.method,
                "error": r.error,
            }
            for r in results
        ],
    }
