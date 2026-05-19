"""Source discovery: heuristic extraction and classification of candidate
job sources from curated discovery seed pages."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable
from urllib.parse import quote, urljoin, urlparse

from app.db.persistence.source_candidates import (
    extract_domain,
    normalize_url_for_dedupe,
)
from app.sources.discovery_priority import score_source_candidates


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


def compute_combined_score(
    heuristic_score: float,
    *,
    llm_score: float | None = None,
    heuristic_weight: float = 0.4,
) -> float:
    """Compute a combined confidence score from heuristic and LLM scores.

    When *llm_score* is available the combined score blends both signals:
        ``heuristic_weight * heuristic + (1 - heuristic_weight) * llm``

    When *llm_score* is ``None``, the heuristic score is returned unchanged.
    """
    if llm_score is None:
        return heuristic_score
    llm_weight = 1.0 - heuristic_weight
    return round(heuristic_weight * heuristic_score + llm_weight * llm_score, 4)


def is_promotable(
    confidence_score: float,
    source_type: str,
    *,
    llm_score: float | None = None,
) -> bool:
    """Determine if a candidate is promotable to the source registry.

    Uses the combined score (heuristic + LLM) when an LLM score is present.
    """
    if source_type == "unknown":
        return False
    effective = compute_combined_score(confidence_score, llm_score=llm_score)
    return effective >= 0.3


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
    discovery_session_id: str | None = None


def run_discovery(
    *,
    seeds: tuple[dict[str, str], ...] | None = None,
    fetch_fn: Callable[[str], str | None],
    persist_fn: Callable[[ExtractedCandidate, str, str], tuple[bool, bool]],
    discovery_session_id: str | None = None,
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
        discovery_session_id=discovery_session_id,
    )


# ---------------------------------------------------------------------------
# Promotion quality filter helpers
# ---------------------------------------------------------------------------

# Patterns that identify individual job-posting pages (not listing roots).
_INDIVIDUAL_JOB_PAGE_RE = re.compile(
    # Path segment that is a job-ID slug: e.g. /jobs/senior-dev-12345 or /job/987
    r"/(job|offer|offre|position|posting|vacancy|emploi|annonce|opening)s?/[^/]{3,}"
    # Apply pages
    r"|/apply(-now)?(/|$)"
    r"|/application(/|$)"
    # Common query-string job-ID parameters
    r"|[?&](jid|jobId|job_id|gh_jid|lever-job-id|recruitingCategoryId)=",
    re.IGNORECASE,
)

# Patterns that look like genuine listing-root URLs (allowed through even if
# they contain words like "jobs" or "careers").
_LISTING_ROOT_DOMAIN_RE = re.compile(
    r"^https?://(careers|jobs|talent|emploi|recrutement|work)\.",
    re.IGNORECASE,
)

_LISTING_ROOT_PATH_RE = re.compile(
    r"/(careers|jobs|emploi|recrutement|join-us|hiring|offres?-d-emploi?)/?$",
    re.IGNORECASE,
)


def _is_individual_job_page_url(url: str) -> tuple[bool, str]:
    """Return ``(should_reject, reason)``.

    ``True`` means the URL points to an individual job-posting page rather
    than a job-listing root and should be filtered out during bulk promotion.
    """
    if not url:
        return False, ""
    # Allow explicitly root-looking patterns even if they contain job keywords
    if _LISTING_ROOT_DOMAIN_RE.match(url) or _LISTING_ROOT_PATH_RE.search(url):
        return False, ""
    if _INDIVIDUAL_JOB_PAGE_RE.search(url):
        return True, f"individual job page URL pattern matched: {url}"
    return False, ""


# Ordered table: (domain_fragment, parser_name).  First match wins.
_DOMAIN_PARSER_MAP: tuple[tuple[str, str], ...] = (
    ("boards.greenhouse.io", "greenhouse_api"),
    ("job-boards.greenhouse.io", "greenhouse_api"),
    ("jobs.lever.co", "lever_api"),
    ("jobs.eu.lever.co", "lever_api"),
    ("jobs.ashbyhq.com", "ashby_api"),
    ("workday.com", "generic_ats_parser"),
    ("greenhouse.io", "generic_ats_parser"),
    ("lever.co", "generic_ats_parser"),
    ("smartrecruiters.com", "generic_ats_parser"),
    ("welcometothejungle.com", "generic_ats_parser"),
    ("jobvite.com", "generic_ats_parser"),
    ("icims.com", "generic_ats_parser"),
    ("taleo.net", "generic_ats_parser"),
    ("successfactors.com", "generic_ats_parser"),
    ("breezy.hr", "generic_ats_parser"),
    ("recruitee.com", "generic_ats_parser"),
    ("teamtailor.com", "generic_ats_parser"),
    ("ashbyhq.com", "generic_ats_parser"),
    ("bamboohr.com", "generic_ats_parser"),
    ("notion.so", "generic_ats_parser"),
    ("join.com", "generic_ats_parser"),
    ("linkedin.com", "generic_ats_parser"),
    ("apec.fr", "generic_ats_parser"),
    ("indeed.com", "generic_ats_parser"),
    ("hellowork.com", "generic_ats_parser"),
    ("wttj.co", "generic_ats_parser"),
    ("careers-page.com", "generic_ats_parser"),
)


def _first_path_segment(url: str) -> str | None:
    parsed = urlparse(url)
    segment = parsed.path.strip("/").split("/", 1)[0].strip()
    return segment or None


def _with_query(url: str, query: str) -> str:
    separator = "&" if "?" in url else "?"
    return url if query in url else f"{url}{separator}{query}"


def _build_promoted_root_url(discovered_url: str, parser_name: str) -> str:
    """Return the crawl URL to store for a promoted source."""
    if parser_name == "greenhouse_api":
        slug = _first_path_segment(discovered_url)
        if slug:
            return (
                "https://boards-api.greenhouse.io/v1/boards/"
                f"{quote(slug)}/jobs?content=true"
            )
    if parser_name == "lever_api":
        parsed = urlparse(discovered_url)
        slug = _first_path_segment(discovered_url)
        if slug:
            host = "api.eu.lever.co" if parsed.hostname == "jobs.eu.lever.co" else "api.lever.co"
            return f"https://{host}/v0/postings/{quote(slug)}?mode=json"
    if parser_name == "ashby_api":
        slug = _first_path_segment(discovered_url)
        if slug:
            return (
                "https://api.ashbyhq.com/posting-api/job-board/"
                f"{quote(slug)}?includeCompensation=true"
            )
    if parser_name in {"greenhouse_api", "lever_api", "ashby_api"}:
        return _with_query(discovered_url, "mode=json")
    return discovered_url


def _assign_parser_by_domain(url: str) -> str:
    """Return the ``parser_name`` to assign for a promoted source URL.

    All domains map to ``"generic_ats_parser"`` either via the explicit table
    or as a universal fallback, ensuring every promoted source gets a working
    parser entry.
    """
    url_lower = url.lower()
    for domain, parser_name in _DOMAIN_PARSER_MAP:
        if domain in url_lower:
            return parser_name
    return "generic_ats_parser"


def promote_candidate_to_source(
    connection,
    candidate_id: int,
    *,
    parser_name: str | None = None,
    root_url: str | None = None,
    access_mode: str | None = None,
    status: str = "pending",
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
        list_sources,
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

    if candidate.duplicate_of_source_id is not None:
        mark_candidate_promoted(connection, candidate_id, candidate.duplicate_of_source_id)
        return {
            "action": "linked_existing_duplicate",
            "candidate_id": candidate.id,
            "promoted_source_id": candidate.duplicate_of_source_id,
        }

    if candidate.duplicate_of_candidate_id is not None:
        duplicate_candidate = get_source_candidate_by_id(
            connection,
            candidate.duplicate_of_candidate_id,
        )
        if (
            duplicate_candidate is not None
            and duplicate_candidate.promoted_source_id is not None
        ):
            mark_candidate_promoted(
                connection,
                candidate_id,
                duplicate_candidate.promoted_source_id,
            )
            return {
                "action": "linked_duplicate_candidate",
                "candidate_id": candidate.id,
                "promoted_source_id": duplicate_candidate.promoted_source_id,
            }
        raise ValueError(
            f"source candidate {candidate_id} duplicates unresolved candidate "
            f"{candidate.duplicate_of_candidate_id}"
        )

    if not candidate.is_promotable:
        raise ValueError(
            f"source candidate {candidate_id} is not promotable: "
            f"{candidate.rejection_reason or 'insufficient confidence or unknown type'}"
        )

    source_type = map_candidate_type_to_source_type(candidate.source_type_candidate)
    source_name = candidate.source_name or candidate.domain or "unknown"
    promoted_root_url = root_url or candidate.discovered_url

    # Check if source already exists with same lookup key
    existing = get_source_by_lookup_key(
        connection,
        source_name=source_name,
        source_type=source_type,
        root_url=promoted_root_url,
    )
    if existing is not None:
        # Idempotent: link candidate to existing source
        mark_candidate_promoted(connection, candidate_id, existing.id)
        return {
            "action": "linked_existing",
            "candidate_id": candidate.id,
            "promoted_source_id": existing.id,
        }

    promoted_dedupe_key = normalize_url_for_dedupe(promoted_root_url)
    for source in list_sources(connection):
        if not source.root_url:
            continue
        if normalize_url_for_dedupe(source.root_url) == promoted_dedupe_key:
            mark_candidate_promoted(connection, candidate_id, source.id)
            return {
                "action": "linked_existing",
                "candidate_id": candidate.id,
                "promoted_source_id": source.id,
            }

    new_source = create_source(
        connection,
        source_name=source_name,
        source_type=source_type,
        root_url=promoted_root_url,
        access_mode=access_mode or candidate.access_mode_candidate or "html",
        status=status,
        parser_name=parser_name,
        notes=f"Promoted from source candidate {candidate.id}",
    )
    mark_candidate_promoted(connection, candidate_id, new_source.id)

    return {
        "action": "promoted",
        "candidate_id": candidate.id,
        "promoted_source_id": new_source.id,
    }


# ---------------------------------------------------------------------------
# Candidate source type to registry source type mapping
# ---------------------------------------------------------------------------

_CANDIDATE_TYPE_TO_SOURCE_TYPE: dict[str, str] = {
    "job_board": "job_board",
    "remote_job_board": "job_board",
    "company_careers_hub": "careers_site",
    "aggregator": "job_board",
    "unknown": "job_board",
}


def map_candidate_type_to_source_type(candidate_type: str | None) -> str:
    """Map a candidate classification type to a real source registry type."""
    if candidate_type is None:
        return "job_board"
    return _CANDIDATE_TYPE_TO_SOURCE_TYPE.get(candidate_type, "job_board")


# ---------------------------------------------------------------------------
# Bulk promotion pipeline
# ---------------------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class BulkPromotionResult:
    """Summary of a bulk promotion run."""
    candidates_seen: int
    candidates_eligible: int
    candidates_promoted: int
    candidates_skipped_existing: int
    candidates_skipped_already_promoted: int
    candidates_rejected: int
    promoted_source_ids: tuple[int, ...]
    details: tuple[dict, ...]


def bulk_promote_candidates(
    connection,
    *,
    promotable_only: bool = True,
    min_confidence: float | None = None,
    min_llm_score: float | None = None,
    source_type_candidate: str | None = None,
    limit: int | None = None,
    dry_run: bool = False,
) -> BulkPromotionResult:
    """Bulk promote source candidates into the real source registry.

    Applies deterministic rules to select and promote candidates:
    - Filters by promotable flag, confidence threshold, source type
    - Deduplicates against existing source registry entries
    - Skips already-promoted candidates
    - Maps candidate types to registry source types

    Returns a structured result with counts and per-candidate details.
    """
    from app.db.persistence.source_candidates import (
        list_source_candidates,
    )
    from app.db.persistence.sources_registry import (
        list_sources,
    )

    candidates = list_source_candidates(
        connection,
        promotable_only=promotable_only,
        min_confidence=min_confidence,
        min_llm_score=min_llm_score,
        source_type_candidate=source_type_candidate,
        limit=None,
    )
    priority_map = score_source_candidates(connection, candidates)
    candidates = tuple(
        sorted(
            candidates,
            key=lambda candidate: (
                -(priority_map[candidate.id].priority_score),
                candidate.domain or "",
                candidate.discovered_url,
                candidate.id,
            ),
        )
    )
    if limit is not None:
        candidates = candidates[:limit]

    # Build a set of existing source root_urls for fast dedupe
    all_sources = list_sources(connection)
    existing_urls: set[str] = set()
    for src in all_sources:
        if src.root_url:
            existing_urls.add(normalize_url_for_dedupe(src.root_url))

    candidates_seen = len(candidates)
    candidates_eligible = 0
    candidates_promoted = 0
    candidates_skipped_existing = 0
    candidates_skipped_already_promoted = 0
    candidates_rejected = 0
    promoted_source_ids: list[int] = []
    details: list[dict] = []

    for candidate in candidates:
        # Skip already promoted
        if candidate.promoted_source_id is not None:
            candidates_skipped_already_promoted += 1
            details.append({
                "candidate_id": candidate.id,
                "action": "skipped_already_promoted",
                "reason": f"already promoted to source {candidate.promoted_source_id}",
                "priority_score": priority_map[candidate.id].priority_score,
                "priority_band": priority_map[candidate.id].priority_band,
            })
            continue

        # Validate promotable
        if not candidate.is_promotable:
            candidates_rejected += 1
            details.append({
                "candidate_id": candidate.id,
                "action": "rejected",
                "reason": candidate.rejection_reason or "not promotable",
                "priority_score": priority_map[candidate.id].priority_score,
                "priority_band": priority_map[candidate.id].priority_band,
            })
            continue

        # Validate confidence
        if min_confidence is not None and (
            candidate.confidence_score is None
            or candidate.confidence_score < min_confidence
        ):
            candidates_rejected += 1
            details.append({
                "candidate_id": candidate.id,
                "action": "rejected",
                "reason": f"confidence {candidate.confidence_score} below threshold {min_confidence}",
                "priority_score": priority_map[candidate.id].priority_score,
                "priority_band": priority_map[candidate.id].priority_band,
            })
            continue

        # Validate URL
        if not candidate.discovered_url:
            candidates_rejected += 1
            details.append({
                "candidate_id": candidate.id,
                "action": "rejected",
                "reason": "no discovered URL",
                "priority_score": priority_map[candidate.id].priority_score,
                "priority_band": priority_map[candidate.id].priority_band,
            })
            continue

        # Quality filter: reject individual job-posting page URLs
        reject, reject_reason = _is_individual_job_page_url(candidate.discovered_url)
        if reject:
            candidates_rejected += 1
            details.append({
                "candidate_id": candidate.id,
                "action": "rejected",
                "reason": reject_reason,
                "priority_score": priority_map[candidate.id].priority_score,
                "priority_band": priority_map[candidate.id].priority_band,
            })
            continue

        # Dedupe against the actual crawl root that would be registered.
        assigned_parser = _assign_parser_by_domain(candidate.discovered_url)
        promoted_root_url = _build_promoted_root_url(
            candidate.discovered_url,
            assigned_parser,
        )
        candidate_dedupe = normalize_url_for_dedupe(promoted_root_url)
        if candidate_dedupe in existing_urls:
            candidates_skipped_existing += 1
            details.append({
                "candidate_id": candidate.id,
                "action": "skipped_existing",
                "reason": f"source with URL {candidate_dedupe} already registered",
                "priority_score": priority_map[candidate.id].priority_score,
                "priority_band": priority_map[candidate.id].priority_band,
            })
            continue

        candidates_eligible += 1
        source_type = map_candidate_type_to_source_type(
            candidate.source_type_candidate
        )
        source_name = candidate.source_name or candidate.domain or "unknown"

        if dry_run:
            if candidate.duplicate_of_source_id is not None:
                details.append({
                    "candidate_id": candidate.id,
                    "action": "would_link_existing_duplicate",
                    "promoted_source_id": candidate.duplicate_of_source_id,
                    "source_name": source_name,
                    "source_type": source_type,
                    "root_url": promoted_root_url,
                    "confidence_score": candidate.confidence_score,
                    "priority_score": priority_map[candidate.id].priority_score,
                    "priority_band": priority_map[candidate.id].priority_band,
                    "assigned_parser": assigned_parser,
                })
                continue
            details.append({
                "candidate_id": candidate.id,
                "action": "would_promote",
                "source_name": source_name,
                "source_type": source_type,
                "root_url": promoted_root_url,
                "confidence_score": candidate.confidence_score,
                "priority_score": priority_map[candidate.id].priority_score,
                "priority_band": priority_map[candidate.id].priority_band,
                "assigned_parser": assigned_parser,
            })
            continue

        # Actually promote — assign parser_name and set status to active so
        # the new source is immediately crawl-eligible.
        try:
            promoted_access_mode = (
                "api"
                if assigned_parser in {"greenhouse_api", "lever_api", "ashby_api"}
                else None
            )
            result = promote_candidate_to_source(
                connection,
                candidate.id,
                parser_name=assigned_parser,
                root_url=promoted_root_url,
                access_mode=promoted_access_mode,
                status="active",
            )
        except ValueError as exc:
            candidates_rejected += 1
            details.append({
                "candidate_id": candidate.id,
                "action": "rejected",
                "reason": str(exc),
                "priority_score": priority_map[candidate.id].priority_score,
                "priority_band": priority_map[candidate.id].priority_band,
            })
            continue
        promoted_source_id = result["promoted_source_id"]
        existing_urls.add(candidate_dedupe)
        action = str(result["action"])
        if action in {"promoted", "linked_existing", "linked_existing_duplicate", "linked_duplicate_candidate"}:
            promoted_source_ids.append(promoted_source_id)
            candidates_promoted += 1
        details.append({
            "candidate_id": candidate.id,
            "action": action,
            "promoted_source_id": promoted_source_id,
            "source_name": source_name,
            "source_type": source_type,
            "priority_score": priority_map[candidate.id].priority_score,
            "priority_band": priority_map[candidate.id].priority_band,
        })

    return BulkPromotionResult(
        candidates_seen=candidates_seen,
        candidates_eligible=candidates_eligible,
        candidates_promoted=candidates_promoted,
        candidates_skipped_existing=candidates_skipped_existing,
        candidates_skipped_already_promoted=candidates_skipped_already_promoted,
        candidates_rejected=candidates_rejected,
        promoted_source_ids=tuple(promoted_source_ids),
        details=tuple(details),
    )


# ---------------------------------------------------------------------------
# Source catalog summary
# ---------------------------------------------------------------------------

_COVERAGE_SIGNAL_MARKERS = {
    "remote_worldwide": (
        "remote",
        "worldwide",
        "global",
        "anywhere",
        "distributed",
        "nomad",
    ),
    "europe": (
        "euroremote",
        "europe",
        "european",
        " eu ",
        "eu-remote",
    ),
    "france": (
        "france",
        "french",
        ".fr",
        "/fr/",
        "fr-fr",
        "paris",
        "toulouse",
    ),
    "toulouse": (
        "toulouse",
        "occitanie",
    ),
}


def _source_coverage_text(src) -> str:
    return " ".join(
        str(part).lower()
        for part in (src.source_name, src.source_type, src.root_url, src.notes)
        if part
    )


def _source_coverage_signals(src) -> tuple[str, ...]:
    text = _source_coverage_text(src)
    return tuple(
        signal
        for signal, markers in sorted(_COVERAGE_SIGNAL_MARKERS.items())
        if any(marker in text for marker in markers)
    )


def _empty_coverage_signal_bucket() -> dict[str, object]:
    return {
        "crawl_eligible_count": 0,
        "parseable_count": 0,
        "source_count": 0,
    }


def build_catalog_summary(connection) -> dict:
    """Build a deterministic JSON-serializable summary of the source catalog."""
    from app.db.persistence.sources_registry import list_sources
    from app.parsers.registry import get_parser_for_source

    sources = list_sources(connection)

    by_source_type: dict[str, int] = {}
    by_access_mode: dict[str, int] = {}
    by_status: dict[str, int] = {}
    remote_friendly_count = 0
    parseable_count = 0
    crawl_eligible_count = 0
    crawl_eligible_statuses = frozenset({"active", "seed", "discovered", "promoted"})
    crawl_ready_sources: list[dict] = []
    coverage_by_signal: dict[str, dict[str, object]] = {
        signal: _empty_coverage_signal_bucket()
        for signal in sorted(_COVERAGE_SIGNAL_MARKERS)
    }
    crawl_ready_coverage_sources: list[dict] = []

    for src in sources:
        st = src.source_type or "unknown"
        by_source_type[st] = by_source_type.get(st, 0) + 1

        am = src.access_mode or "unknown"
        by_access_mode[am] = by_access_mode.get(am, 0) + 1

        status = src.status or "unknown"
        by_status[status] = by_status.get(status, 0) + 1

        # Heuristic: check if root_url or notes suggest remote-friendly
        url = (src.root_url or "").lower()
        notes = (src.notes or "").lower()
        if any(
            kw in url or kw in notes
            for kw in ("remote", "télétravail", "distributed", "nomad")
        ):
            remote_friendly_count += 1

        has_parser = get_parser_for_source(src.source_name, parser_name=src.parser_name) is not None
        if has_parser:
            parseable_count += 1
        is_crawl_eligible = (
            has_parser and src.root_url and src.status in crawl_eligible_statuses
        )
        if is_crawl_eligible:
            crawl_eligible_count += 1
            crawl_ready_sources.append({
                "source_id": src.id,
                "source_name": src.source_name,
                "root_url": src.root_url,
                "status": src.status,
            })

        coverage_signals = _source_coverage_signals(src)
        for signal in coverage_signals:
            bucket = coverage_by_signal[signal]
            bucket["source_count"] = int(bucket["source_count"]) + 1
            if has_parser:
                bucket["parseable_count"] = int(bucket["parseable_count"]) + 1
            if is_crawl_eligible:
                bucket["crawl_eligible_count"] = (
                    int(bucket["crawl_eligible_count"]) + 1
                )

        if is_crawl_eligible and coverage_signals:
            crawl_ready_coverage_sources.append({
                "coverage_signals": list(coverage_signals),
                "root_url": src.root_url,
                "source_id": src.id,
                "source_name": src.source_name,
                "status": src.status,
            })

    # Openings per source (only for sources that exist in registry)
    openings_by_source: dict[str, int] = {}
    try:
        rows = connection.execute(
            "SELECT s.source_name, s.root_url, COUNT(o.id) "
            "FROM job_openings o "
            "JOIN sources_registry s ON o.source_id = s.id "
            "GROUP BY s.id ORDER BY COUNT(o.id) DESC;"
        ).fetchall()
        for row in rows:
            label = f"{row[0]} | {row[1] or '?'}"
            openings_by_source[label] = row[2]
    except Exception:
        pass  # table may not exist yet

    total_openings = sum(openings_by_source.values())

    return {
        "total_sources": len(sources),
        "by_source_type": dict(sorted(by_source_type.items())),
        "by_access_mode": dict(sorted(by_access_mode.items())),
        "by_status": dict(sorted(by_status.items())),
        "remote_friendly_count": remote_friendly_count,
        "parseable_count": parseable_count,
        "crawl_eligible_count": crawl_eligible_count,
        "crawl_ready_sources": crawl_ready_sources,
        "coverage_monitoring": {
            "basis": "source_registry_metadata",
            "live_crawl_verified": False,
            "signals": coverage_by_signal,
            "crawl_ready_coverage_sources": crawl_ready_coverage_sources,
        },
        "total_openings_collected": total_openings,
        "openings_by_source": openings_by_source,
    }
