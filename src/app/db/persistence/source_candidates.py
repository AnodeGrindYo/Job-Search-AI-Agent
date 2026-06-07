from __future__ import annotations

import re
import sqlite3
import unicodedata
from dataclasses import dataclass
from difflib import SequenceMatcher
from urllib.parse import urlparse

from ._common import fetch_optional_single


SOURCE_CANDIDATE_COLUMNS = (
    "id",
    "discovered_url",
    "dedupe_key",
    "root_url",
    "source_name",
    "source_type_candidate",
    "access_mode_candidate",
    "discovery_method",
    "discovery_query",
    "discovered_from_url",
    "domain",
    "title_hint",
    "description_hint",
    "country_hint",
    "language_hint",
    "remote_friendly_hint",
    "confidence_score",
    "is_promotable",
    "promotion_reason",
    "rejection_reason",
    "promoted_source_id",
    "first_seen_at",
    "last_seen_at",
    "duplicate_of_candidate_id",
    "duplicate_of_source_id",
    "duplicate_match_method",
    "duplicate_match_score",
    "discovery_session_id",
    "review_status",
    "review_notes",
    "reviewed_at",
    "created_at",
    "updated_at",
    "llm_score",
    "llm_reasoning",
    "llm_site_type",
    "llm_geographic_scope",
    "llm_geographic_focus",
    "llm_resource_focus",
    "llm_assessed_at",
)

SOURCE_CANDIDATE_SELECT = ", ".join(SOURCE_CANDIDATE_COLUMNS)
VALID_REVIEW_STATUSES = frozenset({"pending", "accepted", "rejected"})
_DUPLICATE_PREFIX_LABELS = frozenset(
    {
        "www",
        "jobs",
        "job",
        "careers",
        "career",
        "emploi",
        "recrutement",
        "talent",
        "join",
        "apply",
        "work",
        "welcome",
        "boards",
        "board",
        "portal",
        "remote",
    }
)
_DUPLICATE_LABEL_NOISE = frozenset(
    {
        "job",
        "jobs",
        "board",
        "boards",
        "career",
        "careers",
        "hiring",
        "remote",
        "emploi",
        "emplois",
        "offre",
        "offres",
        "recrutement",
        "portal",
        "site",
        "official",
    }
)
_ATS_HOST_SUFFIXES = frozenset(
    {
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
        "jobs.ashbyhq.com",
        "breezy.hr",
        "jobvite.com",
        "icims.com",
        "myworkdayjobs.com",
        "ultipro.com",
        "teamtailor.com",
        "welcometothejungle.com",
    }
)


def normalize_url_for_dedupe(url: str) -> str:
    """Normalize a URL into a stable dedupe key.

    Strips trailing slashes, lowercases scheme and host, removes default ports,
    removes common tracking fragments and parameters.
    """
    parsed = urlparse(url.strip())
    scheme = (parsed.scheme or "https").lower()
    host = (parsed.hostname or "").lower()
    port = parsed.port
    if port in (80, 443, None):
        netloc = host
    else:
        netloc = f"{host}:{port}"
    path = parsed.path.rstrip("/") or ""
    return f"{scheme}://{netloc}{path}"


def extract_domain(url: str) -> str | None:
    """Extract the domain (hostname) from a URL."""
    parsed = urlparse(url.strip())
    host = (parsed.hostname or "").lower()
    return host if host else None


@dataclass(frozen=True, slots=True)
class SourceCandidateDuplicateMatch:
    duplicate_of_candidate_id: int | None
    duplicate_of_source_id: int | None
    duplicate_match_method: str | None
    duplicate_match_score: float | None


NO_DUPLICATE_MATCH = SourceCandidateDuplicateMatch(
    duplicate_of_candidate_id=None,
    duplicate_of_source_id=None,
    duplicate_match_method=None,
    duplicate_match_score=None,
)


def _ascii_fold(value: str) -> str:
    return (
        unicodedata.normalize("NFKD", value)
        .encode("ascii", "ignore")
        .decode("ascii")
    )


def normalize_candidate_label_for_match(value: str | None) -> str:
    if not value:
        return ""
    folded = _ascii_fold(value).lower()
    tokens = re.findall(r"[a-z0-9]+", folded)
    if not tokens:
        return ""
    filtered = [token for token in tokens if token not in _DUPLICATE_LABEL_NOISE]
    if filtered:
        tokens = filtered
    long_tokens = [token for token in tokens if len(token) > 1]
    if long_tokens:
        tokens = long_tokens
    return " ".join(tokens)


def normalize_candidate_domain_for_match(
    discovered_url: str,
    *,
    domain: str | None = None,
) -> str:
    parsed = urlparse(discovered_url.strip())
    host = (domain or parsed.hostname or "").lower().strip(".")
    if not host:
        return ""

    if any(host == suffix or host.endswith(f".{suffix}") for suffix in _ATS_HOST_SUFFIXES):
        first_segment = ""
        for segment in parsed.path.split("/"):
            trimmed = segment.strip().lower()
            if trimmed:
                first_segment = trimmed
                break
        if first_segment:
            return f"{host}/{first_segment}"
        return host

    labels = [label for label in host.split(".") if label]
    while len(labels) > 2 and labels[0] in _DUPLICATE_PREFIX_LABELS:
        labels = labels[1:]
    return ".".join(labels)


def _candidate_type_family(source_type: str | None) -> str:
    normalized = (source_type or "unknown").strip().lower()
    if normalized in {"job_board", "remote_job_board", "remote_board"}:
        return "job_board"
    if normalized in {"company_careers_hub", "careers_site"}:
        return "careers_site"
    if normalized == "aggregator":
        return "aggregator"
    return "unknown"


def _candidate_type_families_compatible(left: str | None, right: str | None) -> bool:
    left_family = _candidate_type_family(left)
    right_family = _candidate_type_family(right)
    if "unknown" in {left_family, right_family}:
        return True
    return left_family == right_family


def _build_candidate_match_label(
    *,
    discovered_url: str,
    domain: str | None,
    source_name: str | None,
    title_hint: str | None,
) -> str:
    for candidate_text in (source_name, title_hint):
        label = normalize_candidate_label_for_match(candidate_text)
        if label:
            return label

    domain_key = normalize_candidate_domain_for_match(discovered_url, domain=domain)
    if "/" in domain_key:
        host_part, path_part = domain_key.split("/", 1)
        path_label = normalize_candidate_label_for_match(path_part)
        if path_label:
            return path_label
    else:
        host_part = domain_key

    host_labels = [label for label in host_part.split(".") if label]
    if len(host_labels) > 1:
        host_labels = host_labels[:-1]
    host_labels = [label for label in host_labels if label not in _DUPLICATE_PREFIX_LABELS]
    return normalize_candidate_label_for_match(" ".join(host_labels))


def _label_similarity(left: str, right: str) -> float:
    if not left or not right:
        return 0.0
    if left == right:
        return 1.0
    ratio = SequenceMatcher(None, left, right).ratio()
    left_tokens = set(left.split())
    right_tokens = set(right.split())
    if not left_tokens or not right_tokens:
        return ratio
    overlap = len(left_tokens & right_tokens) / len(left_tokens | right_tokens)
    return max(ratio, overlap)


def detect_source_candidate_duplicate_match(
    connection: sqlite3.Connection,
    *,
    discovered_url: str,
    domain: str | None = None,
    source_name: str | None = None,
    title_hint: str | None = None,
    source_type_candidate: str | None = None,
    exclude_candidate_id: int | None = None,
) -> SourceCandidateDuplicateMatch:
    dedupe_key = normalize_url_for_dedupe(discovered_url)
    effective_domain = domain or extract_domain(discovered_url)
    domain_key = normalize_candidate_domain_for_match(
        discovered_url,
        domain=effective_domain,
    )
    if not domain_key:
        return NO_DUPLICATE_MATCH

    label_key = _build_candidate_match_label(
        discovered_url=discovered_url,
        domain=effective_domain,
        source_name=source_name,
        title_hint=title_hint,
    )

    best_match = NO_DUPLICATE_MATCH
    best_score = 0.0

    source_rows = connection.execute(
        """
        SELECT id, source_name, root_url, source_type
        FROM sources_registry
        WHERE root_url IS NOT NULL;
        """
    ).fetchall()
    for source_id, existing_name, existing_root_url, existing_type in source_rows:
        if not existing_root_url:
            continue
        existing_dedupe_key = normalize_url_for_dedupe(existing_root_url)
        if existing_dedupe_key == dedupe_key:
            return SourceCandidateDuplicateMatch(
                duplicate_of_candidate_id=None,
                duplicate_of_source_id=int(source_id),
                duplicate_match_method="exact_source_url",
                duplicate_match_score=1.0,
            )

        existing_domain = extract_domain(existing_root_url)
        existing_domain_key = normalize_candidate_domain_for_match(
            existing_root_url,
            domain=existing_domain,
        )
        if existing_domain_key != domain_key:
            continue
        if not _candidate_type_families_compatible(source_type_candidate, existing_type):
            continue

        existing_label = _build_candidate_match_label(
            discovered_url=existing_root_url,
            domain=existing_domain,
            source_name=existing_name,
            title_hint=None,
        )
        score = _label_similarity(label_key, existing_label)
        if score >= 0.82 and score > best_score:
            best_score = score
            best_match = SourceCandidateDuplicateMatch(
                duplicate_of_candidate_id=None,
                duplicate_of_source_id=int(source_id),
                duplicate_match_method="domain_label_source_match",
                duplicate_match_score=round(score, 4),
            )

    candidate_rows = connection.execute(
        """
        SELECT
            id,
            discovered_url,
            domain,
            source_name,
            title_hint,
            source_type_candidate,
            promoted_source_id
        FROM source_candidates
        WHERE (? IS NULL OR id != ?);
        """,
        (exclude_candidate_id, exclude_candidate_id),
    ).fetchall()
    for (
        existing_id,
        existing_url,
        existing_domain,
        existing_name,
        existing_title_hint,
        existing_type,
        promoted_source_id,
    ) in candidate_rows:
        if not existing_url:
            continue
        existing_domain_key = normalize_candidate_domain_for_match(
            existing_url,
            domain=existing_domain,
        )
        if existing_domain_key != domain_key:
            continue
        if not _candidate_type_families_compatible(source_type_candidate, existing_type):
            continue

        existing_label = _build_candidate_match_label(
            discovered_url=existing_url,
            domain=existing_domain,
            source_name=existing_name,
            title_hint=existing_title_hint,
        )
        score = _label_similarity(label_key, existing_label)
        if score < 0.82 or score <= best_score:
            continue

        if promoted_source_id is not None:
            best_match = SourceCandidateDuplicateMatch(
                duplicate_of_candidate_id=None,
                duplicate_of_source_id=int(promoted_source_id),
                duplicate_match_method="promoted_candidate_duplicate",
                duplicate_match_score=round(score, 4),
            )
        else:
            best_match = SourceCandidateDuplicateMatch(
                duplicate_of_candidate_id=int(existing_id),
                duplicate_of_source_id=None,
                duplicate_match_method="domain_label_candidate_match",
                duplicate_match_score=round(score, 4),
            )
        best_score = score

    return best_match


@dataclass(frozen=True, slots=True)
class SourceCandidateRecord:
    id: int
    discovered_url: str
    dedupe_key: str
    root_url: str | None
    source_name: str | None
    source_type_candidate: str | None
    access_mode_candidate: str | None
    discovery_method: str | None
    discovery_query: str | None
    discovered_from_url: str | None
    domain: str | None
    title_hint: str | None
    description_hint: str | None
    country_hint: str | None
    language_hint: str | None
    remote_friendly_hint: bool | None
    confidence_score: float | None
    is_promotable: bool
    promotion_reason: str | None
    rejection_reason: str | None
    promoted_source_id: int | None
    first_seen_at: str
    last_seen_at: str
    duplicate_of_candidate_id: int | None
    duplicate_of_source_id: int | None
    duplicate_match_method: str | None
    duplicate_match_score: float | None
    discovery_session_id: str | None
    review_status: str
    review_notes: str | None
    reviewed_at: str | None
    created_at: str
    updated_at: str
    llm_score: float | None
    llm_reasoning: str | None
    llm_site_type: str | None
    llm_geographic_scope: str | None
    llm_geographic_focus: str | None
    llm_resource_focus: str | None
    llm_assessed_at: str | None

    @classmethod
    def from_row(cls, row: tuple[object, ...]) -> "SourceCandidateRecord":
        return cls(
            id=row[0],
            discovered_url=row[1],
            dedupe_key=row[2],
            root_url=row[3],
            source_name=row[4],
            source_type_candidate=row[5],
            access_mode_candidate=row[6],
            discovery_method=row[7],
            discovery_query=row[8],
            discovered_from_url=row[9],
            domain=row[10],
            title_hint=row[11],
            description_hint=row[12],
            country_hint=row[13],
            language_hint=row[14],
            remote_friendly_hint=bool(row[15]) if row[15] is not None else None,
            confidence_score=row[16],
            is_promotable=bool(row[17]),
            promotion_reason=row[18],
            rejection_reason=row[19],
            promoted_source_id=row[20],
            first_seen_at=row[21],
            last_seen_at=row[22],
            duplicate_of_candidate_id=row[23],
            duplicate_of_source_id=row[24],
            duplicate_match_method=row[25],
            duplicate_match_score=float(row[26]) if row[26] is not None else None,
            discovery_session_id=row[27],
            review_status=row[28],
            review_notes=row[29],
            reviewed_at=row[30],
            created_at=row[31],
            updated_at=row[32],
            llm_score=float(row[33]) if row[33] is not None else None,
            llm_reasoning=row[34],
            llm_site_type=row[35],
            llm_geographic_scope=row[36],
            llm_geographic_focus=row[37],
            llm_resource_focus=row[38],
            llm_assessed_at=row[39],
        )


def _normalize_review_status(review_status: str | None) -> str:
    status = (review_status or "pending").strip().lower()
    if status not in VALID_REVIEW_STATUSES:
        raise ValueError(
            f"review_status must be one of {sorted(VALID_REVIEW_STATUSES)}"
        )
    return status


def get_source_candidate_by_id(
    connection: sqlite3.Connection,
    candidate_id: int,
) -> SourceCandidateRecord | None:
    return fetch_optional_single(
        connection,
        f"SELECT {SOURCE_CANDIDATE_SELECT} FROM source_candidates WHERE id = ?;",
        (candidate_id,),
        SourceCandidateRecord.from_row,
        entity_name="source candidate",
        lookup_description=f"id={candidate_id}",
    )


def get_source_candidate_by_dedupe_key(
    connection: sqlite3.Connection,
    dedupe_key: str,
) -> SourceCandidateRecord | None:
    return fetch_optional_single(
        connection,
        f"SELECT {SOURCE_CANDIDATE_SELECT} FROM source_candidates WHERE dedupe_key = ?;",
        (dedupe_key,),
        SourceCandidateRecord.from_row,
        entity_name="source candidate",
        lookup_description=f"dedupe_key={dedupe_key!r}",
    )


def create_source_candidate(
    connection: sqlite3.Connection,
    *,
    discovered_url: str,
    dedupe_key: str | None = None,
    root_url: str | None = None,
    source_name: str | None = None,
    source_type_candidate: str | None = None,
    access_mode_candidate: str | None = None,
    discovery_method: str | None = None,
    discovery_query: str | None = None,
    discovered_from_url: str | None = None,
    domain: str | None = None,
    title_hint: str | None = None,
    description_hint: str | None = None,
    country_hint: str | None = None,
    language_hint: str | None = None,
    remote_friendly_hint: bool | None = None,
    confidence_score: float | None = None,
    is_promotable: bool = False,
    promotion_reason: str | None = None,
    rejection_reason: str | None = None,
    duplicate_of_candidate_id: int | None = None,
    duplicate_of_source_id: int | None = None,
    duplicate_match_method: str | None = None,
    duplicate_match_score: float | None = None,
    discovery_session_id: str | None = None,
    review_status: str = "pending",
    review_notes: str | None = None,
    reviewed_at: str | None = None,
    llm_score: float | None = None,
    llm_reasoning: str | None = None,
    llm_site_type: str | None = None,
    llm_geographic_scope: str | None = None,
    llm_geographic_focus: str | None = None,
    llm_resource_focus: str | None = None,
    llm_assessed_at: str | None = None,
) -> SourceCandidateRecord:
    if dedupe_key is None:
        dedupe_key = normalize_url_for_dedupe(discovered_url)
    if domain is None:
        domain = extract_domain(discovered_url)
    review_status = _normalize_review_status(review_status)
    if (
        duplicate_of_candidate_id is None
        and duplicate_of_source_id is None
        and duplicate_match_method is None
        and duplicate_match_score is None
    ):
        duplicate_match = detect_source_candidate_duplicate_match(
            connection,
            discovered_url=discovered_url,
            domain=domain,
            source_name=source_name,
            title_hint=title_hint,
            source_type_candidate=source_type_candidate,
        )
        duplicate_of_candidate_id = duplicate_match.duplicate_of_candidate_id
        duplicate_of_source_id = duplicate_match.duplicate_of_source_id
        duplicate_match_method = duplicate_match.duplicate_match_method
        duplicate_match_score = duplicate_match.duplicate_match_score

    remote_int = None
    if remote_friendly_hint is not None:
        remote_int = 1 if remote_friendly_hint else 0

    cursor = connection.execute(
        """
        INSERT INTO source_candidates (
            discovered_url, dedupe_key, root_url, source_name,
            source_type_candidate, access_mode_candidate,
            discovery_method, discovery_query, discovered_from_url,
            domain, title_hint, description_hint,
            country_hint, language_hint, remote_friendly_hint,
            confidence_score, is_promotable, promotion_reason, rejection_reason,
            duplicate_of_candidate_id, duplicate_of_source_id,
            duplicate_match_method, duplicate_match_score,
            discovery_session_id, review_status, review_notes, reviewed_at,
            llm_score, llm_reasoning, llm_site_type,
            llm_geographic_scope, llm_geographic_focus, llm_resource_focus, llm_assessed_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        (
            discovered_url,
            dedupe_key,
            root_url,
            source_name,
            source_type_candidate,
            access_mode_candidate,
            discovery_method,
            discovery_query,
            discovered_from_url,
            domain,
            title_hint,
            description_hint,
            country_hint,
            language_hint,
            remote_int,
            confidence_score,
            1 if is_promotable else 0,
            promotion_reason,
            rejection_reason,
            duplicate_of_candidate_id,
            duplicate_of_source_id,
            duplicate_match_method,
            duplicate_match_score,
            discovery_session_id,
            review_status,
            review_notes,
            reviewed_at,
            llm_score,
            llm_reasoning,
            llm_site_type,
            llm_geographic_scope,
            llm_geographic_focus,
            llm_resource_focus,
            llm_assessed_at,
        ),
    )
    record = get_source_candidate_by_id(connection, cursor.lastrowid)
    if record is None:  # pragma: no cover - defensive guard
        raise RuntimeError("failed to load source candidate after insert")
    return record


def upsert_source_candidate(
    connection: sqlite3.Connection,
    *,
    discovered_url: str,
    dedupe_key: str | None = None,
    root_url: str | None = None,
    source_name: str | None = None,
    source_type_candidate: str | None = None,
    access_mode_candidate: str | None = None,
    discovery_method: str | None = None,
    discovery_query: str | None = None,
    discovered_from_url: str | None = None,
    domain: str | None = None,
    title_hint: str | None = None,
    description_hint: str | None = None,
    country_hint: str | None = None,
    language_hint: str | None = None,
    remote_friendly_hint: bool | None = None,
    confidence_score: float | None = None,
    is_promotable: bool = False,
    promotion_reason: str | None = None,
    rejection_reason: str | None = None,
    duplicate_of_candidate_id: int | None = None,
    duplicate_of_source_id: int | None = None,
    duplicate_match_method: str | None = None,
    duplicate_match_score: float | None = None,
    discovery_session_id: str | None = None,
    review_status: str = "pending",
    review_notes: str | None = None,
    reviewed_at: str | None = None,
    llm_score: float | None = None,
    llm_reasoning: str | None = None,
    llm_site_type: str | None = None,
    llm_geographic_scope: str | None = None,
    llm_geographic_focus: str | None = None,
    llm_resource_focus: str | None = None,
    llm_assessed_at: str | None = None,
) -> tuple[SourceCandidateRecord, bool]:
    """Upsert a source candidate by dedupe key.

    Returns (record, created) where created is True if a new row was inserted.
    """
    if dedupe_key is None:
        dedupe_key = normalize_url_for_dedupe(discovered_url)
    if domain is None:
        domain = extract_domain(discovered_url)
    review_status = _normalize_review_status(review_status)

    existing = get_source_candidate_by_dedupe_key(connection, dedupe_key)
    if existing is not None:
        remote_int = None
        if remote_friendly_hint is not None:
            remote_int = 1 if remote_friendly_hint else 0
        if (
            duplicate_of_candidate_id is None
            and duplicate_of_source_id is None
            and duplicate_match_method is None
            and duplicate_match_score is None
        ):
            duplicate_match = detect_source_candidate_duplicate_match(
                connection,
                discovered_url=discovered_url,
                domain=domain,
                source_name=source_name,
                title_hint=title_hint,
                source_type_candidate=source_type_candidate,
                exclude_candidate_id=existing.id,
            )
            duplicate_of_candidate_id = duplicate_match.duplicate_of_candidate_id
            duplicate_of_source_id = duplicate_match.duplicate_of_source_id
            duplicate_match_method = duplicate_match.duplicate_match_method
            duplicate_match_score = duplicate_match.duplicate_match_score

        effective_review_status = existing.review_status or "pending"
        effective_review_notes = existing.review_notes
        effective_reviewed_at = existing.reviewed_at
        effective_is_promotable = bool(is_promotable)
        effective_promotion_reason = promotion_reason
        effective_rejection_reason = rejection_reason

        if effective_review_status == "accepted":
            effective_is_promotable = True
            effective_promotion_reason = existing.promotion_reason or promotion_reason
            effective_rejection_reason = None
        elif effective_review_status == "rejected":
            effective_is_promotable = False
            effective_promotion_reason = None
            effective_rejection_reason = existing.rejection_reason or rejection_reason

        connection.execute(
            """
            UPDATE source_candidates
            SET
                last_seen_at = CURRENT_TIMESTAMP,
                updated_at = CURRENT_TIMESTAMP,
                discovery_session_id = COALESCE(?, discovery_session_id),
                source_name = COALESCE(?, source_name),
                source_type_candidate = COALESCE(?, source_type_candidate),
                access_mode_candidate = COALESCE(?, access_mode_candidate),
                title_hint = COALESCE(?, title_hint),
                description_hint = COALESCE(?, description_hint),
                country_hint = COALESCE(?, country_hint),
                language_hint = COALESCE(?, language_hint),
                remote_friendly_hint = COALESCE(?, remote_friendly_hint),
                confidence_score = COALESCE(?, confidence_score),
                is_promotable = ?,
                promotion_reason = COALESCE(?, promotion_reason),
                rejection_reason = COALESCE(?, rejection_reason),
                duplicate_of_candidate_id = ?,
                duplicate_of_source_id = ?,
                duplicate_match_method = ?,
                duplicate_match_score = ?,
                review_status = ?,
                review_notes = ?,
                reviewed_at = ?,
                llm_score = COALESCE(?, llm_score),
                llm_reasoning = COALESCE(?, llm_reasoning),
                llm_site_type = COALESCE(?, llm_site_type),
                llm_geographic_scope = COALESCE(?, llm_geographic_scope),
                llm_geographic_focus = COALESCE(?, llm_geographic_focus),
                llm_resource_focus = COALESCE(?, llm_resource_focus),
                llm_assessed_at = COALESCE(?, llm_assessed_at)
            WHERE id = ?;
            """,
            (
                discovery_session_id,
                source_name,
                source_type_candidate,
                access_mode_candidate,
                title_hint,
                description_hint,
                country_hint,
                language_hint,
                remote_int,
                confidence_score,
                1 if effective_is_promotable else 0,
                effective_promotion_reason,
                effective_rejection_reason,
                duplicate_of_candidate_id,
                duplicate_of_source_id,
                duplicate_match_method,
                duplicate_match_score,
                effective_review_status,
                effective_review_notes,
                effective_reviewed_at,
                llm_score,
                llm_reasoning,
                llm_site_type,
                llm_geographic_scope,
                llm_geographic_focus,
                llm_resource_focus,
                llm_assessed_at,
                existing.id,
            ),
        )
        refreshed = get_source_candidate_by_id(connection, existing.id)
        if refreshed is None:  # pragma: no cover - defensive guard
            raise RuntimeError("failed to load source candidate after upsert update")
        return (refreshed, False)

    record = create_source_candidate(
        connection,
        discovered_url=discovered_url,
        dedupe_key=dedupe_key,
        root_url=root_url,
        source_name=source_name,
        source_type_candidate=source_type_candidate,
        access_mode_candidate=access_mode_candidate,
        discovery_method=discovery_method,
        discovery_query=discovery_query,
        discovered_from_url=discovered_from_url,
        domain=domain,
        title_hint=title_hint,
        description_hint=description_hint,
        country_hint=country_hint,
        language_hint=language_hint,
        remote_friendly_hint=remote_friendly_hint,
        confidence_score=confidence_score,
        is_promotable=is_promotable,
        promotion_reason=promotion_reason,
        rejection_reason=rejection_reason,
        duplicate_of_candidate_id=duplicate_of_candidate_id,
        duplicate_of_source_id=duplicate_of_source_id,
        duplicate_match_method=duplicate_match_method,
        duplicate_match_score=duplicate_match_score,
        discovery_session_id=discovery_session_id,
        review_status=review_status,
        review_notes=review_notes,
        reviewed_at=reviewed_at,
        llm_score=llm_score,
        llm_reasoning=llm_reasoning,
        llm_site_type=llm_site_type,
        llm_geographic_scope=llm_geographic_scope,
        llm_geographic_focus=llm_geographic_focus,
        llm_resource_focus=llm_resource_focus,
        llm_assessed_at=llm_assessed_at,
    )
    return (record, True)


def list_source_candidates(
    connection: sqlite3.Connection,
    *,
    source_type_candidate: str | None = None,
    promotable_only: bool = False,
    domain: str | None = None,
    min_confidence: float | None = None,
    min_llm_score: float | None = None,
    review_status: str | None = None,
    discovery_session_id: str | None = None,
    limit: int | None = None,
) -> tuple[SourceCandidateRecord, ...]:
    filters: list[str] = []
    parameters: list[object] = []

    if source_type_candidate is not None:
        filters.append("source_type_candidate = ?")
        parameters.append(source_type_candidate)

    if promotable_only:
        filters.append("is_promotable = 1")

    if domain is not None:
        filters.append("domain = ?")
        parameters.append(domain)

    if min_confidence is not None:
        filters.append("confidence_score >= ?")
        parameters.append(min_confidence)

    if min_llm_score is not None:
        filters.append("llm_score >= ?")
        parameters.append(min_llm_score)

    if review_status is not None:
        filters.append("review_status = ?")
        parameters.append(_normalize_review_status(review_status))

    if discovery_session_id is not None:
        filters.append("discovery_session_id = ?")
        parameters.append(discovery_session_id)

    where_clause = ""
    if filters:
        where_clause = "WHERE " + " AND ".join(filters)

    limit_clause = ""
    if limit is not None and limit > 0:
        limit_clause = f"LIMIT {int(limit)}"

    rows = connection.execute(
        f"""
        SELECT {SOURCE_CANDIDATE_SELECT}
        FROM source_candidates
        {where_clause}
        ORDER BY domain ASC, discovered_url ASC, id ASC
        {limit_clause};
        """,
        tuple(parameters),
    ).fetchall()
    return tuple(SourceCandidateRecord.from_row(row) for row in rows)


def mark_candidate_promoted(
    connection: sqlite3.Connection,
    candidate_id: int,
    promoted_source_id: int,
) -> SourceCandidateRecord:
    """Mark a candidate as promoted and link to the created source."""
    connection.execute(
        """
        UPDATE source_candidates
        SET promoted_source_id = ?, updated_at = CURRENT_TIMESTAMP
        WHERE id = ?;
        """,
        (promoted_source_id, candidate_id),
    )
    record = get_source_candidate_by_id(connection, candidate_id)
    if record is None:  # pragma: no cover - defensive guard
        raise RuntimeError("failed to load source candidate after promotion mark")
    return record


def update_source_candidate_review(
    connection: sqlite3.Connection,
    *,
    candidate_id: int,
    review_status: str,
    review_notes: str | None = None,
    reviewed_at: str | None = None,
) -> SourceCandidateRecord | None:
    existing = get_source_candidate_by_id(connection, candidate_id)
    if existing is None:
        return None

    normalized_status = _normalize_review_status(review_status)
    if normalized_status not in {"accepted", "rejected"}:
        raise ValueError("review_status must be 'accepted' or 'rejected'")

    effective_reviewed_at = reviewed_at or "CURRENT_TIMESTAMP"
    if effective_reviewed_at == "CURRENT_TIMESTAMP":
        reviewed_value = None
    else:
        reviewed_value = effective_reviewed_at

    promotion_reason = existing.promotion_reason
    rejection_reason = existing.rejection_reason
    is_promotable = existing.is_promotable

    if normalized_status == "accepted":
        is_promotable = True
        promotion_reason = review_notes or existing.promotion_reason or "accepted by manual review"
        rejection_reason = None
    else:
        is_promotable = False
        promotion_reason = None
        rejection_reason = review_notes or existing.rejection_reason or "rejected by manual review"

    if reviewed_value is None:
        connection.execute(
            """
            UPDATE source_candidates
            SET
                review_status = ?,
                review_notes = ?,
                reviewed_at = CURRENT_TIMESTAMP,
                is_promotable = ?,
                promotion_reason = ?,
                rejection_reason = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
            """,
            (
                normalized_status,
                review_notes,
                1 if is_promotable else 0,
                promotion_reason,
                rejection_reason,
                candidate_id,
            ),
        )
    else:
        connection.execute(
            """
            UPDATE source_candidates
            SET
                review_status = ?,
                review_notes = ?,
                reviewed_at = ?,
                is_promotable = ?,
                promotion_reason = ?,
                rejection_reason = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
            """,
            (
                normalized_status,
                review_notes,
                reviewed_value,
                1 if is_promotable else 0,
                promotion_reason,
                rejection_reason,
                candidate_id,
            ),
        )

    return get_source_candidate_by_id(connection, candidate_id)
