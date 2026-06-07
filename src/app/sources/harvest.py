"""Web source discovery harvest from existing registry and seed URLs.

Starts from already registered sources (and optionally explicit seed URLs),
fetches candidate pages, extracts likely new job sources / careers pages /
remote-job aggregators, scores them with deterministic heuristics, and
persists them into source_candidates with dedupe and evidence.
"""

from __future__ import annotations

import concurrent.futures
import logging
import re
from dataclasses import asdict, dataclass
from typing import Callable
from urllib.parse import urljoin, urlparse

from app.db.persistence.source_candidates import (
    extract_domain,
    normalize_url_for_dedupe,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# ATS-specific domains: high-confidence indicators of an ATS endpoint
# ---------------------------------------------------------------------------

ATS_DOMAINS: frozenset[str] = frozenset({
    "greenhouse.io",
    "boards.greenhouse.io",
    "lever.co",
    "jobs.lever.co",
    "smartrecruiters.com",
    "jobs.smartrecruiters.com",
    "workable.com",
    "apply.workable.com",
    "recruitee.com",
    "ashbyhq.com",
    "breezy.hr",
    "jobs.ashbyhq.com",
    "welcometothejungle.com",
    "talent.io",
    "flatchr.io",
    "teamtailor.com",
    "personio.de",
    "bamboohr.com",
    "jobvite.com",
    "icims.com",
    "myworkdayjobs.com",
    "ultipro.com",
})


# ---------------------------------------------------------------------------
# Hostname heuristic patterns
# ---------------------------------------------------------------------------

_HOST_JOB_PATTERNS = re.compile(
    r"(^jobs\.|^careers\.|^career\.|^emploi\.|^recrutement\."
    r"|^talent\.|^join\.|^hire\.|^work\.|^welcome\."
    r"|\.jobs$|\.careers$)",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Path keyword patterns
# ---------------------------------------------------------------------------

_PATH_JOB_KEYWORDS = re.compile(
    r"(/jobs\b|/careers?\b|/openings?\b|/vacancies\b|/emploi\b"
    r"|/offres\b|/recrutement\b|/apply\b|/postuler\b"
    r"|/join[-_]?us\b|/work[-_]?with[-_]?us\b|/work[-_]?for[-_]?us\b"
    r"|/hiring\b|/postes?\b|/stellenangebote\b)",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Anchor text keyword patterns
# ---------------------------------------------------------------------------

_ANCHOR_JOB_KEYWORDS = re.compile(
    r"\b(jobs?\b|careers?\b|openings?\b|work\s+with\s+us|hiring|emplois?\b"
    r"|offres?\b|postuler|vacancies|join\s+us|join\s+our\s+team"
    r"|we.re\s+hiring|postes?\b|recrutement)\b",
    re.IGNORECASE,
)

_ANCHOR_REMOTE_KEYWORDS = re.compile(
    r"\b(remote|anywhere|distributed|nomad|télétravail|teletravail"
    r"|full.?remote|work.?from.?home)\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Excluded domains: noise sources we never want as candidates
# ---------------------------------------------------------------------------

EXCLUDED_DOMAINS: frozenset[str] = frozenset({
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
    "w3.org",
    "schema.org",
    "fonts.googleapis.com",
    "cdnjs.cloudflare.com",
    "unpkg.com",
    "cdn.jsdelivr.net",
})

EXCLUDED_EXTENSIONS: frozenset[str] = frozenset({
    ".png", ".jpg", ".jpeg", ".gif", ".svg", ".ico", ".webp",
    ".pdf", ".zip", ".tar", ".gz", ".bz2", ".xz",
    ".css", ".js", ".json", ".xml", ".rss", ".atom",
    ".mp4", ".mp3", ".avi", ".mov", ".woff", ".woff2", ".ttf", ".eot",
})


# ---------------------------------------------------------------------------
# Candidate type constants
# ---------------------------------------------------------------------------

CANDIDATE_TYPE_JOB_BOARD = "job_board"
CANDIDATE_TYPE_REMOTE_BOARD = "remote_board"
CANDIDATE_TYPE_AGGREGATOR = "aggregator"
CANDIDATE_TYPE_COMPANY_CAREERS = "company_careers"
CANDIDATE_TYPE_ATS_ENDPOINT = "ats_endpoint"
CANDIDATE_TYPE_UNKNOWN = "unknown"

VALID_CANDIDATE_TYPES = frozenset({
    CANDIDATE_TYPE_JOB_BOARD,
    CANDIDATE_TYPE_REMOTE_BOARD,
    CANDIDATE_TYPE_AGGREGATOR,
    CANDIDATE_TYPE_COMPANY_CAREERS,
    CANDIDATE_TYPE_ATS_ENDPOINT,
    CANDIDATE_TYPE_UNKNOWN,
})


# ---------------------------------------------------------------------------
# URL filtering
# ---------------------------------------------------------------------------

def is_harvestable_url(url: str) -> bool:
    """Return True if the URL is a viable harvest candidate."""
    parsed = urlparse(url)
    if not parsed.scheme or parsed.scheme not in ("http", "https"):
        return False
    host = (parsed.hostname or "").lower()
    if not host or "." not in host:
        return False
    for excluded in EXCLUDED_DOMAINS:
        if host == excluded or host.endswith(f".{excluded}"):
            return False
    path_lower = parsed.path.lower()
    for ext in EXCLUDED_EXTENSIONS:
        if path_lower.endswith(ext):
            return False
    return True


# ---------------------------------------------------------------------------
# Link extraction from HTML
# ---------------------------------------------------------------------------

_LINK_RE = re.compile(
    r'<a\s[^>]*href=["\']([^"\']+)["\'][^>]*>(.*?)</a>',
    re.IGNORECASE | re.DOTALL,
)

_TAG_RE = re.compile(r"<[^>]+>")


@dataclass(frozen=True, slots=True)
class ExtractedLink:
    """A single extracted link with metadata."""
    url: str
    normalized_url: str
    anchor_text: str
    domain: str | None


def extract_links_from_html(
    html: str,
    base_url: str,
    *,
    limit: int | None = None,
    include_external_domains: bool = True,
    base_domain: str | None = None,
) -> list[ExtractedLink]:
    """Extract deduplicated links from HTML content."""
    results: list[ExtractedLink] = []
    seen: set[str] = set()

    if base_domain is None:
        base_domain = extract_domain(base_url)

    for match in _LINK_RE.finditer(html):
        if limit is not None and len(results) >= limit:
            break

        href = match.group(1).strip()
        text = _TAG_RE.sub("", match.group(2)).strip()

        if not href or href.startswith("#") or href.startswith("mailto:") or href.startswith("javascript:"):
            continue

        absolute = urljoin(base_url, href)
        normalized = normalize_url_for_dedupe(absolute)

        if normalized in seen:
            continue
        seen.add(normalized)

        if not is_harvestable_url(absolute):
            continue

        link_domain = extract_domain(absolute)

        if not include_external_domains and base_domain and link_domain != base_domain:
            continue

        results.append(ExtractedLink(
            url=absolute,
            normalized_url=normalized,
            anchor_text=text[:500] if text else "",
            domain=link_domain,
        ))

    return results


# ---------------------------------------------------------------------------
# Classification heuristics
# ---------------------------------------------------------------------------

def _is_ats_domain(host: str) -> bool:
    """Check if a hostname belongs to a known ATS provider."""
    for ats in ATS_DOMAINS:
        if host == ats or host.endswith(f".{ats}"):
            return True
    return False


_AGGREGATOR_DOMAINS = frozenset({
    "indeed.com", "glassdoor.com", "glassdoor.fr",
    "jooble.org", "talent.com", "adzuna.com", "adzuna.fr",
    "neuvoo.com", "simplyhired.com", "ziprecruiter.com",
    "monster.com", "monster.fr", "cadremploi.fr",
    "pole-emploi.fr", "francetravail.fr", "apec.fr",
})


def classify_url(
    url: str,
    anchor_text: str = "",
) -> str:
    """Classify a URL into a candidate type using deterministic heuristics.

    Returns one of the CANDIDATE_TYPE_* constants.

    Scoring rules (applied in priority order):
    1. ATS domain match -> ats_endpoint
    2. Aggregator domain match -> aggregator
    3. Remote keywords in host/path/anchor -> remote_board
    4. Job board keywords in host/path/anchor -> job_board
    5. Company careers path patterns -> company_careers
    6. Fallback -> unknown
    """
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    path = parsed.path.lower()

    # 1. ATS domain match
    if _is_ats_domain(host):
        return CANDIDATE_TYPE_ATS_ENDPOINT

    # 2. Aggregator domain match
    for agg_domain in _AGGREGATOR_DOMAINS:
        if host == agg_domain or host.endswith(f".{agg_domain}"):
            return CANDIDATE_TYPE_AGGREGATOR

    combined = f"{host} {path} {anchor_text}"

    # 3. Remote board detection
    has_remote = bool(_ANCHOR_REMOTE_KEYWORDS.search(combined))
    has_job = bool(_ANCHOR_JOB_KEYWORDS.search(combined)) or bool(_PATH_JOB_KEYWORDS.search(path)) or bool(_HOST_JOB_PATTERNS.search(host))

    if has_remote and has_job:
        return CANDIDATE_TYPE_REMOTE_BOARD
    if has_remote and bool(_HOST_JOB_PATTERNS.search(host)):
        return CANDIDATE_TYPE_REMOTE_BOARD

    # 4. Job board patterns
    if bool(_HOST_JOB_PATTERNS.search(host)):
        return CANDIDATE_TYPE_JOB_BOARD
    if bool(_PATH_JOB_KEYWORDS.search(path)) and bool(_ANCHOR_JOB_KEYWORDS.search(anchor_text)):
        return CANDIDATE_TYPE_JOB_BOARD

    # 5. Company careers
    careers_path_re = re.compile(
        r"(/careers?\b|/jobs?\b|/join[-_]?us\b|/we[-_]?hire\b)",
        re.IGNORECASE,
    )
    if careers_path_re.search(path):
        return CANDIDATE_TYPE_COMPANY_CAREERS

    # Anchor text alone for job content
    if bool(_ANCHOR_JOB_KEYWORDS.search(anchor_text)):
        return CANDIDATE_TYPE_JOB_BOARD

    return CANDIDATE_TYPE_UNKNOWN


# ---------------------------------------------------------------------------
# Confidence scoring
# ---------------------------------------------------------------------------

def compute_confidence(
    url: str,
    anchor_text: str = "",
    candidate_type: str = CANDIDATE_TYPE_UNKNOWN,
) -> float:
    """Compute a deterministic confidence score in [0.0, 1.0].

    Transparent scoring rules:
    - Base score by type: ats_endpoint=0.45, job_board=0.35, remote_board=0.40,
      aggregator=0.25, company_careers=0.30, unknown=0.0
    - +0.15 for ATS domain match
    - +0.10 for hostname job patterns (jobs., careers., etc.)
    - +0.10 for path job keywords (/jobs, /careers, etc.)
    - +0.10 for anchor text job keywords
    - +0.05 for remote keywords in anchor/path
    - +0.05 for path segment indicating direct application (/apply, /postuler)
    - Capped at 1.0
    """
    score = 0.0
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    path = parsed.path.lower()

    # Base score by type
    type_scores = {
        CANDIDATE_TYPE_ATS_ENDPOINT: 0.45,
        CANDIDATE_TYPE_JOB_BOARD: 0.35,
        CANDIDATE_TYPE_REMOTE_BOARD: 0.40,
        CANDIDATE_TYPE_AGGREGATOR: 0.25,
        CANDIDATE_TYPE_COMPANY_CAREERS: 0.30,
        CANDIDATE_TYPE_UNKNOWN: 0.0,
    }
    score += type_scores.get(candidate_type, 0.0)

    # ATS domain bonus
    if _is_ats_domain(host):
        score += 0.15

    # Hostname job patterns
    if _HOST_JOB_PATTERNS.search(host):
        score += 0.10

    # Path job keywords
    if _PATH_JOB_KEYWORDS.search(path):
        score += 0.10

    # Anchor text job keywords
    if anchor_text and _ANCHOR_JOB_KEYWORDS.search(anchor_text):
        score += 0.10

    # Remote keywords bonus
    combined = f"{path} {anchor_text}"
    if _ANCHOR_REMOTE_KEYWORDS.search(combined):
        score += 0.05

    # Direct application path bonus
    if re.search(r"/apply\b|/postuler\b|/candidature\b", path, re.IGNORECASE):
        score += 0.05

    return min(round(score, 2), 1.0)


# ---------------------------------------------------------------------------
# Evidence / reasoning string builder
# ---------------------------------------------------------------------------

def build_evidence_notes(
    url: str,
    anchor_text: str,
    candidate_type: str,
    confidence: float,
    discovered_from_url: str | None,
    discovered_from_source_id: int | None,
) -> str:
    """Build a human-readable reasoning string for the candidate."""
    parts: list[str] = []
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    path = parsed.path.lower()

    parts.append(f"type={candidate_type}")
    parts.append(f"confidence={confidence}")

    if _is_ats_domain(host):
        parts.append("signal:ats_domain")
    if _HOST_JOB_PATTERNS.search(host):
        parts.append("signal:hostname_job_pattern")
    if _PATH_JOB_KEYWORDS.search(path):
        parts.append("signal:path_job_keyword")
    if anchor_text and _ANCHOR_JOB_KEYWORDS.search(anchor_text):
        parts.append("signal:anchor_job_keyword")
    if _ANCHOR_REMOTE_KEYWORDS.search(f"{path} {anchor_text}"):
        parts.append("signal:remote_keyword")

    if discovered_from_source_id is not None:
        parts.append(f"from_source_id={discovered_from_source_id}")
    if discovered_from_url:
        parts.append(f"from_url={discovered_from_url}")

    return "; ".join(parts)


# ---------------------------------------------------------------------------
# Harvest candidate dataclass
# ---------------------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class HarvestCandidate:
    """A discovered harvest candidate with full evidence."""
    candidate_url: str
    normalized_url: str
    domain: str | None
    anchor_text: str
    candidate_type: str
    confidence_score: float
    is_promotable: bool
    discovered_from_url: str
    discovered_from_source_id: int | None
    evidence_notes: str
    looks_like: str  # "board_listing" | "careers_homepage" | "direct_application" | "unknown"
    llm_score: float | None = None
    llm_reasoning: str | None = None
    llm_site_type: str | None = None
    llm_geographic_scope: str | None = None
    llm_geographic_focus: str | None = None
    llm_resource_focus: str | None = None


def _infer_looks_like(url: str, candidate_type: str) -> str:
    """Infer whether this looks like a direct application endpoint vs board."""
    path = urlparse(url).path.lower()
    if re.search(r"/apply\b|/postuler\b|/candidature\b|/application\b", path, re.IGNORECASE):
        return "direct_application"
    if candidate_type == CANDIDATE_TYPE_ATS_ENDPOINT:
        return "careers_homepage"
    if candidate_type in (CANDIDATE_TYPE_JOB_BOARD, CANDIDATE_TYPE_REMOTE_BOARD, CANDIDATE_TYPE_AGGREGATOR):
        return "board_listing"
    if candidate_type == CANDIDATE_TYPE_COMPANY_CAREERS:
        return "careers_homepage"
    return "unknown"


def is_harvest_promotable(confidence: float, candidate_type: str) -> bool:
    """Determine if a harvested candidate is promotable."""
    if candidate_type == CANDIDATE_TYPE_UNKNOWN:
        return False
    return confidence >= 0.3


# ---------------------------------------------------------------------------
# Follow-target detection (depth-1 follow for strongly classified pages)
# ---------------------------------------------------------------------------

def identify_follow_target(
    links: list[ExtractedLink],
    base_url: str,
) -> ExtractedLink | None:
    """Identify at most one follow target from a page's links.

    Only returns a link if it is strongly classified as careers/jobs-related
    and belongs to the same domain as the base URL. Returns the highest-
    confidence single follow link.
    """
    base_domain = extract_domain(base_url)
    best: ExtractedLink | None = None
    best_score: float = -1.0

    for link in links:
        if link.domain != base_domain:
            continue
        ctype = classify_url(link.url, link.anchor_text)
        if ctype == CANDIDATE_TYPE_UNKNOWN:
            continue
        conf = compute_confidence(link.url, link.anchor_text, ctype)
        if conf > best_score:
            best_score = conf
            best = link

    if best is not None and best_score >= 0.4:
        return best
    return None


# ---------------------------------------------------------------------------
# Harvest orchestration
# ---------------------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class HarvestReport:
    """Summary of a harvest run."""
    status: str
    sources_used: int
    seed_urls_used: int
    pages_fetched: int
    pages_failed: int
    links_extracted: int
    candidates_discovered: int
    candidates_created: int
    candidates_updated: int
    candidates_skipped_low_confidence: int
    candidates_promotable: int
    follow_targets_fetched: int
    errors: tuple[str, ...]
    discovery_session_id: str | None = None


def run_harvest(
    *,
    source_urls: list[tuple[int | None, str]],
    seed_urls: list[str],
    fetch_fn: Callable[[str], str | None],
    persist_fn: Callable[[HarvestCandidate], tuple[bool, bool]],
    llm_classify_fn: Callable[[str, str, str], object] | None = None,
    llm_min_heuristic: float = 0.2,
    limit_pages: int | None = None,
    limit_links_per_page: int | None = None,
    min_confidence: float = 0.0,
    include_external_domains: bool = True,
    dry_run: bool = False,
    discovery_session_id: str | None = None,
    source_timeout_seconds: int | None = None,
) -> tuple[HarvestReport, list[HarvestCandidate]]:
    """Execute a bounded harvest discovery run.

    Args:
        source_urls: List of (source_id, root_url) from the registry.
        seed_urls: Explicit seed URLs from CLI.
        fetch_fn: Callable(url) -> html_content | None.
        persist_fn: Callable(candidate) -> (created, is_promotable). Ignored in dry_run.
        llm_classify_fn: Optional callable(url, page_content, link_text) -> LLMSourceClassification.
            When provided, candidates with heuristic confidence >= llm_min_heuristic
            are enriched with LLM classification data.
        llm_min_heuristic: Minimum heuristic confidence to trigger LLM classification.
        limit_pages: Max pages to fetch total.
        limit_links_per_page: Max links to extract per page.
        min_confidence: Skip candidates below this threshold.
        include_external_domains: Whether to include links to external domains.
        dry_run: If True, discover but skip persistence.

    Returns:
        (report, all_candidates) tuple.
    """
    pages_fetched = 0
    pages_failed = 0
    links_extracted = 0
    candidates_discovered = 0
    candidates_created = 0
    candidates_updated = 0
    candidates_skipped_low_confidence = 0
    candidates_promotable = 0
    follow_targets_fetched = 0
    errors: list[str] = []
    all_candidates: list[HarvestCandidate] = []
    seen_urls: set[str] = set()

    def _timed_fetch(url: str) -> str | None:
        """Wrap fetch_fn with an optional per-call timeout (Windows-safe).

        Uses a non-blocking executor shutdown to avoid waiting for hung threads
        after a timeout — the background thread may linger until its own
        network timeout expires, but it will not block the main pipeline.
        """
        if source_timeout_seconds is None:
            return fetch_fn(url)
        _executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
        try:
            _future = _executor.submit(fetch_fn, url)
            try:
                return _future.result(timeout=source_timeout_seconds)
            except concurrent.futures.TimeoutError:
                logger.warning(
                    "harvest fetch timeout after %ds: %s", source_timeout_seconds, url
                )
                errors.append(f"fetch_timeout:{url}")
                return None
        finally:
            _executor.shutdown(wait=False)

    # Combine all seed pages to fetch
    pages_to_fetch: list[tuple[int | None, str]] = []
    for source_id, url in source_urls:
        pages_to_fetch.append((source_id, url))
    for url in seed_urls:
        pages_to_fetch.append((None, url))

    for source_id, page_url in pages_to_fetch:
        if limit_pages is not None and pages_fetched >= limit_pages:
            break

        html = _timed_fetch(page_url)
        if html is None:
            pages_failed += 1
            if f"fetch_timeout:{page_url}" not in errors:
                errors.append(f"fetch_failed:{page_url}")
            continue

        pages_fetched += 1
        base_domain = extract_domain(page_url)

        links = extract_links_from_html(
            html,
            page_url,
            limit=limit_links_per_page,
            include_external_domains=include_external_domains,
            base_domain=base_domain,
        )
        links_extracted += len(links)

        # Process links into candidates
        page_candidates = _process_links(
            links=links,
            discovered_from_url=page_url,
            discovered_from_source_id=source_id,
            min_confidence=min_confidence,
            seen_urls=seen_urls,
            llm_classify_fn=llm_classify_fn,
            llm_min_heuristic=llm_min_heuristic,
            page_content=html,
        )

        for candidate in page_candidates:
            candidates_discovered += 1
            all_candidates.append(candidate)

            if candidate.confidence_score < min_confidence:
                candidates_skipped_low_confidence += 1
                continue

            if not dry_run:
                created, promotable = persist_fn(candidate)
                if created:
                    candidates_created += 1
                else:
                    candidates_updated += 1
                if promotable:
                    candidates_promotable += 1
            else:
                if candidate.is_promotable:
                    candidates_promotable += 1

        # Depth-1 follow: try one follow target per seed page
        follow_target = identify_follow_target(links, page_url)
        if follow_target is not None and follow_target.normalized_url not in seen_urls:
            if limit_pages is not None and pages_fetched >= limit_pages:
                continue

            seen_urls.add(follow_target.normalized_url)
            follow_html = _timed_fetch(follow_target.url)
            if follow_html is not None:
                follow_targets_fetched += 1
                pages_fetched += 1

                follow_links = extract_links_from_html(
                    follow_html,
                    follow_target.url,
                    limit=limit_links_per_page,
                    include_external_domains=include_external_domains,
                    base_domain=extract_domain(follow_target.url),
                )
                links_extracted += len(follow_links)

                follow_candidates = _process_links(
                    links=follow_links,
                    discovered_from_url=follow_target.url,
                    discovered_from_source_id=source_id,
                    min_confidence=min_confidence,
                    seen_urls=seen_urls,
                    llm_classify_fn=llm_classify_fn,
                    llm_min_heuristic=llm_min_heuristic,
                    page_content=follow_html,
                )

                for candidate in follow_candidates:
                    candidates_discovered += 1
                    all_candidates.append(candidate)

                    if candidate.confidence_score < min_confidence:
                        candidates_skipped_low_confidence += 1
                        continue

                    if not dry_run:
                        created, promotable = persist_fn(candidate)
                        if created:
                            candidates_created += 1
                        else:
                            candidates_updated += 1
                        if promotable:
                            candidates_promotable += 1
                    else:
                        if candidate.is_promotable:
                            candidates_promotable += 1

    # Sort all_candidates deterministically
    all_candidates.sort(key=lambda c: (c.domain or "", c.normalized_url))

    report = HarvestReport(
        status="ok",
        sources_used=len(source_urls),
        seed_urls_used=len(seed_urls),
        pages_fetched=pages_fetched,
        pages_failed=pages_failed,
        links_extracted=links_extracted,
        candidates_discovered=candidates_discovered,
        candidates_created=candidates_created,
        candidates_updated=candidates_updated,
        candidates_skipped_low_confidence=candidates_skipped_low_confidence,
        candidates_promotable=candidates_promotable,
        follow_targets_fetched=follow_targets_fetched,
        errors=tuple(errors),
        discovery_session_id=discovery_session_id,
    )

    return report, all_candidates


def _process_links(
    *,
    links: list[ExtractedLink],
    discovered_from_url: str,
    discovered_from_source_id: int | None,
    min_confidence: float,
    seen_urls: set[str],
    llm_classify_fn: Callable[[str, str, str], object] | None = None,
    llm_min_heuristic: float = 0.2,
    page_content: str = "",
) -> list[HarvestCandidate]:
    """Classify and score extracted links into harvest candidates."""
    candidates: list[HarvestCandidate] = []

    for link in links:
        if link.normalized_url in seen_urls:
            continue
        seen_urls.add(link.normalized_url)

        candidate_type = classify_url(link.url, link.anchor_text)
        confidence = compute_confidence(link.url, link.anchor_text, candidate_type)
        promotable = is_harvest_promotable(confidence, candidate_type)
        looks_like = _infer_looks_like(link.url, candidate_type)

        evidence = build_evidence_notes(
            link.url,
            link.anchor_text,
            candidate_type,
            confidence,
            discovered_from_url,
            discovered_from_source_id,
        )

        # LLM enrichment for candidates above heuristic threshold
        llm_score = None
        llm_reasoning = None
        llm_site_type = None
        llm_geographic_scope = None
        llm_geographic_focus = None
        llm_resource_focus = None

        if llm_classify_fn is not None and confidence >= llm_min_heuristic:
            try:
                classification = llm_classify_fn(
                    link.url,
                    page_content,
                    link.anchor_text,
                )
                llm_score = classification.relevance_score
                llm_reasoning = classification.reasoning
                llm_site_type = classification.site_type
                llm_geographic_scope = classification.geographic_scope
                llm_geographic_focus = classification.geographic_focus
                llm_resource_focus = classification.resource_focus
            except Exception:
                pass  # LLM failure is non-fatal; heuristic score stands

        candidates.append(HarvestCandidate(
            candidate_url=link.url,
            normalized_url=link.normalized_url,
            domain=link.domain,
            anchor_text=link.anchor_text,
            candidate_type=candidate_type,
            confidence_score=confidence,
            is_promotable=promotable,
            discovered_from_url=discovered_from_url,
            discovered_from_source_id=discovered_from_source_id,
            evidence_notes=evidence,
            looks_like=looks_like,
            llm_score=llm_score,
            llm_reasoning=llm_reasoning,
            llm_site_type=llm_site_type,
            llm_geographic_scope=llm_geographic_scope,
            llm_geographic_focus=llm_geographic_focus,
            llm_resource_focus=llm_resource_focus,
        ))

    return candidates
