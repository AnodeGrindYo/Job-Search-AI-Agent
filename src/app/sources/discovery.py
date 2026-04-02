"""Source discovery: heuristic extraction and classification of candidate
job sources from curated discovery seed pages."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable
from urllib.parse import urljoin, urlparse

from app.db.persistence.source_candidates import (
    extract_domain,
    normalize_url_for_dedupe,
)


# ---------------------------------------------------------------------------
# Discovery seeds: curated hub pages known to link to job boards / career sites
# ---------------------------------------------------------------------------

DISCOVERY_SEEDS: tuple[dict[str, str], ...] = (
    {
        "url": "https://github.com/tramcar/awesome-job-boards",
        "method": "awesome_list",
        "query": "awesome job boards list",
    },
    {
        "url": "https://github.com/lukasz-madon/awesome-remote-job",
        "method": "awesome_list",
        "query": "awesome remote job resources",
    },
    {
        "url": "https://github.com/poteto/hiring-without-whiteboards",
        "method": "awesome_list",
        "query": "hiring without whiteboards company list",
    },
    {
        "url": "https://www.yourdigitalresource.com/post/top-remote-job-websites",
        "method": "hub_page",
        "query": "top remote job sites list",
    },
    {
        "url": "https://remoteok.com/remote-dev-jobs",
        "method": "job_board_index",
        "query": "remote dev jobs aggregator",
    },
    {
        "url": "https://weworkremotely.com/categories/remote-programming-jobs",
        "method": "job_board_index",
        "query": "remote programming jobs",
    },
    {
        "url": "https://www.workingnomads.com/jobs",
        "method": "job_board_index",
        "query": "digital nomad jobs",
    },
)


# ---------------------------------------------------------------------------
# URL classification heuristics
# ---------------------------------------------------------------------------

_JOB_BOARD_PATTERNS = re.compile(
    r"(job[s\-]?board|emploi|offres|career[s]?|recruit|hiring|job[-\s]?list"
    r"|job[-\s]?search|talent|vacancies|positions|travail|recrutement"
    r"|stellenangebote|ofertas)",
    re.IGNORECASE,
)

_REMOTE_PATTERNS = re.compile(
    r"(remote|télétravail|teletravail|distributed|anywhere|nomad|wfh"
    r"|work.from.home|fully.remote)",
    re.IGNORECASE,
)

_AGGREGATOR_PATTERNS = re.compile(
    r"(aggregat|meta.?search|multi.?board|compare.?job|all.?jobs"
    r"|job.?engine|scraper|indeed|glassdoor|jooble|talent\.com|adzuna"
    r"|google.*jobs|linkedin.*jobs)",
    re.IGNORECASE,
)

_COMPANY_CAREERS_PATTERNS = re.compile(
    r"(\/careers?\b|\/jobs?\b|\/join[_-]?us|\/we.?hire|\.workable\.com"
    r"|\.lever\.co|\.greenhouse\.io|\.breezy\.hr|\.recruitee\.com"
    r"|\.ashbyhq\.com|jobs\.lever\.co|boards\.greenhouse\.io)",
    re.IGNORECASE,
)

_EXCLUDED_DOMAINS = frozenset({
    "github.com",
    "gitlab.com",
    "bitbucket.org",
    "stackoverflow.com",
    "reddit.com",
    "twitter.com",
    "x.com",
    "facebook.com",
    "linkedin.com",
    "youtube.com",
    "wikipedia.org",
    "google.com",
    "amazon.com",
    "apple.com",
    "microsoft.com",
    "t.co",
    "bit.ly",
    "imgur.com",
    "medium.com",
    "dev.to",
    "news.ycombinator.com",
})

_EXCLUDED_EXTENSIONS = frozenset({
    ".png", ".jpg", ".jpeg", ".gif", ".svg", ".ico", ".webp",
    ".pdf", ".zip", ".tar", ".gz",
    ".css", ".js", ".json", ".xml",
    ".mp4", ".mp3", ".avi", ".mov",
})


def _is_candidate_url(url: str) -> bool:
    """Return True if the URL looks like it could be a job source."""
    parsed = urlparse(url)
    if not parsed.scheme or parsed.scheme not in ("http", "https"):
        return False
    host = (parsed.hostname or "").lower()
    if not host or "." not in host:
        return False
    # Check excluded domains
    for excluded in _EXCLUDED_DOMAINS:
        if host == excluded or host.endswith(f".{excluded}"):
            return False
    # Check excluded file extensions
    path_lower = parsed.path.lower()
    for ext in _EXCLUDED_EXTENSIONS:
        if path_lower.endswith(ext):
            return False
    return True


def classify_candidate_url(url: str, *, link_text: str = "") -> str:
    """Classify a URL into a source type category.

    Returns one of: job_board, remote_job_board, company_careers_hub,
    aggregator, unknown.
    """
    combined = f"{url} {link_text}"

    if _AGGREGATOR_PATTERNS.search(combined):
        return "aggregator"

    is_remote = bool(_REMOTE_PATTERNS.search(combined))
    is_job_board = bool(_JOB_BOARD_PATTERNS.search(combined))
    is_careers = bool(_COMPANY_CAREERS_PATTERNS.search(url))

    if is_job_board and is_remote:
        return "remote_job_board"
    if is_job_board:
        return "job_board"
    if is_careers:
        return "company_careers_hub"
    if is_remote:
        return "remote_job_board"

    return "unknown"


def score_candidate(
    url: str,
    *,
    link_text: str = "",
    source_type: str = "unknown",
) -> float:
    """Compute a heuristic confidence score in [0.0, 1.0]."""
    score = 0.0

    if source_type in ("job_board", "remote_job_board"):
        score += 0.4
    elif source_type == "company_careers_hub":
        score += 0.3
    elif source_type == "aggregator":
        score += 0.2

    combined = f"{url} {link_text}"

    if _JOB_BOARD_PATTERNS.search(combined):
        score += 0.2
    if _REMOTE_PATTERNS.search(combined):
        score += 0.1
    if _COMPANY_CAREERS_PATTERNS.search(url):
        score += 0.1

    # Bonus for having clear job-related path segments
    parsed = urlparse(url)
    path = parsed.path.lower()
    if any(seg in path for seg in ("/jobs", "/careers", "/emploi", "/offres")):
        score += 0.1

    return min(score, 1.0)


def is_promotable(confidence_score: float, source_type: str) -> bool:
    """Determine if a candidate is promotable to the source registry."""
    if source_type == "unknown":
        return False
    return confidence_score >= 0.3


@dataclass(frozen=True, slots=True)
class ExtractedCandidate:
    """An extracted candidate URL from a discovery page."""
    url: str
    link_text: str
    source_type: str
    confidence_score: float
    is_promotable: bool
    domain: str | None
    discovered_from_url: str


def extract_links_from_html(html: str, base_url: str) -> list[tuple[str, str]]:
    """Extract (absolute_url, link_text) pairs from HTML content.

    Uses a simple regex approach to avoid requiring an HTML parser dependency.
    """
    results: list[tuple[str, str]] = []
    seen: set[str] = set()

    for match in re.finditer(
        r'<a\s[^>]*href=["\']([^"\']+)["\'][^>]*>(.*?)</a>',
        html,
        re.IGNORECASE | re.DOTALL,
    ):
        href = match.group(1).strip()
        text = re.sub(r"<[^>]+>", "", match.group(2)).strip()

        if not href or href.startswith("#") or href.startswith("mailto:"):
            continue

        absolute = urljoin(base_url, href)
        dedupe = normalize_url_for_dedupe(absolute)
        if dedupe in seen:
            continue
        seen.add(dedupe)
        results.append((absolute, text))

    return results


def extract_candidates_from_html(
    html: str,
    *,
    base_url: str,
    discovery_method: str = "hub_page",
) -> list[ExtractedCandidate]:
    """Parse HTML and extract candidate job source URLs."""
    links = extract_links_from_html(html, base_url)
    candidates: list[ExtractedCandidate] = []

    for url, text in links:
        if not _is_candidate_url(url):
            continue

        source_type = classify_candidate_url(url, link_text=text)
        conf = score_candidate(url, link_text=text, source_type=source_type)
        promotable = is_promotable(conf, source_type)

        candidates.append(ExtractedCandidate(
            url=url,
            link_text=text,
            source_type=source_type,
            confidence_score=round(conf, 2),
            is_promotable=promotable,
            domain=extract_domain(url),
            discovered_from_url=base_url,
        ))

    return candidates


@dataclass(frozen=True, slots=True)
class DiscoveryReport:
    """Summary of a discovery run."""
    pages_scanned: int
    links_seen: int
    candidates_discovered: int
    candidates_created: int
    candidates_updated: int
    candidates_promotable: int
    candidates_rejected: int


def run_discovery(
    *,
    seeds: tuple[dict[str, str], ...] | None = None,
    fetch_fn: Callable[[str], str | None],
    persist_fn: Callable[[ExtractedCandidate, str, str], tuple[bool, bool]],
) -> DiscoveryReport:
    """Execute a bounded discovery run.

    Args:
        seeds: Discovery seed definitions. Defaults to DISCOVERY_SEEDS.
        fetch_fn: Callable that takes a URL and returns HTML content or None.
        persist_fn: Callable(candidate, method, query) -> (created, is_promotable).
    """
    if seeds is None:
        seeds = DISCOVERY_SEEDS

    pages_scanned = 0
    links_seen = 0
    candidates_discovered = 0
    candidates_created = 0
    candidates_updated = 0
    candidates_promotable = 0
    candidates_rejected = 0

    for seed in seeds:
        url = seed["url"]
        method = seed.get("method", "hub_page")
        query = seed.get("query", "")

        html = fetch_fn(url)
        if html is None:
            continue

        pages_scanned += 1
        extracted = extract_candidates_from_html(
            html,
            base_url=url,
            discovery_method=method,
        )
        links_seen += len(extract_links_from_html(html, url))

        for candidate in extracted:
            candidates_discovered += 1
            created, promotable = persist_fn(candidate, method, query)
            if created:
                candidates_created += 1
            else:
                candidates_updated += 1
            if promotable:
                candidates_promotable += 1
            else:
                candidates_rejected += 1

    return DiscoveryReport(
        pages_scanned=pages_scanned,
        links_seen=links_seen,
        candidates_discovered=candidates_discovered,
        candidates_created=candidates_created,
        candidates_updated=candidates_updated,
        candidates_promotable=candidates_promotable,
        candidates_rejected=candidates_rejected,
    )


def promote_candidate_to_source(
    connection,
    candidate_id: int,
) -> dict:
    """Promote a source candidate to the source registry.

    Returns a dict with the promotion result for JSON serialization.
    Raises ValueError if candidate is not found or not promotable.
    """
    from app.db.persistence.source_candidates import (
        get_source_candidate_by_id,
        mark_candidate_promoted,
    )
    from app.db.persistence.sources_registry import (
        get_source_by_lookup_key,
        create_source,
    )

    candidate = get_source_candidate_by_id(connection, candidate_id)
    if candidate is None:
        raise ValueError(f"source candidate {candidate_id} not found")

    if candidate.promoted_source_id is not None:
        # Already promoted - idempotent
        return {
            "action": "already_promoted",
            "candidate_id": candidate.id,
            "promoted_source_id": candidate.promoted_source_id,
        }

    if not candidate.is_promotable:
        raise ValueError(
            f"source candidate {candidate_id} is not promotable: "
            f"{candidate.rejection_reason or 'insufficient confidence or unknown type'}"
        )

    source_type = candidate.source_type_candidate or "job_board"
    source_name = candidate.source_name or candidate.domain or "unknown"

    # Check if source already exists with same lookup key
    existing = get_source_by_lookup_key(
        connection,
        source_name=source_name,
        source_type=source_type,
        root_url=candidate.discovered_url,
    )
    if existing is not None:
        # Idempotent: link candidate to existing source
        mark_candidate_promoted(connection, candidate_id, existing.id)
        return {
            "action": "linked_existing",
            "candidate_id": candidate.id,
            "promoted_source_id": existing.id,
        }

    new_source = create_source(
        connection,
        source_name=source_name,
        source_type=source_type,
        root_url=candidate.discovered_url,
        access_mode=candidate.access_mode_candidate or "html",
        status="pending",
        notes=f"Promoted from source candidate {candidate.id}",
    )
    mark_candidate_promoted(connection, candidate_id, new_source.id)

    return {
        "action": "promoted",
        "candidate_id": candidate.id,
        "promoted_source_id": new_source.id,
    }
