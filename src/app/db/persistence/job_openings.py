from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from ._common import fetch_optional_single


JOB_OPENING_COLUMNS = (
    "id",
    "company_id",
    "source_id",
    "raw_title",
    "normalized_title",
    "raw_location",
    "normalized_location",
    "remote_type",
    "contract_type",
    "salary_raw",
    "salary_min",
    "salary_max",
    "posting_url",
    "canonical_url",
    "published_at",
    "last_seen_at",
    "description_text",
    "description_source",
    "relevance_score",
    "seniority_hint",
    "relevance_reasons",
    "rejection_reasons",
    "status",
    "created_at",
    "updated_at",
)

JOB_OPENING_SELECT = ", ".join(JOB_OPENING_COLUMNS)


@dataclass(frozen=True, slots=True)
class JobOpeningRecord:
    id: int
    company_id: int
    source_id: int | None
    raw_title: str
    normalized_title: str | None
    raw_location: str | None
    normalized_location: str | None
    remote_type: str | None
    contract_type: str | None
    salary_raw: str | None
    salary_min: float | None
    salary_max: float | None
    posting_url: str | None
    canonical_url: str | None
    published_at: str | None
    last_seen_at: str | None
    description_text: str | None
    description_source: str | None
    relevance_score: float | None
    seniority_hint: str | None
    relevance_reasons: str | None
    rejection_reasons: str | None
    status: str
    created_at: str
    updated_at: str

    @classmethod
    def from_row(cls, row: tuple[object, ...]) -> "JobOpeningRecord":
        return cls(
            id=row[0],
            company_id=row[1],
            source_id=row[2],
            raw_title=row[3],
            normalized_title=row[4],
            raw_location=row[5],
            normalized_location=row[6],
            remote_type=row[7],
            contract_type=row[8],
            salary_raw=row[9],
            salary_min=row[10],
            salary_max=row[11],
            posting_url=row[12],
            canonical_url=row[13],
            published_at=row[14],
            last_seen_at=row[15],
            description_text=row[16],
            description_source=row[17],
            relevance_score=row[18],
            seniority_hint=row[19],
            relevance_reasons=row[20],
            rejection_reasons=row[21],
            status=row[22],
            created_at=row[23],
            updated_at=row[24],
        )


def _build_lookup(
    company_id: int,
    *,
    canonical_url: str | None,
    posting_url: str | None,
) -> tuple[str, tuple[object, ...], str]:
    if canonical_url:
        return (
            "company_id = ? AND canonical_url = ?",
            (company_id, canonical_url),
            f"company_id={company_id}, canonical_url={canonical_url!r}",
        )

    if posting_url:
        return (
            "company_id = ? AND posting_url = ?",
            (company_id, posting_url),
            f"company_id={company_id}, posting_url={posting_url!r}",
        )

    raise ValueError("job opening lookup requires canonical_url or posting_url")


def get_job_opening_by_id(
    connection: sqlite3.Connection,
    job_opening_id: int,
) -> JobOpeningRecord | None:
    return fetch_optional_single(
        connection,
        f"SELECT {JOB_OPENING_SELECT} FROM job_openings WHERE id = ?;",
        (job_opening_id,),
        JobOpeningRecord.from_row,
        entity_name="job opening",
        lookup_description=f"id={job_opening_id}",
    )


def get_job_opening_by_company_and_url(
    connection: sqlite3.Connection,
    *,
    company_id: int,
    canonical_url: str | None = None,
    posting_url: str | None = None,
) -> JobOpeningRecord | None:
    where_clause, parameters, lookup_description = _build_lookup(
        company_id,
        canonical_url=canonical_url,
        posting_url=posting_url,
    )
    return fetch_optional_single(
        connection,
        f"SELECT {JOB_OPENING_SELECT} FROM job_openings WHERE {where_clause};",
        parameters,
        JobOpeningRecord.from_row,
        entity_name="job opening",
        lookup_description=lookup_description,
    )


def create_job_opening(
    connection: sqlite3.Connection,
    *,
    company_id: int,
    source_id: int | None = None,
    raw_title: str,
    normalized_title: str | None = None,
    raw_location: str | None = None,
    normalized_location: str | None = None,
    remote_type: str | None = None,
    contract_type: str | None = None,
    salary_raw: str | None = None,
    salary_min: float | None = None,
    salary_max: float | None = None,
    posting_url: str | None = None,
    canonical_url: str | None = None,
    published_at: str | None = None,
    last_seen_at: str | None = None,
    description_text: str | None = None,
    description_source: str | None = None,
    relevance_score: float | None = None,
    seniority_hint: str | None = None,
    relevance_reasons: str | None = None,
    rejection_reasons: str | None = None,
    status: str = "discovered",
) -> JobOpeningRecord:
    cursor = connection.execute(
        """
        INSERT INTO job_openings (
            company_id,
            source_id,
            raw_title,
            normalized_title,
            raw_location,
            normalized_location,
            remote_type,
            contract_type,
            salary_raw,
            salary_min,
            salary_max,
            posting_url,
            canonical_url,
            published_at,
            last_seen_at,
            description_text,
            description_source,
            relevance_score,
            seniority_hint,
            relevance_reasons,
            rejection_reasons,
            status
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        (
            company_id,
            source_id,
            raw_title,
            normalized_title,
            raw_location,
            normalized_location,
            remote_type,
            contract_type,
            salary_raw,
            salary_min,
            salary_max,
            posting_url,
            canonical_url,
            published_at,
            last_seen_at,
            description_text,
            description_source,
            relevance_score,
            seniority_hint,
            relevance_reasons,
            rejection_reasons,
            status,
        ),
    )
    job_opening = get_job_opening_by_id(connection, cursor.lastrowid)
    if job_opening is None:  # pragma: no cover - defensive guard
        raise RuntimeError("failed to load job opening after insert")
    return job_opening


def upsert_job_opening(
    connection: sqlite3.Connection,
    *,
    company_id: int,
    source_id: int | None = None,
    raw_title: str,
    normalized_title: str | None = None,
    raw_location: str | None = None,
    normalized_location: str | None = None,
    remote_type: str | None = None,
    contract_type: str | None = None,
    salary_raw: str | None = None,
    salary_min: float | None = None,
    salary_max: float | None = None,
    posting_url: str | None = None,
    canonical_url: str | None = None,
    published_at: str | None = None,
    last_seen_at: str | None = None,
    description_text: str | None = None,
    description_source: str | None = None,
    relevance_score: float | None = None,
    seniority_hint: str | None = None,
    relevance_reasons: str | None = None,
    rejection_reasons: str | None = None,
    status: str = "discovered",
) -> JobOpeningRecord:
    existing = get_job_opening_by_company_and_url(
        connection,
        company_id=company_id,
        canonical_url=canonical_url,
        posting_url=posting_url,
    )
    if existing is None:
        return create_job_opening(
            connection,
            company_id=company_id,
            source_id=source_id,
            raw_title=raw_title,
            normalized_title=normalized_title,
            raw_location=raw_location,
            normalized_location=normalized_location,
            remote_type=remote_type,
            contract_type=contract_type,
            salary_raw=salary_raw,
            salary_min=salary_min,
            salary_max=salary_max,
            posting_url=posting_url,
            canonical_url=canonical_url,
            published_at=published_at,
            last_seen_at=last_seen_at,
            description_text=description_text,
            description_source=description_source,
            relevance_score=relevance_score,
            seniority_hint=seniority_hint,
            relevance_reasons=relevance_reasons,
            rejection_reasons=rejection_reasons,
            status=status,
        )

    connection.execute(
        """
        UPDATE job_openings
        SET
            source_id = ?,
            raw_title = ?,
            normalized_title = ?,
            raw_location = ?,
            normalized_location = ?,
            remote_type = ?,
            contract_type = ?,
            salary_raw = ?,
            salary_min = ?,
            salary_max = ?,
            posting_url = ?,
            canonical_url = ?,
            published_at = ?,
            last_seen_at = ?,
            description_text = ?,
            description_source = ?,
            relevance_score = ?,
            seniority_hint = ?,
            relevance_reasons = ?,
            rejection_reasons = ?,
            status = ?
        WHERE id = ?;
        """,
        (
            source_id,
            raw_title,
            normalized_title,
            raw_location,
            normalized_location,
            remote_type,
            contract_type,
            salary_raw,
            salary_min,
            salary_max,
            posting_url,
            canonical_url,
            published_at,
            last_seen_at,
            description_text,
            description_source,
            relevance_score,
            seniority_hint,
            relevance_reasons,
            rejection_reasons,
            status,
            existing.id,
        ),
    )
    refreshed = get_job_opening_by_id(connection, existing.id)
    if refreshed is None:  # pragma: no cover - defensive guard
        raise RuntimeError("failed to load job opening after upsert")
    return refreshed


def update_job_opening_scores(
    connection: sqlite3.Connection,
    job_opening_id: int,
    *,
    relevance_score: float | None,
    seniority_hint: str | None,
    relevance_reasons: str | None,
    rejection_reasons: str | None,
) -> JobOpeningRecord:
    connection.execute(
        """
        UPDATE job_openings
        SET
            relevance_score = ?,
            seniority_hint = ?,
            relevance_reasons = ?,
            rejection_reasons = ?
        WHERE id = ?;
        """,
        (
            relevance_score,
            seniority_hint,
            relevance_reasons,
            rejection_reasons,
            job_opening_id,
        ),
    )
    refreshed = get_job_opening_by_id(connection, job_opening_id)
    if refreshed is None:  # pragma: no cover - defensive guard
        raise RuntimeError("failed to load job opening after score update")
    return refreshed
