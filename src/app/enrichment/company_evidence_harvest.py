"""Company evidence harvest pipeline.

Enriches company intelligence by scanning known URLs (domain, careers_url,
spontaneous_application_url, linked opening URLs, source root URLs) and
extracting structured evidence about what the company does, where to apply,
and how relevant it is for the user's target roles.

Deterministic and rule-based. No LLM calls. No hidden network behavior.
Web fetching is isolated behind a pluggable fetcher callable.
"""

from __future__ import annotations

import re
import sqlite3
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Callable, Sequence
from urllib.parse import urljoin, urlparse


# ---------------------------------------------------------------------------
# ATS domain list (reuses sources/harvest.py; duplicated to avoid coupling)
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
# Signal detection patterns
# ---------------------------------------------------------------------------

_CAREERS_PATH_RE = re.compile(
    r"(/careers?\b|/jobs?\b|/openings?\b|/vacancies\b|/emploi\b"
    r"|/offres\b|/recrutement\b|/hiring\b|/postes?\b"
    r"|/join[-_]?us\b|/work[-_]?with[-_]?us\b|/join[-_]?our[-_]?team\b"
    r"|/we-are-hiring\b|/nous-recrutons\b)",
    re.IGNORECASE,
)

_APPLICATION_PATH_RE = re.compile(
    r"(/apply\b|/postuler\b|/candidature\b|/candidater\b"
    r"|/application\b|/submit\b|/bewerbung\b)",
    re.IGNORECASE,
)

_SPONTANEOUS_RE = re.compile(
    r"(candidature\s+spontan|spontaneous\s+application"
    r"|open\s+application|envoyer\s+cv|envoyez.*cv"
    r"|speculative\s+application|initiative.*bewerbung"
    r"|postuler\s+librement|candidature\s+libre)",
    re.IGNORECASE,
)

_CONTACT_FORM_RE = re.compile(
    r"(/contact\b|/nous-contacter\b|/contact-us\b"
    r"|/formulaire\b|/form\b)",
    re.IGNORECASE,
)

_REMOTE_RE = re.compile(
    r"\b(full[- ]?remote|100\s*%\s*remote|télétravail\s+complet"
    r"|remote\s+ok|remote\s+possible|remote\s+friendly"
    r"|remote|télétravail|teletravail|distanciel"
    r"|hybrid|hybride)\b",
    re.IGNORECASE,
)

_TOULOUSE_RE = re.compile(
    r"\b(toulouse|labège|balma|blagnac|colomiers"
    r"|ramonville|tournefeuille|cugnaux|basso\s+cambo)\b",
    re.IGNORECASE,
)

_FRANCE_RE = re.compile(
    r"\b(france|paris|lyon|bordeaux|nantes|marseille"
    r"|strasbourg|lille|montpellier|rennes|grenoble)\b",
    re.IGNORECASE,
)

_AI_RE = re.compile(
    r"\b(machine\s+learning|artificial\s+intelligence|\bAI\b"
    r"|deep\s+learning|neural\s+net|NLP|natural\s+language"
    r"|computer\s+vision|LLM|GPT|transformer"
    r"|tensorflow|pytorch|keras)\b",
    re.IGNORECASE,
)

_DATA_RE = re.compile(
    r"\b(data\s+engineer|data\s+scientist|data\s+analyst"
    r"|big\s+data|hadoop|spark|ETL|data\s+pipeline"
    r"|data\s+warehouse|data\s+lake)\b",
    re.IGNORECASE,
)

_SOFTWARE_RE = re.compile(
    r"\b(software\s+engineer|développeur|developer|backend"
    r"|fullstack|full[- ]stack|devops|SRE|site\s+reliability"
    r"|cloud\s+engineer|python|java|golang|rust|node\.?js"
    r"|automation|CI\s*/?\s*CD|kubernetes|docker)\b",
    re.IGNORECASE,
)

_HIRING_RE = re.compile(
    r"\b(we.re\s+hiring|on\s+recrute|nous\s+recrutons"
    r"|join\s+us|join\s+our\s+team|rejoignez"
    r"|looking\s+for|recherch|hiring\s+now"
    r"|current\s+openings|postes?\s+ouverts?)\b",
    re.IGNORECASE,
)


# ---------------------------------------------------------------------------
# Link extraction (lightweight, HTML only)
# ---------------------------------------------------------------------------

_LINK_RE = re.compile(
    r'<a\s[^>]*href=["\']([^"\']+)["\'][^>]*>(.*?)</a>',
    re.IGNORECASE | re.DOTALL,
)
_TAG_RE = re.compile(r"<[^>]+>")

# Email extraction patterns
_MAILTO_RE = re.compile(
    r'mailto:([a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,})',
    re.IGNORECASE,
)
_RECRUITMENT_EMAIL_RE = re.compile(
    r'\b(?:recrutement|recruitment|rh|hr|jobs?|careers?|contact|talent'
    r'|candidatures?|apply|emploi)\b[^@\s]*@[a-zA-Z0-9._\-]+\.[a-zA-Z]{2,}',
    re.IGNORECASE,
)
_EMAIL_RE = re.compile(
    r'\b[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}\b',
    re.IGNORECASE,
)


def _extract_links(html: str, base_url: str, limit: int = 200) -> list[tuple[str, str]]:
    """Extract (absolute_url, anchor_text) from HTML, up to limit."""
    results: list[tuple[str, str]] = []
    seen: set[str] = set()
    for match in _LINK_RE.finditer(html):
        if len(results) >= limit:
            break
        href = match.group(1).strip()
        if not href or href.startswith("#") or href.startswith("javascript:"):
            continue
        if href.startswith("mailto:"):
            continue  # emails handled separately via _extract_emails
        absolute = urljoin(base_url, href)
        lower = absolute.lower()
        if lower in seen:
            continue
        seen.add(lower)
        text = _TAG_RE.sub("", match.group(2)).strip()[:300]
        results.append((absolute, text))
    return results


# ---------------------------------------------------------------------------
# Evidence dataclass
# ---------------------------------------------------------------------------

@dataclass(slots=True)
class CompanyEvidenceResult:
    """Structured evidence collected for one company."""
    company_id: int
    evidence_urls_scanned: list[str] = field(default_factory=list)
    careers_pages_found: list[str] = field(default_factory=list)
    application_pages_found: list[str] = field(default_factory=list)
    spontaneous_application_pages_found: list[str] = field(default_factory=list)
    ats_domains_found: list[str] = field(default_factory=list)
    remote_signals_found: list[str] = field(default_factory=list)
    toulouse_signals_found: list[str] = field(default_factory=list)
    france_signals_found: list[str] = field(default_factory=list)
    ai_signals_found: list[str] = field(default_factory=list)
    data_signals_found: list[str] = field(default_factory=list)
    software_signals_found: list[str] = field(default_factory=list)
    hiring_signals_found: list[str] = field(default_factory=list)
    emails_found: list[str] = field(default_factory=list)
    official_domain_confirmed: bool = False
    best_known_careers_url: str | None = None
    best_known_application_url: str | None = None
    best_known_spontaneous_url: str | None = None
    best_known_contact_or_form_url: str | None = None
    best_known_email: str | None = None
    extraction_notes: list[str] = field(default_factory=list)
    harvested_at: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


# ---------------------------------------------------------------------------
# URL classification helpers
# ---------------------------------------------------------------------------

def _host_of(url: str) -> str:
    try:
        return (urlparse(url).hostname or "").lower()
    except Exception:
        return ""


def _is_ats_url(url: str) -> bool:
    host = _host_of(url)
    for ats in ATS_DOMAINS:
        if host == ats or host.endswith(f".{ats}"):
            return True
    return False


def _is_careers_url(url: str) -> bool:
    return bool(_CAREERS_PATH_RE.search(urlparse(url).path))


def _is_application_url(url: str) -> bool:
    return bool(_APPLICATION_PATH_RE.search(urlparse(url).path))


def _is_contact_url(url: str) -> bool:
    return bool(_CONTACT_FORM_RE.search(urlparse(url).path))


def _same_domain(url: str, domain: str | None) -> bool:
    if not domain:
        return False
    host = _host_of(url)
    clean = domain.lower().lstrip("www.")
    return host == clean or host == f"www.{clean}" or host.endswith(f".{clean}")


# ---------------------------------------------------------------------------
# URL collectors: gather candidate URLs for a company
# ---------------------------------------------------------------------------

def collect_candidate_urls(
    company_domain: str | None,
    careers_url: str | None,
    spontaneous_application_url: str | None,
    opening_urls: Sequence[str],
    source_urls: Sequence[str],
    *,
    max_pages: int = 20,
) -> list[str]:
    """Collect deduplicated candidate URLs to scan, bounded by max_pages."""
    seen: set[str] = set()
    urls: list[str] = []

    def _add(url: str | None) -> None:
        if url and url not in seen and len(urls) < max_pages:
            seen.add(url)
            urls.append(url)

    # High-priority: explicit company URLs
    if company_domain:
        _add(f"https://{company_domain}")
        _add(f"https://{company_domain}/careers")
        _add(f"https://{company_domain}/jobs")
    if careers_url:
        _add(careers_url)
    if spontaneous_application_url:
        _add(spontaneous_application_url)

    # Medium: opening URLs
    for url in opening_urls:
        _add(url)

    # Low: source root URLs
    for url in source_urls:
        _add(url)

    return urls


# ---------------------------------------------------------------------------
# Page analysis: extract signals from one fetched page
# ---------------------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class PageSignals:
    """Signals extracted from a single page fetch."""
    url: str
    fetched: bool
    is_careers_page: bool = False
    is_application_page: bool = False
    is_spontaneous_page: bool = False
    is_ats_page: bool = False
    is_contact_page: bool = False
    has_remote_signal: bool = False
    has_toulouse_signal: bool = False
    has_france_signal: bool = False
    has_ai_signal: bool = False
    has_data_signal: bool = False
    has_software_signal: bool = False
    has_hiring_signal: bool = False
    remote_matches: tuple[str, ...] = ()
    toulouse_matches: tuple[str, ...] = ()
    france_matches: tuple[str, ...] = ()
    ai_matches: tuple[str, ...] = ()
    data_matches: tuple[str, ...] = ()
    software_matches: tuple[str, ...] = ()
    hiring_matches: tuple[str, ...] = ()
    emails_found: tuple[str, ...] = ()
    discovered_careers_links: tuple[str, ...] = ()
    discovered_application_links: tuple[str, ...] = ()
    discovered_spontaneous_links: tuple[str, ...] = ()
    discovered_contact_links: tuple[str, ...] = ()
    discovered_ats_links: tuple[str, ...] = ()
    error: str | None = None


def _unique_matches(pattern: re.Pattern[str], text: str) -> tuple[str, ...]:
    return tuple(sorted(set(m.group(0) for m in pattern.finditer(text))))


def _extract_emails(html: str) -> tuple[str, ...]:
    """Extract email addresses from HTML, preferring recruitment-related ones.

    Checks mailto: links first, then falls back to text-pattern matches.
    Recruitment-keyword emails are returned before generic ones.
    """
    # Extract from mailto: links (most reliable source)
    mailto_emails: list[str] = [
        m.group(1).lower().strip() for m in _MAILTO_RE.finditer(html)
    ]

    # Extract from plain text (stripped of tags)
    text = _TAG_RE.sub(" ", html)
    text_emails: list[str] = [
        m.group(0).lower().strip() for m in _EMAIL_RE.finditer(text)
    ]

    # Merge, preferring mailto: results; deduplicate preserving order
    seen: set[str] = set()
    result: list[str] = []
    for email in mailto_emails + text_emails:
        if email and email not in seen:
            seen.add(email)
            result.append(email)

    # Prefer recruitment-related emails first
    recruitment: list[str] = []
    generic: list[str] = []
    for email in result:
        if _RECRUITMENT_EMAIL_RE.search(email):
            recruitment.append(email)
        else:
            generic.append(email)

    return tuple(recruitment + generic)


def analyze_page(url: str, html: str | None) -> PageSignals:
    """Analyze a page's HTML for company evidence signals."""
    if html is None:
        return PageSignals(url=url, fetched=False, error="fetch_failed")

    text = _TAG_RE.sub(" ", html)  # strip tags for text matching

    # URL-level signals
    is_careers = _is_careers_url(url)
    is_application = _is_application_url(url)
    is_ats = _is_ats_url(url)
    is_contact = _is_contact_url(url)

    # Content-level signals
    has_remote = bool(_REMOTE_RE.search(text))
    has_toulouse = bool(_TOULOUSE_RE.search(text))
    has_france = bool(_FRANCE_RE.search(text))
    has_ai = bool(_AI_RE.search(text))
    has_data = bool(_DATA_RE.search(text))
    has_software = bool(_SOFTWARE_RE.search(text))
    has_hiring = bool(_HIRING_RE.search(text))
    is_spontaneous = bool(_SPONTANEOUS_RE.search(text))

    # Also detect from page content if it's a careers/application page
    if not is_careers and has_hiring:
        is_careers = bool(re.search(r"\b(careers|jobs|openings|vacancies|emploi|offres|recrutement)\b", text, re.IGNORECASE))

    # Extract sub-links for discovery
    links = _extract_links(html, url, limit=100)
    careers_links: list[str] = []
    application_links: list[str] = []
    spontaneous_links: list[str] = []
    contact_links: list[str] = []
    ats_links: list[str] = []

    for link_url, anchor in links:
        combined = f"{link_url} {anchor}"
        if _is_ats_url(link_url):
            ats_links.append(link_url)
        if _is_careers_url(link_url) or _CAREERS_PATH_RE.search(anchor):
            careers_links.append(link_url)
        if _is_application_url(link_url) or _APPLICATION_PATH_RE.search(anchor):
            application_links.append(link_url)
        if _SPONTANEOUS_RE.search(combined):
            spontaneous_links.append(link_url)
        if _is_contact_url(link_url):
            contact_links.append(link_url)

    emails = _extract_emails(html)

    return PageSignals(
        url=url,
        fetched=True,
        is_careers_page=is_careers,
        is_application_page=is_application,
        is_spontaneous_page=is_spontaneous,
        is_ats_page=is_ats,
        is_contact_page=is_contact,
        has_remote_signal=has_remote,
        has_toulouse_signal=has_toulouse,
        has_france_signal=has_france,
        has_ai_signal=has_ai,
        has_data_signal=has_data,
        has_software_signal=has_software,
        has_hiring_signal=has_hiring,
        remote_matches=_unique_matches(_REMOTE_RE, text),
        toulouse_matches=_unique_matches(_TOULOUSE_RE, text),
        france_matches=_unique_matches(_FRANCE_RE, text),
        ai_matches=_unique_matches(_AI_RE, text),
        data_matches=_unique_matches(_DATA_RE, text),
        software_matches=_unique_matches(_SOFTWARE_RE, text),
        hiring_matches=_unique_matches(_HIRING_RE, text),
        emails_found=emails[:10],
        discovered_careers_links=tuple(careers_links[:20]),
        discovered_application_links=tuple(application_links[:20]),
        discovered_spontaneous_links=tuple(spontaneous_links[:10]),
        discovered_contact_links=tuple(contact_links[:10]),
        discovered_ats_links=tuple(ats_links[:10]),
    )


# ---------------------------------------------------------------------------
# Best URL selection
# ---------------------------------------------------------------------------

def _pick_best(candidates: list[str], domain: str | None) -> str | None:
    """Pick the best URL from candidates, preferring same-domain."""
    if not candidates:
        return None
    if domain:
        for url in candidates:
            if _same_domain(url, domain):
                return url
    return candidates[0]


# ---------------------------------------------------------------------------
# Evidence aggregation: combine page signals into evidence result
# ---------------------------------------------------------------------------

def aggregate_evidence(
    company_id: int,
    company_domain: str | None,
    page_signals: Sequence[PageSignals],
) -> CompanyEvidenceResult:
    """Aggregate multiple page signals into a single evidence result."""
    result = CompanyEvidenceResult(
        company_id=company_id,
        harvested_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    )

    all_careers: list[str] = []
    all_application: list[str] = []
    all_spontaneous: list[str] = []
    all_contact: list[str] = []
    all_ats: list[str] = []
    ats_domains: set[str] = set()

    for ps in page_signals:
        result.evidence_urls_scanned.append(ps.url)

        if not ps.fetched:
            result.extraction_notes.append(f"fetch_failed: {ps.url}")
            continue

        if ps.is_careers_page:
            all_careers.append(ps.url)
        if ps.is_application_page:
            all_application.append(ps.url)
        if ps.is_spontaneous_page:
            all_spontaneous.append(ps.url)
        if ps.is_ats_page:
            all_ats.append(ps.url)
            host = _host_of(ps.url)
            if host:
                ats_domains.add(host)
        if ps.is_contact_page:
            all_contact.append(ps.url)

        # Accumulate discovered links
        all_careers.extend(ps.discovered_careers_links)
        all_application.extend(ps.discovered_application_links)
        all_spontaneous.extend(ps.discovered_spontaneous_links)
        all_contact.extend(ps.discovered_contact_links)
        for ats_link in ps.discovered_ats_links:
            all_ats.append(ats_link)
            host = _host_of(ats_link)
            if host:
                ats_domains.add(host)

        # Accumulate text signal matches
        for m in ps.remote_matches:
            if m not in result.remote_signals_found:
                result.remote_signals_found.append(m)
        for m in ps.toulouse_matches:
            if m not in result.toulouse_signals_found:
                result.toulouse_signals_found.append(m)
        for m in ps.france_matches:
            if m not in result.france_signals_found:
                result.france_signals_found.append(m)
        for m in ps.ai_matches:
            if m not in result.ai_signals_found:
                result.ai_signals_found.append(m)
        for m in ps.data_matches:
            if m not in result.data_signals_found:
                result.data_signals_found.append(m)
        for m in ps.software_matches:
            if m not in result.software_signals_found:
                result.software_signals_found.append(m)
        for m in ps.hiring_matches:
            if m not in result.hiring_signals_found:
                result.hiring_signals_found.append(m)

    # Deduplicate lists
    result.careers_pages_found = _dedupe(all_careers)
    result.application_pages_found = _dedupe(all_application)
    result.spontaneous_application_pages_found = _dedupe(all_spontaneous)
    result.ats_domains_found = sorted(ats_domains)

    # Email aggregation: collect all emails across pages, prefer recruitment ones
    all_emails: list[str] = []
    seen_emails: set[str] = set()
    for ps in page_signals:
        for email in ps.emails_found:
            if email not in seen_emails:
                seen_emails.add(email)
                all_emails.append(email)
    # Sort: recruitment emails first
    recruitment_emails = [e for e in all_emails if _RECRUITMENT_EMAIL_RE.search(e)]
    generic_emails = [e for e in all_emails if e not in recruitment_emails]
    result.emails_found = (recruitment_emails + generic_emails)[:10]
    result.best_known_email = result.emails_found[0] if result.emails_found else None

    # Best URL selection
    result.best_known_careers_url = _pick_best(result.careers_pages_found, company_domain)
    result.best_known_application_url = _pick_best(result.application_pages_found, company_domain)
    result.best_known_spontaneous_url = _pick_best(result.spontaneous_application_pages_found, company_domain)
    result.best_known_contact_or_form_url = _pick_best(_dedupe(all_contact), company_domain)

    # Domain confirmation
    if company_domain:
        for ps in page_signals:
            if ps.fetched and _same_domain(ps.url, company_domain):
                result.official_domain_confirmed = True
                break

    return result


def _dedupe(urls: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for url in urls:
        lower = url.lower()
        if lower not in seen:
            seen.add(lower)
            result.append(url)
    return result


# ---------------------------------------------------------------------------
# Data collection from database
# ---------------------------------------------------------------------------

def _fetch_opening_urls_for_company(
    connection: sqlite3.Connection,
    company_id: int,
    limit: int = 50,
) -> list[str]:
    """Fetch posting/canonical URLs from recent openings for a company."""
    rows = connection.execute(
        """
        SELECT posting_url, canonical_url
        FROM job_openings
        WHERE company_id = ?
        ORDER BY id DESC
        LIMIT ?;
        """,
        (company_id, limit),
    ).fetchall()
    urls: list[str] = []
    seen: set[str] = set()
    for posting, canonical in rows:
        for u in (posting, canonical):
            if u and u not in seen:
                seen.add(u)
                urls.append(u)
    return urls


def _fetch_source_urls_for_company(
    connection: sqlite3.Connection,
    company_id: int,
    limit: int = 10,
) -> list[str]:
    """Fetch source root_urls linked to this company through openings."""
    rows = connection.execute(
        """
        SELECT DISTINCT sr.root_url
        FROM sources_registry sr
        INNER JOIN job_openings jo ON jo.source_id = sr.id
        WHERE jo.company_id = ? AND sr.root_url IS NOT NULL
        ORDER BY sr.id DESC
        LIMIT ?;
        """,
        (company_id, limit),
    ).fetchall()
    return [r[0] for r in rows]


# ---------------------------------------------------------------------------
# Persistence: store evidence into company_intelligence
# ---------------------------------------------------------------------------

def persist_evidence(
    connection: sqlite3.Connection,
    evidence: CompanyEvidenceResult,
) -> None:
    """Persist evidence into the company_intelligence table.

    Uses the existing column schema, packing harvest evidence into the
    structured text fields alongside any existing intelligence data.
    Does NOT overwrite fields previously set by build-intelligence;
    it enriches them additively.
    """
    from app.db.persistence.company_intelligence import (
        get_company_intelligence_by_company_id,
        upsert_company_intelligence,
    )

    existing = get_company_intelligence_by_company_id(connection, evidence.company_id)

    # Build enriched field values
    technical = _build_technical_from_evidence(evidence)
    hiring = _build_hiring_from_evidence(evidence)
    local = _build_local_presence_from_evidence(evidence)
    ai_sig = _build_ai_signals_from_evidence(evidence)
    data_sig = _build_data_signals_from_evidence(evidence)
    software_sig = _build_software_signals_from_evidence(evidence)

    # Merge with existing if present
    if existing:
        technical = _merge_field(existing.technical_signals, technical)
        hiring = _merge_field(existing.hiring_signals, hiring)
        local = _merge_field(existing.local_presence_details, local)
        ai_sig = _merge_field(existing.ai_signals, ai_sig)
        data_sig = _merge_field(existing.data_signals, data_sig)
        software_sig = _merge_field(existing.software_signals, software_sig)

    upsert_company_intelligence(
        connection,
        company_id=evidence.company_id,
        summary_short=existing.summary_short if existing else None,
        summary_long=existing.summary_long if existing else None,
        products_or_services=existing.products_or_services if existing else None,
        technical_signals=technical,
        ai_signals=ai_sig,
        data_signals=data_sig,
        software_signals=software_sig,
        hiring_signals=hiring,
        local_presence_details=local,
        why_relevant_for_user=existing.why_relevant_for_user if existing else None,
        investigation_status="evidence_harvested" if not existing else existing.investigation_status,
        investigation_confidence=existing.investigation_confidence if existing else None,
    )


def _merge_field(existing: str | None, new: str | None) -> str | None:
    if not existing:
        return new
    if not new:
        return existing
    # Simple append, deduplicating
    existing_parts = set(p.strip() for p in existing.split(";"))
    new_parts = [p.strip() for p in new.split(";")]
    added = [p for p in new_parts if p and p not in existing_parts]
    if not added:
        return existing
    return existing + "; " + "; ".join(added)


def _build_technical_from_evidence(ev: CompanyEvidenceResult) -> str | None:
    parts: list[str] = []
    if ev.ats_domains_found:
        parts.append(f"ats_domains={','.join(ev.ats_domains_found)}")
    if ev.best_known_careers_url:
        parts.append(f"careers_url={ev.best_known_careers_url}")
    if ev.best_known_application_url:
        parts.append(f"apply_url={ev.best_known_application_url}")
    if ev.official_domain_confirmed:
        parts.append("domain_confirmed=true")
    return "; ".join(parts) if parts else None


def _build_hiring_from_evidence(ev: CompanyEvidenceResult) -> str | None:
    parts: list[str] = []
    if ev.hiring_signals_found:
        parts.append(f"hiring_signals={','.join(ev.hiring_signals_found[:5])}")
    if ev.careers_pages_found:
        parts.append(f"careers_pages={len(ev.careers_pages_found)}")
    if ev.application_pages_found:
        parts.append(f"apply_pages={len(ev.application_pages_found)}")
    if ev.spontaneous_application_pages_found:
        parts.append(f"spontaneous_pages={len(ev.spontaneous_application_pages_found)}")
    return "; ".join(parts) if parts else None


def _build_local_presence_from_evidence(ev: CompanyEvidenceResult) -> str | None:
    parts: list[str] = []
    if ev.toulouse_signals_found:
        parts.append(f"toulouse_evidence={','.join(ev.toulouse_signals_found[:5])}")
    if ev.france_signals_found:
        parts.append(f"france_evidence={','.join(ev.france_signals_found[:5])}")
    if ev.remote_signals_found:
        parts.append(f"remote_evidence={','.join(ev.remote_signals_found[:5])}")
    return "; ".join(parts) if parts else None


def _build_ai_signals_from_evidence(ev: CompanyEvidenceResult) -> str | None:
    if not ev.ai_signals_found:
        return None
    return f"harvest_ai_signals={','.join(ev.ai_signals_found[:10])}"


def _build_data_signals_from_evidence(ev: CompanyEvidenceResult) -> str | None:
    if not ev.data_signals_found:
        return None
    return f"harvest_data_signals={','.join(ev.data_signals_found[:10])}"


def _build_software_signals_from_evidence(ev: CompanyEvidenceResult) -> str | None:
    if not ev.software_signals_found:
        return None
    return f"harvest_software_signals={','.join(ev.software_signals_found[:10])}"


# ---------------------------------------------------------------------------
# Company update: write best URLs back to companies table
# ---------------------------------------------------------------------------

def update_company_from_evidence(
    connection: sqlite3.Connection,
    company_id: int,
    evidence: CompanyEvidenceResult,
) -> None:
    """Update the company record with best known URLs/email from evidence.

    Only fills in fields that are currently NULL to avoid overwriting
    user-curated data.
    """
    row = connection.execute(
        "SELECT careers_url, spontaneous_application_url, ats_type,"
        " spontaneous_application_email FROM companies WHERE id = ?;",
        (company_id,),
    ).fetchone()
    if row is None:
        return

    current_careers, current_spontaneous, current_ats, current_email = row
    updates: list[str] = []
    params: list[object] = []

    if not current_careers and evidence.best_known_careers_url:
        updates.append("careers_url = ?")
        params.append(evidence.best_known_careers_url)

    if not current_spontaneous and evidence.best_known_spontaneous_url:
        updates.append("spontaneous_application_url = ?")
        params.append(evidence.best_known_spontaneous_url)
        updates.append("spontaneous_application_possible = 1")

    if not current_email and evidence.best_known_email:
        updates.append("spontaneous_application_email = ?")
        params.append(evidence.best_known_email)
        # Also mark spontaneous as possible if we found a contact email
        if "spontaneous_application_possible = 1" not in updates:
            updates.append("spontaneous_application_possible = 1")

    if not current_ats and evidence.ats_domains_found:
        updates.append("ats_type = ?")
        params.append(evidence.ats_domains_found[0])

    if updates:
        updates.append("updated_at = CURRENT_TIMESTAMP")
        sql = f"UPDATE companies SET {', '.join(updates)} WHERE id = ?;"
        params.append(company_id)
        connection.execute(sql, params)


# ---------------------------------------------------------------------------
# Harvest orchestrator
# ---------------------------------------------------------------------------

# Type for the page fetcher function
FetcherFn = Callable[[str], str | None]


def _null_fetcher(url: str) -> str | None:
    """Default fetcher that always returns None (no network)."""
    return None


def simple_http_fetcher(url: str, *, timeout: int = 15) -> str | None:
    """Fetch a URL and return HTML, or None on any failure.

    Uses urllib.request with a browser-like User-Agent.
    Limits read to 500 KB to avoid memory issues on large pages.
    Returns None for non-HTML responses or any network/HTTP error.
    """
    import urllib.error
    import urllib.request

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (compatible; FastJobCrawler/1.0)"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "fr-FR,fr;q=0.9,en-US;q=0.8,en;q=0.7",
    }
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310
            content_type = resp.headers.get("Content-Type", "")
            if "text/" not in content_type:
                return None
            charset = "utf-8"
            if "charset=" in content_type:
                charset = content_type.split("charset=")[-1].strip().split(";")[0].strip()
            raw = resp.read(500_000)
            return raw.decode(charset, errors="replace")
    except Exception:
        return None


def harvest_company_evidence(
    connection: sqlite3.Connection,
    company_id: int,
    *,
    fetcher: FetcherFn = _null_fetcher,
    include_opening_urls: bool = True,
    include_source_urls: bool = False,
    max_pages_per_company: int = 10,
    dry_run: bool = False,
) -> CompanyEvidenceResult:
    """Harvest evidence for a single company.

    Args:
        connection: SQLite connection.
        company_id: Company to harvest.
        fetcher: Callable that takes a URL and returns HTML or None.
        include_opening_urls: Include URLs from linked openings.
        include_source_urls: Include root URLs from linked sources.
        max_pages_per_company: Limit on pages to fetch.
        dry_run: If True, skip persistence.

    Returns:
        CompanyEvidenceResult with all collected evidence.
    """
    row = connection.execute(
        "SELECT id, domain, careers_url, spontaneous_application_url FROM companies WHERE id = ?;",
        (company_id,),
    ).fetchone()
    if row is None:
        raise ValueError(f"Company not found: id={company_id}")

    _, domain, careers_url, spontaneous_url = row

    opening_urls: list[str] = []
    if include_opening_urls:
        opening_urls = _fetch_opening_urls_for_company(connection, company_id)

    source_urls: list[str] = []
    if include_source_urls:
        source_urls = _fetch_source_urls_for_company(connection, company_id)

    candidate_urls = collect_candidate_urls(
        company_domain=domain,
        careers_url=careers_url,
        spontaneous_application_url=spontaneous_url,
        opening_urls=opening_urls,
        source_urls=source_urls,
        max_pages=max_pages_per_company,
    )

    # Fetch and analyze each page
    page_signals: list[PageSignals] = []
    for url in candidate_urls:
        html = fetcher(url)
        signals = analyze_page(url, html)
        page_signals.append(signals)

    evidence = aggregate_evidence(company_id, domain, page_signals)

    if not dry_run:
        persist_evidence(connection, evidence)
        update_company_from_evidence(connection, company_id, evidence)
        connection.commit()

    return evidence


# ---------------------------------------------------------------------------
# Batch harvest pipeline
# ---------------------------------------------------------------------------

def run_evidence_harvest_pipeline(
    connection: sqlite3.Connection,
    *,
    company_id: int | None = None,
    canonical_name: str | None = None,
    only_missing: bool = False,
    limit: int | None = None,
    max_pages_per_company: int = 10,
    include_opening_urls: bool = True,
    include_source_urls: bool = False,
    dry_run: bool = False,
    fetcher: FetcherFn = _null_fetcher,
) -> dict:
    """Run evidence harvest for selected companies.

    Returns a summary dict suitable for JSON output.
    """
    from app.db.persistence.companies import COMPANY_SELECT, CompanyRecord
    from app.db.persistence.company_intelligence import (
        get_company_intelligence_by_company_id,
    )

    # Build selection query
    query = f"SELECT {COMPANY_SELECT} FROM companies"
    filters: list[str] = []
    params: list[object] = []

    if company_id is not None:
        filters.append("id = ?")
        params.append(company_id)
    if canonical_name is not None:
        filters.append("canonical_name = ?")
        params.append(canonical_name)

    if filters:
        query += " WHERE " + " AND ".join(filters)
    query += " ORDER BY id ASC"

    if limit is not None and limit > 0:
        query += " LIMIT ?"
        params.append(limit)

    rows = connection.execute(query, params).fetchall()
    companies = [CompanyRecord.from_row(r) for r in rows]

    if not companies:
        if company_id is not None:
            raise ValueError(f"Company not found: id={company_id}")
        if canonical_name is not None:
            raise ValueError(f"Company not found: canonical_name={canonical_name}")

    harvested_ids: list[int] = []
    skipped_ids: list[int] = []
    error_ids: list[dict] = []

    for company in companies:
        if only_missing:
            existing = get_company_intelligence_by_company_id(connection, company.id)
            if existing is not None and existing.investigation_status == "evidence_harvested":
                skipped_ids.append(company.id)
                continue

        try:
            harvest_company_evidence(
                connection,
                company.id,
                fetcher=fetcher,
                include_opening_urls=include_opening_urls,
                include_source_urls=include_source_urls,
                max_pages_per_company=max_pages_per_company,
                dry_run=dry_run,
            )
            harvested_ids.append(company.id)
        except Exception as exc:
            error_ids.append({"company_id": company.id, "error": str(exc)})

    filters_applied: list[str] = []
    if company_id is not None:
        filters_applied.append(f"company_id={company_id}")
    if canonical_name is not None:
        filters_applied.append(f"canonical_name={canonical_name}")
    if only_missing:
        filters_applied.append("only_missing=true")
    if limit is not None:
        filters_applied.append(f"limit={limit}")
    if dry_run:
        filters_applied.append("dry_run=true")

    return {
        "status": "ok" if not error_ids else "partial",
        "total_selected": len(companies),
        "total_harvested": len(harvested_ids),
        "total_skipped": len(skipped_ids),
        "total_errors": len(error_ids),
        "company_ids_harvested": harvested_ids,
        "company_ids_skipped": skipped_ids,
        "errors": error_ids,
        "filters_applied": filters_applied,
    }
