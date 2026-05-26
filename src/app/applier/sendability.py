"""Sendability audit and target preparation for industrial campaigns."""

from __future__ import annotations

import json
import re
import sqlite3
import urllib.parse
import urllib.request
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable

from bs4 import BeautifulSoup

from app.applier.dispatcher import select_application_channel
from app.applier.queue import list_auto_apply_queue
from app.db.persistence import (
    create_form_template,
    get_form_template_by_signature,
    update_form_template,
)
from app.db.persistence.application_targets import upsert_application_target
from app.form_filler import FormAnalysisError, analyze_form_structure


FetchHtml = Callable[[str], str]

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
EMAIL_ROLE_MARKERS = (
    "apply",
    "career",
    "candidature",
    "cv",
    "emploi",
    "hr",
    "job",
    "recruit",
    "rh",
    "talent",
)
EMAIL_REJECT_MARKERS = (
    ".gif",
    ".jpeg",
    ".jpg",
    ".png",
    ".svg",
    "abuse@",
    "accommodation",
    "noreply@",
    "no-reply@",
    "privacy@",
    "security@",
)
APPLY_MARKERS = (
    "apply",
    "career",
    "careers",
    "postuler",
    "candidature",
    "candidate",
    "candidater",
    "jobs",
)
ATS_HOST_MARKERS = (
    "greenhouse.io",
    "lever.co",
    "workable.com",
    "smartrecruiters.com",
    "ashbyhq.com",
    "teamtailor.com",
    "personio.com",
    "myworkdayjobs.com",
    "cvviz.com",
    "recruitee.com",
)
APPLY_URL_REJECT_MARKERS = (
    "/career-services/",
    "/blog",
    "/pricing",
    "/newsletter",
    "/login",
    "/sign-in",
    "/signup",
    "/sign-up",
    "candidate_privacy",
    "privacy-policy",
    "privacy_policy",
    "cookie-policy",
    "cookie_policy",
    "/cookies",
    "/privacy",
    "/terms",
)
EXTERNAL_COMPANY_URL_REJECT_HOST_MARKERS = (
    "facebook.com",
    "instagram.com",
    "linkedin.com",
    "tiktok.com",
    "twitter.com",
    "x.com",
    "youtube.com",
)
ACCOUNT_REQUIRED_URL_MARKERS = (
    "/job-seekers/account/register",
    "/users/sign_up",
    "/login",
    "/sign-in",
)
SOURCE_AGGREGATOR_HOST_MARKERS = (
    "weworkremotely.com",
    "remoterocketship.com",
    "aijobs.com",
    "ai-jobs.net",
    "datajobs.com",
    "linkedin.com",
)
GENERIC_BOARD_HOST_MARKERS = (
    "aijobs.tech",
    "builtin.com",
    "free-work.com",
    "hnhiring.com",
    "jobgether.com",
    "startup.jobs",
    "welcometothejungle.com",
)
GENERIC_COMPANY_TOKEN_MARKERS = {
    "careers",
    "cloud",
    "core",
    "data",
    "engineering",
    "engineer",
    "europe",
    "group",
    "hiring",
    "international",
    "labs",
    "marketplaces",
    "product",
    "programming",
    "remote",
    "sales",
    "security",
    "services",
    "shop",
    "software",
    "space",
    "startup",
    "systems",
    "talent",
    "tech",
    "technologies",
    "world",
    "work",
}


@dataclass(frozen=True, slots=True)
class SendabilityAudit:
    draft_applications: int
    applications_with_cover_letter: int
    auto_apply_selected: int
    channels: dict[str, int]
    blocked_applications: int
    issue_counts: dict[str, int]
    application_targets_total: int
    form_templates_total: int
    browser_agent_proof_scanned: int = 0
    browser_agent_ready: int = 0
    browser_agent_ready_application_ids: tuple[int, ...] = ()
    browser_agent_only_ready: int = 0
    combined_ready: int = 0
    combined_blocked_applications: int = 0

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class PreparedTarget:
    application_id: int
    company_id: int
    opening_id: int | None
    target_type: str
    target_value: str
    template_created: bool

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class TargetPreparationResult:
    scanned: int
    prepared: int
    dry_run: bool
    skipped: dict[str, int]
    targets: list[PreparedTarget]
    before: SendabilityAudit
    after: SendabilityAudit

    def to_dict(self) -> dict[str, object]:
        return {
            "scanned": self.scanned,
            "prepared": self.prepared,
            "dry_run": self.dry_run,
            "skipped": dict(self.skipped),
            "targets": [target.to_dict() for target in self.targets],
            "before": self.before.to_dict(),
            "after": self.after.to_dict(),
        }


@dataclass(frozen=True, slots=True)
class OpeningApplicationConversionResult:
    scanned: int
    created: int
    dry_run: bool
    application_ids: list[int]

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class DirectCompanyLink:
    application_id: int
    company_id: int
    company_name: str
    opening_id: int | None
    source_url: str
    direct_url: str
    domain: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class DirectCompanyLinkHarvestResult:
    scanned: int
    found: int
    updated_companies: int
    dry_run: bool
    skipped: dict[str, int]
    links: list[DirectCompanyLink]

    def to_dict(self) -> dict[str, object]:
        return {
            "scanned": self.scanned,
            "found": self.found,
            "updated_companies": self.updated_companies,
            "dry_run": self.dry_run,
            "skipped": dict(self.skipped),
            "links": [link.to_dict() for link in self.links],
        }


@dataclass(frozen=True, slots=True)
class RecoveredApplyUrl:
    application_id: int
    company_id: int
    company_name: str
    candidate_id: int
    source_url: str
    recovered_url: str
    domain: str
    evidence: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class ApplyUrlRecoveryResult:
    scanned: int
    found: int
    updated_companies: int
    dry_run: bool
    skipped: dict[str, int]
    recovered: list[RecoveredApplyUrl]

    def to_dict(self) -> dict[str, object]:
        return {
            "scanned": self.scanned,
            "found": self.found,
            "updated_companies": self.updated_companies,
            "dry_run": self.dry_run,
            "skipped": dict(self.skipped),
            "recovered": [item.to_dict() for item in self.recovered],
        }


@dataclass(frozen=True, slots=True)
class AcquiredCompanyApplyEvidence:
    application_id: int
    company_id: int
    company_name: str
    evidence_url: str
    acquired_url: str
    domain: str
    method: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class CompanyApplyEvidenceAcquisitionResult:
    scanned: int
    found: int
    targets_created: int
    dry_run: bool
    skipped: dict[str, int]
    rejected: dict[str, int]
    acquired: list[AcquiredCompanyApplyEvidence]

    def to_dict(self) -> dict[str, object]:
        return {
            "scanned": self.scanned,
            "found": self.found,
            "targets_created": self.targets_created,
            "dry_run": self.dry_run,
            "skipped": dict(self.skipped),
            "rejected": dict(self.rejected),
            "acquired": [item.to_dict() for item in self.acquired],
        }


@dataclass(frozen=True, slots=True)
class AcquiredOfficialDomain:
    company_id: int
    company_name: str
    candidate_id: int
    evidence_url: str
    domain: str
    matched_tokens: list[str]
    careers_url: str | None

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class OfficialDomainAcquisitionResult:
    scanned_companies: int
    found: int
    updated_companies: int
    dry_run: bool
    skipped: dict[str, int]
    acquired: list[AcquiredOfficialDomain]

    def to_dict(self) -> dict[str, object]:
        return {
            "scanned_companies": self.scanned_companies,
            "found": self.found,
            "updated_companies": self.updated_companies,
            "dry_run": self.dry_run,
            "skipped": dict(self.skipped),
            "acquired": [item.to_dict() for item in self.acquired],
        }


@dataclass(frozen=True, slots=True)
class BrowserProofTargetPreparationResult:
    scanned: int
    prepared: int
    dry_run: bool
    skipped: dict[str, int]
    targets: list[PreparedTarget]

    def to_dict(self) -> dict[str, object]:
        return {
            "scanned": self.scanned,
            "prepared": self.prepared,
            "dry_run": self.dry_run,
            "skipped": dict(self.skipped),
            "targets": [target.to_dict() for target in self.targets],
        }


def _clean(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def fetch_html(url: str, *, timeout_seconds: int = 20) -> str:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 FastJobCrawler/1.0 "
                "(local sendability preparation)"
            )
        },
    )
    with urllib.request.urlopen(request, timeout=timeout_seconds) as response:
        content_type = response.headers.get_content_charset() or "utf-8"
        return response.read().decode(content_type, errors="ignore")


def fetch_html_with_crawl4ai(url: str) -> str:
    from app.crawlers.crawl4ai_adapter import Crawl4AIAdapter

    result = Crawl4AIAdapter().fetch_url(url)
    if not isinstance(result, dict):
        return ""
    html = _clean(result.get("html"))
    return html or ""


def fetch_html_with_urllib_then_crawl4ai(url: str) -> str:
    try:
        return fetch_html(url)
    except Exception:
        return fetch_html_with_crawl4ai(url)


def _platform_for_url(url: str) -> str:
    hostname = urllib.parse.urlparse(url).hostname or ""
    for marker in ATS_HOST_MARKERS:
        if marker in hostname:
            return marker.split(".", 1)[0]
    return hostname or "unknown"


def _is_company_owned_host(hostname: str) -> bool:
    lowered = hostname.lower()
    if any(marker in lowered for marker in ATS_HOST_MARKERS):
        return False
    if any(marker in lowered for marker in EXTERNAL_COMPANY_URL_REJECT_HOST_MARKERS):
        return False
    return "weworkremotely.com" not in lowered


def _absolute_url(base_url: str, href: str) -> str | None:
    href = href.strip()
    if not href or href.startswith(("#", "javascript:", "mailto:", "tel:")):
        return None
    return urllib.parse.urljoin(base_url, href)


def _company_tokens(company_name: str | None) -> set[str]:
    if not company_name:
        return set()
    return {
        token
        for token in re.split(r"[^a-zA-Z0-9]+", company_name.lower())
        if len(token) >= 4
        and token not in GENERIC_COMPANY_TOKEN_MARKERS
    }


def _text_tokens(text: str) -> set[str]:
    return {
        token
        for token in re.split(r"[^a-zA-Z0-9]+", text.lower())
        if len(token) >= 4
    }


def _url_identity_tokens(url: str) -> set[str]:
    parsed = urllib.parse.urlparse(url)
    return _text_tokens(f"{parsed.hostname or ''} {parsed.path}")


def _external_apply_url_matches_company(apply_url: str, company_name: str | None) -> bool:
    tokens = _company_tokens(company_name)
    if not tokens:
        return False
    parsed = urllib.parse.urlparse(apply_url)
    haystack = f"{parsed.hostname or ''} {parsed.path}".lower()
    return any(token in haystack for token in tokens)


def _url_is_rejected_for_apply_recovery(url: str) -> bool:
    lowered = url.lower()
    parsed = urllib.parse.urlparse(url)
    hostname = parsed.hostname or ""
    if not hostname:
        return True
    if any(marker in lowered for marker in APPLY_URL_REJECT_MARKERS):
        return True
    if any(marker in hostname for marker in EXTERNAL_COMPANY_URL_REJECT_HOST_MARKERS):
        return True
    if any(marker in hostname for marker in SOURCE_AGGREGATOR_HOST_MARKERS):
        return True
    if any(marker in hostname for marker in GENERIC_BOARD_HOST_MARKERS):
        return True
    return False


def _same_or_subdomain(hostname: str, domain: str | None) -> bool:
    if not domain:
        return False
    host = hostname.lower().lstrip("www.")
    clean = domain.lower().lstrip("www.")
    return host == clean or host.endswith(f".{clean}")


def _domain_homepage_url(domain: str) -> str | None:
    domain = domain.strip().lower()
    if not domain or "/" in domain or "@" in domain:
        return None
    if any(marker in domain for marker in SOURCE_AGGREGATOR_HOST_MARKERS):
        return None
    return f"https://{domain}"


def _host_for_url(url: str) -> str:
    return (urllib.parse.urlparse(url).hostname or "").lower().lstrip("www.")


def _is_rejected_official_domain_host(hostname: str) -> bool:
    host = hostname.lower()
    if not host or "." not in host:
        return True
    if host.startswith(("billing.", "login.", "accounts.")):
        return True
    if host.endswith((".vercel.app", ".gitbook.io")):
        return True
    rejected = (
        SOURCE_AGGREGATOR_HOST_MARKERS
        + ATS_HOST_MARKERS
        + EXTERNAL_COMPANY_URL_REJECT_HOST_MARKERS
        + GENERIC_BOARD_HOST_MARKERS
    )
    return any(marker in host for marker in rejected)


def _official_domain_match_tokens(url: str, company_name: str | None) -> list[str]:
    tokens = _company_tokens(company_name)
    if not tokens:
        return []
    lowered_url = url.lower()
    if any(marker in lowered_url for marker in APPLY_URL_REJECT_MARKERS):
        return []
    if "login" in urllib.parse.urlparse(url).path.lower().split("/"):
        return []
    host = _host_for_url(url)
    if _is_rejected_official_domain_host(host):
        return []
    host_tokens = _text_tokens(host)
    matched = sorted(tokens.intersection(host_tokens))
    if not matched:
        return []
    if len(tokens) >= 2 and len(matched) < 2:
        return []
    return matched


def _has_apply_intent(url: str, context: str) -> bool:
    target = f"{url} {context}".lower()
    if any(marker in target for marker in APPLY_MARKERS):
        return True
    return any(marker in target for marker in ATS_HOST_MARKERS)


def _is_direct_application_endpoint(url: str) -> bool:
    lowered = url.lower()
    parsed = urllib.parse.urlparse(url)
    path = parsed.path.lower()
    if any(marker in lowered for marker in ATS_HOST_MARKERS):
        parts = [part for part in path.split("/") if part]
        if len(parts) < 2:
            return False
        return any(
            marker in path
            for marker in (
                "/apply",
                "/application",
                "/job/",
                "/jobs/",
                "/j/",
            )
        )
    return any(
        marker in path
        for marker in (
            "/apply",
            "/application",
            "/postuler",
            "/candidature",
            "/candidater",
            "/submit",
        )
    )


def _candidate_identity_matches_company(
    *,
    url: str,
    company_name: str | None,
    context: str,
) -> bool:
    company_tokens = _company_tokens(company_name)
    if not company_tokens:
        return False
    hostname = urllib.parse.urlparse(url).hostname or ""
    host_tokens = _text_tokens(hostname)
    is_ats_host = any(marker in hostname for marker in ATS_HOST_MARKERS)
    if not is_ats_host:
        return bool(company_tokens.intersection(host_tokens))
    url_tokens = _url_identity_tokens(url)
    if len(company_tokens) == 1:
        return next(iter(company_tokens)) in url_tokens
    if len(company_tokens.intersection(url_tokens)) >= 2:
        return True
    context_tokens = _text_tokens(context)
    return bool(company_tokens.intersection(url_tokens)) and (
        len(company_tokens.intersection(url_tokens.union(context_tokens))) >= 2
    )


def _official_or_ats_url_matches_company(
    url: str,
    *,
    company_domain: str | None,
    company_name: str | None,
) -> bool:
    parsed = urllib.parse.urlparse(url)
    hostname = parsed.hostname or ""
    if not hostname:
        return False
    if _url_is_rejected_for_apply_recovery(url):
        return False
    if company_domain and _same_or_subdomain(hostname, company_domain):
        return True
    if any(marker in hostname for marker in ATS_HOST_MARKERS):
        return _candidate_identity_matches_company(
            url=url,
            company_name=company_name,
            context="",
        )
    return _candidate_identity_matches_company(
        url=url,
        company_name=company_name,
        context="",
    )


def _standard_careers_urls(homepage_url: str) -> list[str]:
    return [
        urllib.parse.urljoin(homepage_url, path)
        for path in (
            "/careers",
            "/careers/",
            "/jobs",
            "/jobs/",
            "/recrutement",
            "/recrutement/",
            "/join-us",
            "/join-us/",
            "/work-with-us",
            "/work-with-us/",
        )
    ]


def _best_apply_url(page_url: str, html: str, *, company_name: str | None = None) -> str:
    soup = BeautifulSoup(html, "html.parser")
    candidates: list[tuple[int, str]] = []
    page_job_id_match = re.search(r"/jobs/(\d+)", urllib.parse.urlparse(page_url).path)
    page_job_id = page_job_id_match.group(1) if page_job_id_match else None
    page_host = urllib.parse.urlparse(page_url).hostname or ""
    for anchor in soup.find_all("a", href=True):
        href = str(anchor.get("href") or "")
        absolute = _absolute_url(page_url, href)
        if absolute is None:
            continue
        if any(marker in absolute.lower() for marker in APPLY_URL_REJECT_MARKERS):
            continue
        candidate_job_id_match = re.search(
            r"/jobs/(\d+)",
            urllib.parse.urlparse(absolute).path,
        )
        candidate_job_id = candidate_job_id_match.group(1) if candidate_job_id_match else None
        if page_job_id and candidate_job_id and candidate_job_id != page_job_id:
            continue
        candidate_host = urllib.parse.urlparse(absolute).hostname or ""
        if (
            candidate_host
            and page_host
            and candidate_host != page_host
            and not _external_apply_url_matches_company(absolute, company_name)
        ):
            continue
        text = anchor.get_text(" ", strip=True).lower()
        target = f"{text} {absolute.lower()}"
        score = 0
        if _requires_account(absolute):
            score -= 20
        if page_job_id and candidate_job_id == page_job_id:
            score += 20
        if candidate_host and page_host and candidate_host != page_host:
            score += 12
        if any(marker in target for marker in APPLY_MARKERS):
            score += 10
        if any(marker in absolute.lower() for marker in ATS_HOST_MARKERS):
            score += 7
        if "/apply" in absolute.lower():
            score += 5
        if score:
            candidates.append((score, absolute))
    if not candidates:
        return page_url
    candidates.sort(key=lambda item: (-item[0], len(item[1]), item[1]))
    return candidates[0][1]


def _best_external_company_url(
    page_url: str,
    html: str,
    *,
    company_name: str | None,
) -> str | None:
    soup = BeautifulSoup(html, "html.parser")
    page_host = urllib.parse.urlparse(page_url).hostname or ""
    candidates: list[tuple[int, str]] = []
    for anchor in soup.find_all("a", href=True):
        absolute = _absolute_url(page_url, str(anchor.get("href") or ""))
        if absolute is None:
            continue
        parsed = urllib.parse.urlparse(absolute)
        candidate_host = parsed.hostname or ""
        if not candidate_host or candidate_host == page_host:
            continue
        if "weworkremotely.com" in candidate_host:
            continue
        if any(marker in candidate_host for marker in EXTERNAL_COMPANY_URL_REJECT_HOST_MARKERS):
            continue
        if any(marker in absolute.lower() for marker in APPLY_URL_REJECT_MARKERS):
            continue
        if not _external_apply_url_matches_company(absolute, company_name):
            continue
        text = anchor.get_text(" ", strip=True).lower()
        target = f"{text} {absolute.lower()}"
        score = 0
        if any(marker in target for marker in APPLY_MARKERS):
            score += 10
        if any(marker in target for marker in ("career", "careers", "jobs")):
            score += 10
        if any(marker in absolute.lower() for marker in ATS_HOST_MARKERS):
            score += 7
        if _requires_account(absolute):
            score -= 20
        if score > 0:
            candidates.append((score, absolute))
    if not candidates:
        return None
    candidates.sort(key=lambda item: (-item[0], len(item[1]), item[1]))
    return candidates[0][1]


def _requires_account(url: str) -> bool:
    lowered = url.lower()
    return any(marker in lowered for marker in ACCOUNT_REQUIRED_URL_MARKERS)


def _is_browser_proof_target_url(url: str, *, company_domain: str | None) -> bool:
    lowered = url.lower()
    parsed = urllib.parse.urlparse(url)
    hostname = (parsed.hostname or "").lower()
    if not hostname:
        return False
    if _requires_account(url):
        return False
    if any(marker in lowered for marker in APPLY_URL_REJECT_MARKERS):
        return False
    if any(marker in hostname for marker in SOURCE_AGGREGATOR_HOST_MARKERS):
        return False
    if any(marker in hostname for marker in EXTERNAL_COMPANY_URL_REJECT_HOST_MARKERS):
        return False
    if any(marker in hostname for marker in ATS_HOST_MARKERS):
        return True
    if company_domain and _same_or_subdomain(hostname, company_domain):
        return _has_apply_intent(url, "")
    return _has_apply_intent(url, "")


def _analysis_looks_like_application(analysis: object) -> bool:
    fields = getattr(analysis, "fields", [])
    field_texts = [
        " ".join(
            str(value or "").lower()
            for value in (
                getattr(field, "name", None),
                getattr(field, "label", None),
                getattr(field, "input_type", None),
                getattr(field, "placeholder", None),
            )
        )
        for field in fields
    ]
    joined = " ".join(field_texts)
    has_identity = any(marker in joined for marker in ("email", "first", "last", "name"))
    has_application_payload = any(
        marker in joined
        for marker in (
            "resume",
            "cv",
            "curriculum",
            "cover",
            "motivation",
            "phone",
            "linkedin",
            "portfolio",
        )
    )
    return has_identity and has_application_payload


def _is_application_email(value: str, *, context: str = "") -> bool:
    email = value.strip().lower()
    if any(marker in email for marker in EMAIL_REJECT_MARKERS):
        return False
    if not EMAIL_RE.fullmatch(email):
        return False
    local_part = email.split("@", 1)[0]
    if not any(marker in local_part for marker in EMAIL_ROLE_MARKERS):
        return False
    evidence = f"{local_part} {context.lower()}"
    return any(marker in evidence for marker in EMAIL_ROLE_MARKERS)


def _emails_from_html(html: str) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    emails: list[str] = []
    for anchor in soup.find_all("a", href=True):
        href = str(anchor.get("href") or "")
        if not href.lower().startswith("mailto:"):
            continue
        email = href.split(":", 1)[1].split("?", 1)[0]
        context = anchor.get_text(" ", strip=True)
        if _is_application_email(email, context=context):
            normalized = email.strip().lower()
            if normalized not in emails:
                emails.append(normalized)
    page_text = soup.get_text(" ", strip=True)
    for email in EMAIL_RE.findall(page_text):
        if not _is_application_email(email, context=page_text):
            continue
        normalized = email.strip().lower()
        if normalized not in emails:
            emails.append(normalized)
    return emails


def _application_rows(connection: sqlite3.Connection, *, limit: int | None) -> list[sqlite3.Row]:
    sql = """
        SELECT
            a.id AS application_id,
            a.company_id,
            a.job_opening_id,
            a.contact_used,
            at.apply_url AS current_apply_url,
            c.name AS company_name,
            c.careers_url,
            c.spontaneous_application_email,
            jo.canonical_url,
            jo.posting_url
        FROM applications a
        JOIN companies c ON c.id = a.company_id
        LEFT JOIN application_targets at ON at.id = a.application_target_id
        LEFT JOIN job_openings jo ON jo.id = a.job_opening_id
        WHERE a.status = 'draft'
          AND a.cover_letter_body IS NOT NULL
          AND a.cover_letter_body != ''
        ORDER BY a.id ASC
    """
    parameters: tuple[object, ...] = ()
    if limit is not None:
        sql += " LIMIT ?"
        parameters = (limit,)
    previous = connection.row_factory
    connection.row_factory = sqlite3.Row
    try:
        return list(connection.execute(sql, parameters).fetchall())
    finally:
        connection.row_factory = previous


def build_sendability_audit(
    connection: sqlite3.Connection,
    *,
    browser_proof_batch_path: str | Path | None = None,
) -> SendabilityAudit:
    queue = list_auto_apply_queue(connection)
    queue_ids = {item.application_id for item in queue}
    channels = Counter(item.channel for item in queue)
    browser_proof_scanned = 0
    browser_ready_ids: tuple[int, ...] = ()
    if browser_proof_batch_path is not None:
        browser_proof_scanned, browser_ready_ids = _browser_ready_ids_from_proof_batch(
            browser_proof_batch_path
        )
        if browser_ready_ids:
            channels["browser_agent"] += len(set(browser_ready_ids) - queue_ids)
    issue_counts: Counter[str] = Counter()
    draft_rows = connection.execute(
        """
        SELECT id
        FROM applications
        WHERE status = 'draft'
          AND cover_letter_body IS NOT NULL
          AND cover_letter_body != ''
        ORDER BY id ASC;
        """
    ).fetchall()
    for (application_id,) in draft_rows:
        decision = select_application_channel(connection, int(application_id))
        if decision.ready:
            continue
        issue_counts.update(issue.code for issue in decision.issues)

    draft_count = int(
        connection.execute(
            "SELECT COUNT(*) FROM applications WHERE status = 'draft';"
        ).fetchone()[0]
    )
    with_letter = int(
        connection.execute(
            """
            SELECT COUNT(*)
            FROM applications
            WHERE cover_letter_body IS NOT NULL
              AND cover_letter_body != '';
            """
        ).fetchone()[0]
    )
    targets_total = int(
        connection.execute("SELECT COUNT(*) FROM application_targets;").fetchone()[0]
    )
    templates_total = int(
        connection.execute("SELECT COUNT(*) FROM form_templates;").fetchone()[0]
    )
    combined_ids = queue_ids.union(browser_ready_ids)
    return SendabilityAudit(
        draft_applications=draft_count,
        applications_with_cover_letter=with_letter,
        auto_apply_selected=len(queue),
        channels=dict(channels),
        blocked_applications=max(0, len(draft_rows) - len(queue)),
        issue_counts=dict(issue_counts),
        application_targets_total=targets_total,
        form_templates_total=templates_total,
        browser_agent_proof_scanned=browser_proof_scanned,
        browser_agent_ready=len(browser_ready_ids),
        browser_agent_ready_application_ids=browser_ready_ids,
        browser_agent_only_ready=len(set(browser_ready_ids) - queue_ids),
        combined_ready=len(combined_ids),
        combined_blocked_applications=max(0, len(draft_rows) - len(combined_ids)),
    )


def _browser_ready_ids_from_proof_batch(
    browser_proof_batch_path: str | Path,
) -> tuple[int, tuple[int, ...]]:
    path = Path(browser_proof_batch_path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    result = payload.get("result", payload)
    if not isinstance(result, dict):
        return 0, ()
    rows = result.get("results", [])
    if not isinstance(rows, list):
        return 0, ()
    ready_ids: list[int] = []
    for row in rows:
        if isinstance(row, dict) and _serialized_browser_result_ready(row):
            try:
                ready_ids.append(int(row["application_id"]))
            except (KeyError, TypeError, ValueError):
                continue
    return len(rows), tuple(sorted(set(ready_ids)))


def _serialized_browser_result_ready(row: dict[str, object]) -> bool:
    if row.get("status") != "pre_submit_ready":
        return False
    if row.get("submit_withheld") is not True:
        return False
    blockers = row.get("blockers")
    if blockers:
        return False
    if int(row.get("fields_seen") or 0) <= 0:
        return False
    if int(row.get("fields_filled") or 0) <= 0:
        return False
    actions = row.get("actions", [])
    if not isinstance(actions, list):
        return False
    for action in actions:
        if not isinstance(action, dict):
            continue
        if action.get("action") == "submit" and action.get("status") != "withheld":
            return False
        if action.get("status") == "skipped" and action.get("detail") in {
            "manual_required",
            "missing_cv_file",
            "missing_email",
            "missing_first_name",
            "missing_last_name",
            "missing_name",
            "missing_phone",
            "missing_country",
            "missing_location",
            "missing_cover_letter",
            "missing_cover_letter_file",
            "missing_linkedin",
            "missing_github",
            "missing_portfolio",
        }:
            return False
    artifacts = row.get("artifacts", {})
    if not isinstance(artifacts, dict):
        return False
    required = (
        "dom_before",
        "screenshot_before",
        "dom_after",
        "screenshot_after",
        "action_log",
        "proof_result",
    )
    return all(key in artifacts and Path(str(artifacts[key])).exists() for key in required)


def prepare_sendability_targets(
    connection: sqlite3.Connection,
    *,
    limit: int | None = None,
    dry_run: bool = False,
    html_fetcher: FetchHtml = fetch_html,
) -> TargetPreparationResult:
    before = build_sendability_audit(connection)
    skipped: Counter[str] = Counter()
    targets: list[PreparedTarget] = []
    rows = _application_rows(connection, limit=limit)

    for row in rows:
        application_id = int(row["application_id"])
        decision = select_application_channel(connection, application_id)
        if decision.ready:
            skipped["already_ready"] += 1
            continue

        email = _clean(row["contact_used"]) or _clean(row["spontaneous_application_email"])
        if email and "@" in email:
            if not dry_run:
                target = upsert_application_target(
                    connection,
                    company_id=int(row["company_id"]),
                    job_opening_id=row["job_opening_id"],
                    apply_type="email",
                    contact_email=email,
                    confidence_score=0.9,
                    recommended_action="send_email",
                    validated_at=None,
                )
                connection.execute(
                    "UPDATE applications SET application_target_id = ? WHERE id = ?;",
                    (target.id, application_id),
                )
            targets.append(
                PreparedTarget(
                    application_id=application_id,
                    company_id=int(row["company_id"]),
                    opening_id=row["job_opening_id"],
                    target_type="email",
                    target_value=email,
                    template_created=False,
                )
            )
            continue

        current_apply_url = _clean(row["current_apply_url"])
        page_url = _clean(row["canonical_url"]) or _clean(row["posting_url"])
        company_careers_url = _clean(row["careers_url"])
        candidate_urls = [
            url for url in (current_apply_url, page_url, company_careers_url) if url
        ]
        candidate_urls = list(dict.fromkeys(candidate_urls))
        if not candidate_urls:
            skipped["missing_posting_url"] += 1
            continue

        company_name = _clean(row["company_name"])
        prepared = False
        for candidate_url in candidate_urls:
            try:
                page_html = html_fetcher(candidate_url)
            except Exception:
                skipped["posting_fetch_failed"] += 1
                continue

            emails = _emails_from_html(page_html)
            if emails:
                email = emails[0]
                if not dry_run:
                    target = upsert_application_target(
                        connection,
                        company_id=int(row["company_id"]),
                        job_opening_id=row["job_opening_id"],
                        apply_type="email",
                        contact_email=email,
                        confidence_score=0.72,
                        recommended_action="send_email",
                        validated_at=None,
                    )
                    connection.execute(
                        "UPDATE applications SET application_target_id = ? WHERE id = ?;",
                        (target.id, application_id),
                    )
                targets.append(
                    PreparedTarget(
                        application_id=application_id,
                        company_id=int(row["company_id"]),
                        opening_id=row["job_opening_id"],
                        target_type="email",
                        target_value=email,
                        template_created=False,
                    )
                )
                prepared = True
                break

            apply_url = _best_apply_url(candidate_url, page_html, company_name=company_name)
            if _requires_account(apply_url):
                skipped["account_required"] += 1
                continue
            try:
                apply_html = page_html if apply_url == candidate_url else html_fetcher(apply_url)
                analysis = analyze_form_structure(
                    apply_html,
                    source_url=apply_url,
                    platform=_platform_for_url(apply_url),
                )
            except (Exception, FormAnalysisError):
                skipped["form_analysis_failed"] += 1
                continue
            if not _analysis_looks_like_application(analysis):
                skipped["not_application_form"] += 1
                continue

            if not dry_run:
                template = get_form_template_by_signature(
                    connection,
                    analysis.form_signature,
                )
                if template is None:
                    template = create_form_template(
                        connection,
                        platform=analysis.platform,
                        source_url=analysis.source_url,
                        form_signature=analysis.form_signature,
                        form_name=analysis.form_name,
                        learned=False,
                        confidence_score=analysis.confidence_score,
                        fields=analysis.fields_payload(),
                        mapping=analysis.mapping_payload(),
                        failure_notes=json.dumps({"warnings": analysis.warnings}, ensure_ascii=False),
                    )
                elif not template.learned:
                    template = update_form_template(
                        connection,
                        template_id=template.id,
                        confidence_score=analysis.confidence_score,
                        fields=analysis.fields_payload(),
                        mapping=analysis.mapping_payload(),
                        failure_notes=json.dumps({"warnings": analysis.warnings}, ensure_ascii=False),
                    )
                target = upsert_application_target(
                    connection,
                    company_id=int(row["company_id"]),
                    job_opening_id=row["job_opening_id"],
                    apply_type=analysis.platform,
                    apply_url=apply_url,
                    confidence_score=analysis.confidence_score,
                    recommended_action="submit_webform",
                    validated_at=None,
                )
                connection.execute(
                    "UPDATE applications SET application_target_id = ? WHERE id = ?;",
                    (target.id, application_id),
                )
                template_created = template.id is not None
            else:
                template_created = True

            targets.append(
                PreparedTarget(
                    application_id=application_id,
                    company_id=int(row["company_id"]),
                    opening_id=row["job_opening_id"],
                    target_type="webform",
                    target_value=apply_url,
                    template_created=template_created,
                )
            )
            prepared = True
            break
        if prepared:
            continue

    if not dry_run:
        connection.commit()
    after = build_sendability_audit(connection)
    return TargetPreparationResult(
        scanned=len(rows),
        prepared=len(targets),
        dry_run=dry_run,
        skipped=dict(skipped),
        targets=targets,
        before=before,
        after=after,
    )


def prepare_browser_proof_targets(
    connection: sqlite3.Connection,
    *,
    limit: int | None = None,
    dry_run: bool = False,
) -> BrowserProofTargetPreparationResult:
    rows = _application_rows(connection, limit=limit)
    skipped: Counter[str] = Counter()
    targets: list[PreparedTarget] = []

    for row in rows:
        application_id = int(row["application_id"])
        current_apply_url = _clean(row["current_apply_url"])
        if current_apply_url:
            skipped["already_has_apply_url"] += 1
            continue
        company_careers_url = _clean(row["careers_url"])
        if not company_careers_url:
            skipped["missing_company_careers_url"] += 1
            continue
        company_domain = _clean(
            connection.execute(
                "SELECT domain FROM companies WHERE id = ?;",
                (int(row["company_id"]),),
            ).fetchone()[0]
        )
        if not _is_browser_proof_target_url(
            company_careers_url,
            company_domain=company_domain,
        ):
            skipped["not_browser_proof_target_url"] += 1
            continue

        if not dry_run:
            target = upsert_application_target(
                connection,
                company_id=int(row["company_id"]),
                job_opening_id=row["job_opening_id"],
                apply_type="browser",
                apply_url=company_careers_url,
                confidence_score=0.65,
                recommended_action="browser_pre_submit_proof",
                validated_at=None,
            )
            connection.execute(
                "UPDATE applications SET application_target_id = ? WHERE id = ?;",
                (target.id, application_id),
            )

        targets.append(
            PreparedTarget(
                application_id=application_id,
                company_id=int(row["company_id"]),
                opening_id=row["job_opening_id"],
                target_type="browser",
                target_value=company_careers_url,
                template_created=False,
            )
        )

    if not dry_run:
        connection.commit()
    return BrowserProofTargetPreparationResult(
        scanned=len(rows),
        prepared=len(targets),
        dry_run=dry_run,
        skipped=dict(skipped),
        targets=targets,
    )


def convert_qualified_openings_to_applications(
    connection: sqlite3.Connection,
    *,
    limit: int | None = None,
    dry_run: bool = False,
) -> OpeningApplicationConversionResult:
    sql = """
        SELECT jo.id, jo.company_id
        FROM job_openings jo
        WHERE jo.status = 'qualified'
          AND NOT EXISTS (
              SELECT 1 FROM applications a WHERE a.job_opening_id = jo.id
          )
        ORDER BY jo.id ASC
    """
    parameters: tuple[object, ...] = ()
    if limit is not None:
        sql += " LIMIT ?"
        parameters = (limit,)
    rows = connection.execute(sql, parameters).fetchall()
    application_ids: list[int] = []
    if dry_run:
        return OpeningApplicationConversionResult(
            scanned=len(rows),
            created=0,
            dry_run=True,
            application_ids=[],
        )

    for opening_id, company_id in rows:
        cursor = connection.execute(
            """
            INSERT INTO applications (
                company_id,
                job_opening_id,
                application_type,
                status,
                notes
            )
            VALUES (?, ?, 'targeted', 'draft', ?);
            """,
            (
                int(company_id),
                int(opening_id),
                "created from qualified opening by sendability preparation",
            ),
        )
        application_ids.append(int(cursor.lastrowid))
    connection.commit()
    return OpeningApplicationConversionResult(
        scanned=len(rows),
        created=len(application_ids),
        dry_run=False,
        application_ids=application_ids,
    )


def harvest_direct_company_links(
    connection: sqlite3.Connection,
    *,
    limit: int | None = None,
    dry_run: bool = False,
    html_fetcher: FetchHtml = fetch_html_with_urllib_then_crawl4ai,
) -> DirectCompanyLinkHarvestResult:
    sql = """
        SELECT
            a.id AS application_id,
            a.company_id,
            a.job_opening_id,
            c.name AS company_name,
            c.domain,
            c.careers_url,
            jo.canonical_url,
            jo.posting_url
        FROM applications a
        JOIN companies c ON c.id = a.company_id
        JOIN job_openings jo ON jo.id = a.job_opening_id
        WHERE a.status = 'draft'
          AND a.cover_letter_body IS NOT NULL
          AND a.cover_letter_body != ''
        ORDER BY a.id ASC
    """
    parameters: tuple[object, ...] = ()
    if limit is not None:
        sql += " LIMIT ?"
        parameters = (limit,)

    previous = connection.row_factory
    connection.row_factory = sqlite3.Row
    try:
        rows = list(connection.execute(sql, parameters).fetchall())
    finally:
        connection.row_factory = previous

    skipped: Counter[str] = Counter()
    links: list[DirectCompanyLink] = []
    updated_company_ids: set[int] = set()

    for row in rows:
        source_url = _clean(row["canonical_url"]) or _clean(row["posting_url"])
        if not source_url:
            skipped["missing_source_url"] += 1
            continue
        source_host = urllib.parse.urlparse(source_url).hostname or ""
        if not any(marker in source_host for marker in SOURCE_AGGREGATOR_HOST_MARKERS):
            skipped["not_supported_aggregator"] += 1
            continue
        try:
            html = html_fetcher(source_url)
        except Exception:
            skipped["fetch_failed"] += 1
            continue
        direct_url = _best_external_company_url(
            source_url,
            html,
            company_name=_clean(row["company_name"]),
        )
        if not direct_url:
            skipped["no_direct_company_link"] += 1
            continue
        domain = urllib.parse.urlparse(direct_url).hostname or ""
        if not domain:
            skipped["missing_domain"] += 1
            continue

        company_id = int(row["company_id"])
        link = DirectCompanyLink(
            application_id=int(row["application_id"]),
            company_id=company_id,
            company_name=str(row["company_name"]),
            opening_id=row["job_opening_id"],
            source_url=source_url,
            direct_url=direct_url,
            domain=domain,
        )
        links.append(link)

        if dry_run:
            continue

        existing_careers_url = _clean(row["careers_url"])
        existing_domain = _clean(row["domain"])
        updates: dict[str, object] = {}
        if (
            _is_company_owned_host(domain)
            and (not existing_domain or existing_domain.endswith("weworkremotely.com"))
        ):
            updates["domain"] = domain
        if (
            not existing_careers_url
            or "weworkremotely.com" in existing_careers_url
            or "/career-services/" in existing_careers_url
        ):
            updates["careers_url"] = direct_url
        if updates:
            assignments = [f"{field} = ?" for field in updates]
            connection.execute(
                f"""
                UPDATE companies
                SET {", ".join(assignments)}, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?;
                """,
                [*updates.values(), company_id],
            )
            updated_company_ids.add(company_id)

    if not dry_run:
        connection.commit()
    return DirectCompanyLinkHarvestResult(
        scanned=len(rows),
        found=len(links),
        updated_companies=len(updated_company_ids),
        dry_run=dry_run,
        skipped=dict(skipped),
        links=links,
    )


def recover_apply_urls_from_source_candidates(
    connection: sqlite3.Connection,
    *,
    limit: int | None = None,
    dry_run: bool = False,
) -> ApplyUrlRecoveryResult:
    rows = _application_rows(connection, limit=limit)
    skipped: Counter[str] = Counter()
    recovered: list[RecoveredApplyUrl] = []
    updated_company_ids: set[int] = set()

    previous = connection.row_factory
    connection.row_factory = sqlite3.Row
    try:
        candidates = list(
            connection.execute(
                """
                SELECT
                    id,
                    discovered_url,
                    root_url,
                    domain,
                    title_hint,
                    description_hint,
                    source_name,
                    source_type_candidate
                FROM source_candidates
                ORDER BY id ASC;
                """
            ).fetchall()
        )
    finally:
        connection.row_factory = previous

    for row in rows:
        application_id = int(row["application_id"])
        decision = select_application_channel(connection, application_id)
        if decision.ready:
            skipped["already_ready"] += 1
            continue
        if not any(issue.code == "missing_apply_url" for issue in decision.issues):
            skipped["not_missing_apply_url"] += 1
            continue

        company_name = _clean(row["company_name"])
        best_match: RecoveredApplyUrl | None = None
        for candidate in candidates:
            candidate_url = _clean(candidate["discovered_url"]) or _clean(candidate["root_url"])
            if not candidate_url:
                continue
            if _url_is_rejected_for_apply_recovery(candidate_url):
                continue
            context = " ".join(
                value
                for value in (
                    _clean(candidate["title_hint"]),
                    _clean(candidate["description_hint"]),
                    _clean(candidate["source_name"]),
                    _clean(candidate["source_type_candidate"]),
                )
                if value
            )
            if not _has_apply_intent(candidate_url, context):
                continue
            if not _candidate_identity_matches_company(
                url=candidate_url,
                company_name=company_name,
                context=context,
            ):
                continue
            domain = urllib.parse.urlparse(candidate_url).hostname or ""
            best_match = RecoveredApplyUrl(
                application_id=application_id,
                company_id=int(row["company_id"]),
                company_name=str(row["company_name"]),
                candidate_id=int(candidate["id"]),
                source_url=candidate_url,
                recovered_url=candidate_url,
                domain=domain,
                evidence=context[:500],
            )
            break

        if best_match is None:
            skipped["no_strict_candidate_match"] += 1
            continue

        recovered.append(best_match)
        if dry_run:
            continue

        company_id = int(row["company_id"])
        existing_careers_url = _clean(row["careers_url"])
        if not existing_careers_url:
            connection.execute(
                """
                UPDATE companies
                SET careers_url = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?;
                """,
                (best_match.recovered_url, company_id),
            )
            updated_company_ids.add(company_id)

    if not dry_run:
        connection.commit()
    return ApplyUrlRecoveryResult(
        scanned=len(rows),
        found=len(recovered),
        updated_companies=len(updated_company_ids),
        dry_run=dry_run,
        skipped=dict(skipped),
        recovered=recovered,
    )


def acquire_missing_target_company_evidence(
    connection: sqlite3.Connection,
    *,
    limit: int | None = None,
    dry_run: bool = False,
    html_fetcher: FetchHtml = fetch_html_with_urllib_then_crawl4ai,
) -> CompanyApplyEvidenceAcquisitionResult:
    rows = _application_rows(connection, limit=limit)
    skipped: Counter[str] = Counter()
    rejected: Counter[str] = Counter()
    acquired: list[AcquiredCompanyApplyEvidence] = []
    targets_created = 0

    for row in rows:
        application_id = int(row["application_id"])
        decision = select_application_channel(connection, application_id)
        if decision.ready:
            skipped["already_ready"] += 1
            continue
        if not any(issue.code == "missing_apply_url" for issue in decision.issues):
            skipped["not_missing_apply_url"] += 1
            continue

        company_name = _clean(row["company_name"])
        company_domain = _clean(
            connection.execute(
                "SELECT domain FROM companies WHERE id = ?;",
                (int(row["company_id"]),),
            ).fetchone()[0]
        )
        homepage_url = _domain_homepage_url(company_domain or "")
        if homepage_url is None:
            skipped["missing_official_domain"] += 1
            continue

        seed_urls = [
            url
            for url in (
                _clean(row["careers_url"]),
                homepage_url,
                *_standard_careers_urls(homepage_url),
            )
            if url
        ]
        seed_urls = list(dict.fromkeys(seed_urls))

        match: AcquiredCompanyApplyEvidence | None = None
        for seed_url in seed_urls:
            if not _official_or_ats_url_matches_company(
                seed_url,
                company_domain=company_domain,
                company_name=company_name,
            ):
                rejected["seed_url_identity_mismatch"] += 1
                continue
            try:
                html = html_fetcher(seed_url)
            except Exception:
                rejected["fetch_failed"] += 1
                continue
            if not html:
                rejected["empty_html"] += 1
                continue

            candidates = [
                _best_apply_url(seed_url, html, company_name=company_name),
                _best_external_company_url(
                    seed_url,
                    html,
                    company_name=company_name,
                ),
            ]
            candidates = [url for url in candidates if url]
            for candidate_url in candidates:
                if not _has_apply_intent(candidate_url, ""):
                    rejected["missing_apply_intent"] += 1
                    continue
                if not _is_direct_application_endpoint(candidate_url):
                    rejected["not_direct_application_endpoint"] += 1
                    continue
                if not _official_or_ats_url_matches_company(
                    candidate_url,
                    company_domain=company_domain,
                    company_name=company_name,
                ):
                    rejected["candidate_identity_mismatch"] += 1
                    continue
                domain = urllib.parse.urlparse(candidate_url).hostname or ""
                method = "seed_url" if candidate_url == seed_url else "page_link"
                match = AcquiredCompanyApplyEvidence(
                    application_id=application_id,
                    company_id=int(row["company_id"]),
                    company_name=str(row["company_name"]),
                    evidence_url=seed_url,
                    acquired_url=candidate_url,
                    domain=domain,
                    method=method,
                )
                break
            if match is not None:
                break

        if match is None:
            skipped["no_official_apply_evidence"] += 1
            continue

        acquired.append(match)
        if dry_run:
            continue

        target = upsert_application_target(
            connection,
            company_id=match.company_id,
            job_opening_id=row["job_opening_id"],
            apply_type=_platform_for_url(match.acquired_url),
            apply_url=match.acquired_url,
            confidence_score=0.7,
            recommended_action="submit_webform",
            validated_at=None,
        )
        connection.execute(
            "UPDATE applications SET application_target_id = ? WHERE id = ?;",
            (target.id, application_id),
        )
        targets_created += 1
        if not _clean(row["careers_url"]):
            connection.execute(
                """
                UPDATE companies
                SET careers_url = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?;
                """,
                (match.acquired_url, match.company_id),
            )

    if not dry_run:
        connection.commit()
    return CompanyApplyEvidenceAcquisitionResult(
        scanned=len(rows),
        found=len(acquired),
        targets_created=targets_created,
        dry_run=dry_run,
        skipped=dict(skipped),
        rejected=dict(rejected),
        acquired=acquired,
    )


def acquire_official_domains_from_source_candidates(
    connection: sqlite3.Connection,
    *,
    limit: int | None = None,
    dry_run: bool = False,
) -> OfficialDomainAcquisitionResult:
    previous = connection.row_factory
    connection.row_factory = sqlite3.Row
    try:
        sql = """
            SELECT DISTINCT
                c.id AS company_id,
                c.name AS company_name,
                c.domain,
                c.careers_url
            FROM applications a
            JOIN companies c ON c.id = a.company_id
            WHERE a.status = 'draft'
              AND a.cover_letter_body IS NOT NULL
              AND a.cover_letter_body != ''
              AND (c.domain IS NULL OR c.domain = '')
              AND NOT EXISTS (
                  SELECT 1
                  FROM application_targets at
                  WHERE at.company_id = a.company_id
                    AND at.apply_url IS NOT NULL
                    AND at.apply_url != ''
                    AND (at.job_opening_id = a.job_opening_id OR at.job_opening_id IS NULL)
              )
            ORDER BY c.id ASC
        """
        parameters: tuple[object, ...] = ()
        if limit is not None:
            sql += " LIMIT ?"
            parameters = (limit,)
        companies = list(connection.execute(sql, parameters).fetchall())
        candidates = list(
            connection.execute(
                """
                SELECT
                    id,
                    discovered_url,
                    root_url,
                    domain,
                    title_hint,
                    description_hint,
                    source_name,
                    source_type_candidate
                FROM source_candidates
                ORDER BY id ASC;
                """
            ).fetchall()
        )
    finally:
        connection.row_factory = previous

    skipped: Counter[str] = Counter()
    acquired: list[AcquiredOfficialDomain] = []
    updated_company_ids: set[int] = set()

    for company in companies:
        company_name = _clean(company["company_name"])
        if not _company_tokens(company_name):
            skipped["weak_company_name"] += 1
            continue

        match: AcquiredOfficialDomain | None = None
        for candidate in candidates:
            evidence_url = _clean(candidate["discovered_url"]) or _clean(candidate["root_url"])
            if not evidence_url:
                continue
            matched_tokens = _official_domain_match_tokens(evidence_url, company_name)
            if not matched_tokens:
                continue
            domain = _host_for_url(evidence_url)
            careers_url = evidence_url if _has_apply_intent(evidence_url, "") else None
            match = AcquiredOfficialDomain(
                company_id=int(company["company_id"]),
                company_name=str(company["company_name"]),
                candidate_id=int(candidate["id"]),
                evidence_url=evidence_url,
                domain=domain,
                matched_tokens=matched_tokens,
                careers_url=careers_url,
            )
            break

        if match is None:
            skipped["no_strict_domain_match"] += 1
            continue

        acquired.append(match)
        if dry_run:
            continue

        updates: dict[str, object] = {"domain": match.domain}
        if match.careers_url and not _clean(company["careers_url"]):
            updates["careers_url"] = match.careers_url
        assignments = [f"{field} = ?" for field in updates]
        connection.execute(
            f"""
            UPDATE companies
            SET {", ".join(assignments)}, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
            """,
            [*updates.values(), match.company_id],
        )
        updated_company_ids.add(match.company_id)

    if not dry_run:
        connection.commit()
    return OfficialDomainAcquisitionResult(
        scanned_companies=len(companies),
        found=len(acquired),
        updated_companies=len(updated_company_ids),
        dry_run=dry_run,
        skipped=dict(skipped),
        acquired=acquired,
    )
