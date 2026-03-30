from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from ._common import fetch_optional_single


COMPANY_INTELLIGENCE_COLUMNS = (
    "id",
    "company_id",
    "summary_short",
    "summary_long",
    "products_or_services",
    "technical_signals",
    "ai_signals",
    "data_signals",
    "software_signals",
    "hiring_signals",
    "local_presence_details",
    "why_relevant_for_user",
    "investigation_status",
    "investigation_confidence",
)

COMPANY_INTELLIGENCE_SELECT = ", ".join(COMPANY_INTELLIGENCE_COLUMNS)


@dataclass(frozen=True, slots=True)
class CompanyIntelligenceRecord:
    id: int
    company_id: int
    summary_short: str | None
    summary_long: str | None
    products_or_services: str | None
    technical_signals: str | None
    ai_signals: str | None
    data_signals: str | None
    software_signals: str | None
    hiring_signals: str | None
    local_presence_details: str | None
    why_relevant_for_user: str | None
    investigation_status: str
    investigation_confidence: float | None

    @classmethod
    def from_row(cls, row: tuple[object, ...]) -> "CompanyIntelligenceRecord":
        return cls(
            id=row[0],
            company_id=row[1],
            summary_short=row[2],
            summary_long=row[3],
            products_or_services=row[4],
            technical_signals=row[5],
            ai_signals=row[6],
            data_signals=row[7],
            software_signals=row[8],
            hiring_signals=row[9],
            local_presence_details=row[10],
            why_relevant_for_user=row[11],
            investigation_status=row[12],
            investigation_confidence=row[13],
        )


def get_company_intelligence_by_id(
    connection: sqlite3.Connection,
    company_intelligence_id: int,
) -> CompanyIntelligenceRecord | None:
    return fetch_optional_single(
        connection,
        (
            f"SELECT {COMPANY_INTELLIGENCE_SELECT} FROM company_intelligence "
            "WHERE id = ?;"
        ),
        (company_intelligence_id,),
        CompanyIntelligenceRecord.from_row,
        entity_name="company intelligence",
        lookup_description=f"id={company_intelligence_id}",
    )


def get_company_intelligence_by_company_id(
    connection: sqlite3.Connection,
    company_id: int,
) -> CompanyIntelligenceRecord | None:
    return fetch_optional_single(
        connection,
        (
            f"SELECT {COMPANY_INTELLIGENCE_SELECT} FROM company_intelligence "
            "WHERE company_id = ?;"
        ),
        (company_id,),
        CompanyIntelligenceRecord.from_row,
        entity_name="company intelligence",
        lookup_description=f"company_id={company_id}",
    )


def create_company_intelligence(
    connection: sqlite3.Connection,
    *,
    company_id: int,
    summary_short: str | None = None,
    summary_long: str | None = None,
    products_or_services: str | None = None,
    technical_signals: str | None = None,
    ai_signals: str | None = None,
    data_signals: str | None = None,
    software_signals: str | None = None,
    hiring_signals: str | None = None,
    local_presence_details: str | None = None,
    why_relevant_for_user: str | None = None,
    investigation_status: str = "pending",
    investigation_confidence: float | None = None,
) -> CompanyIntelligenceRecord:
    cursor = connection.execute(
        """
        INSERT INTO company_intelligence (
            company_id,
            summary_short,
            summary_long,
            products_or_services,
            technical_signals,
            ai_signals,
            data_signals,
            software_signals,
            hiring_signals,
            local_presence_details,
            why_relevant_for_user,
            investigation_status,
            investigation_confidence
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        (
            company_id,
            summary_short,
            summary_long,
            products_or_services,
            technical_signals,
            ai_signals,
            data_signals,
            software_signals,
            hiring_signals,
            local_presence_details,
            why_relevant_for_user,
            investigation_status,
            investigation_confidence,
        ),
    )
    company_intelligence = get_company_intelligence_by_id(
        connection, cursor.lastrowid
    )
    if company_intelligence is None:  # pragma: no cover - defensive guard
        raise RuntimeError("failed to load company intelligence after insert")
    return company_intelligence


def upsert_company_intelligence(
    connection: sqlite3.Connection,
    *,
    company_id: int,
    summary_short: str | None = None,
    summary_long: str | None = None,
    products_or_services: str | None = None,
    technical_signals: str | None = None,
    ai_signals: str | None = None,
    data_signals: str | None = None,
    software_signals: str | None = None,
    hiring_signals: str | None = None,
    local_presence_details: str | None = None,
    why_relevant_for_user: str | None = None,
    investigation_status: str = "pending",
    investigation_confidence: float | None = None,
) -> CompanyIntelligenceRecord:
    existing = get_company_intelligence_by_company_id(connection, company_id)
    if existing is None:
        return create_company_intelligence(
            connection,
            company_id=company_id,
            summary_short=summary_short,
            summary_long=summary_long,
            products_or_services=products_or_services,
            technical_signals=technical_signals,
            ai_signals=ai_signals,
            data_signals=data_signals,
            software_signals=software_signals,
            hiring_signals=hiring_signals,
            local_presence_details=local_presence_details,
            why_relevant_for_user=why_relevant_for_user,
            investigation_status=investigation_status,
            investigation_confidence=investigation_confidence,
        )

    connection.execute(
        """
        UPDATE company_intelligence
        SET
            summary_short = ?,
            summary_long = ?,
            products_or_services = ?,
            technical_signals = ?,
            ai_signals = ?,
            data_signals = ?,
            software_signals = ?,
            hiring_signals = ?,
            local_presence_details = ?,
            why_relevant_for_user = ?,
            investigation_status = ?,
            investigation_confidence = ?
        WHERE id = ?;
        """,
        (
            summary_short,
            summary_long,
            products_or_services,
            technical_signals,
            ai_signals,
            data_signals,
            software_signals,
            hiring_signals,
            local_presence_details,
            why_relevant_for_user,
            investigation_status,
            investigation_confidence,
            existing.id,
        ),
    )
    refreshed = get_company_intelligence_by_id(connection, existing.id)
    if refreshed is None:  # pragma: no cover - defensive guard
        raise RuntimeError("failed to load company intelligence after upsert")
    return refreshed
