from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from ._common import as_sqlite_bool, fetch_optional_single


COMPANY_COLUMNS = (
    "id",
    "name",
    "canonical_name",
    "domain",
    "siret_or_identifier",
    "company_type",
    "sector",
    "size_band",
    "headquarters_city",
    "has_toulouse_presence",
    "toulouse_relevance_score",
    "careers_url",
    "ats_type",
    "spontaneous_application_possible",
    "spontaneous_application_url",
    "spontaneous_application_email",
    "best_positioning_angle",
    "secondary_positioning_angle",
    "fit_score",
    "priority_score",
    "last_investigated_at",
    "next_refresh_at",
    "notes",
    "inclusion_reason",
    "created_at",
    "updated_at",
)

COMPANY_SELECT = ", ".join(COMPANY_COLUMNS)


@dataclass(frozen=True, slots=True)
class CompanyRecord:
    id: int
    name: str
    canonical_name: str
    domain: str | None
    siret_or_identifier: str | None
    company_type: str | None
    sector: str | None
    size_band: str | None
    headquarters_city: str | None
    has_toulouse_presence: bool
    toulouse_relevance_score: float | None
    careers_url: str | None
    ats_type: str | None
    spontaneous_application_possible: bool
    spontaneous_application_url: str | None
    spontaneous_application_email: str | None
    best_positioning_angle: str | None
    secondary_positioning_angle: str | None
    fit_score: float | None
    priority_score: float | None
    last_investigated_at: str | None
    next_refresh_at: str | None
    notes: str | None
    inclusion_reason: str | None
    created_at: str
    updated_at: str

    @classmethod
    def from_row(cls, row: tuple[object, ...]) -> "CompanyRecord":
        return cls(
            id=row[0],
            name=row[1],
            canonical_name=row[2],
            domain=row[3],
            siret_or_identifier=row[4],
            company_type=row[5],
            sector=row[6],
            size_band=row[7],
            headquarters_city=row[8],
            has_toulouse_presence=bool(row[9]),
            toulouse_relevance_score=row[10],
            careers_url=row[11],
            ats_type=row[12],
            spontaneous_application_possible=bool(row[13]),
            spontaneous_application_url=row[14],
            spontaneous_application_email=row[15],
            best_positioning_angle=row[16],
            secondary_positioning_angle=row[17],
            fit_score=row[18],
            priority_score=row[19],
            last_investigated_at=row[20],
            next_refresh_at=row[21],
            notes=row[22],
            inclusion_reason=row[23],
            created_at=row[24],
            updated_at=row[25],
        )


def get_company_by_id(
    connection: sqlite3.Connection,
    company_id: int,
) -> CompanyRecord | None:
    return fetch_optional_single(
        connection,
        f"SELECT {COMPANY_SELECT} FROM companies WHERE id = ?;",
        (company_id,),
        CompanyRecord.from_row,
        entity_name="company",
        lookup_description=f"id={company_id}",
    )


def get_company_by_canonical_name(
    connection: sqlite3.Connection,
    canonical_name: str,
) -> CompanyRecord | None:
    return fetch_optional_single(
        connection,
        f"SELECT {COMPANY_SELECT} FROM companies WHERE canonical_name = ?;",
        (canonical_name,),
        CompanyRecord.from_row,
        entity_name="company",
        lookup_description=f"canonical_name={canonical_name!r}",
    )


def create_company(
    connection: sqlite3.Connection,
    *,
    name: str,
    canonical_name: str,
    domain: str | None = None,
    siret_or_identifier: str | None = None,
    company_type: str | None = None,
    sector: str | None = None,
    size_band: str | None = None,
    headquarters_city: str | None = None,
    has_toulouse_presence: bool = False,
    toulouse_relevance_score: float | None = None,
    careers_url: str | None = None,
    ats_type: str | None = None,
    spontaneous_application_possible: bool = False,
    spontaneous_application_url: str | None = None,
    spontaneous_application_email: str | None = None,
    best_positioning_angle: str | None = None,
    secondary_positioning_angle: str | None = None,
    fit_score: float | None = None,
    priority_score: float | None = None,
    last_investigated_at: str | None = None,
    next_refresh_at: str | None = None,
    notes: str | None = None,
    inclusion_reason: str | None = None,
) -> CompanyRecord:
    cursor = connection.execute(
        """
        INSERT INTO companies (
            name,
            canonical_name,
            domain,
            siret_or_identifier,
            company_type,
            sector,
            size_band,
            headquarters_city,
            has_toulouse_presence,
            toulouse_relevance_score,
            careers_url,
            ats_type,
            spontaneous_application_possible,
            spontaneous_application_url,
            spontaneous_application_email,
            best_positioning_angle,
            secondary_positioning_angle,
            fit_score,
            priority_score,
            last_investigated_at,
            next_refresh_at,
            notes,
            inclusion_reason
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        (
            name,
            canonical_name,
            domain,
            siret_or_identifier,
            company_type,
            sector,
            size_band,
            headquarters_city,
            as_sqlite_bool(has_toulouse_presence),
            toulouse_relevance_score,
            careers_url,
            ats_type,
            as_sqlite_bool(spontaneous_application_possible),
            spontaneous_application_url,
            spontaneous_application_email,
            best_positioning_angle,
            secondary_positioning_angle,
            fit_score,
            priority_score,
            last_investigated_at,
            next_refresh_at,
            notes,
            inclusion_reason,
        ),
    )
    company = get_company_by_id(connection, cursor.lastrowid)
    if company is None:  # pragma: no cover - defensive guard
        raise RuntimeError("failed to load company after insert")
    return company


def upsert_company(
    connection: sqlite3.Connection,
    *,
    name: str,
    canonical_name: str,
    domain: str | None = None,
    siret_or_identifier: str | None = None,
    company_type: str | None = None,
    sector: str | None = None,
    size_band: str | None = None,
    headquarters_city: str | None = None,
    has_toulouse_presence: bool = False,
    toulouse_relevance_score: float | None = None,
    careers_url: str | None = None,
    ats_type: str | None = None,
    spontaneous_application_possible: bool = False,
    spontaneous_application_url: str | None = None,
    spontaneous_application_email: str | None = None,
    best_positioning_angle: str | None = None,
    secondary_positioning_angle: str | None = None,
    fit_score: float | None = None,
    priority_score: float | None = None,
    last_investigated_at: str | None = None,
    next_refresh_at: str | None = None,
    notes: str | None = None,
    inclusion_reason: str | None = None,
) -> CompanyRecord:
    connection.execute(
        """
        INSERT INTO companies (
            name,
            canonical_name,
            domain,
            siret_or_identifier,
            company_type,
            sector,
            size_band,
            headquarters_city,
            has_toulouse_presence,
            toulouse_relevance_score,
            careers_url,
            ats_type,
            spontaneous_application_possible,
            spontaneous_application_url,
            spontaneous_application_email,
            best_positioning_angle,
            secondary_positioning_angle,
            fit_score,
            priority_score,
            last_investigated_at,
            next_refresh_at,
            notes,
            inclusion_reason
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(canonical_name) DO UPDATE SET
            name = excluded.name,
            domain = excluded.domain,
            siret_or_identifier = excluded.siret_or_identifier,
            company_type = excluded.company_type,
            sector = excluded.sector,
            size_band = excluded.size_band,
            headquarters_city = excluded.headquarters_city,
            has_toulouse_presence = excluded.has_toulouse_presence,
            toulouse_relevance_score = excluded.toulouse_relevance_score,
            careers_url = excluded.careers_url,
            ats_type = excluded.ats_type,
            spontaneous_application_possible = excluded.spontaneous_application_possible,
            spontaneous_application_url = excluded.spontaneous_application_url,
            spontaneous_application_email = excluded.spontaneous_application_email,
            best_positioning_angle = excluded.best_positioning_angle,
            secondary_positioning_angle = excluded.secondary_positioning_angle,
            fit_score = excluded.fit_score,
            priority_score = excluded.priority_score,
            last_investigated_at = excluded.last_investigated_at,
            next_refresh_at = excluded.next_refresh_at,
            notes = excluded.notes,
            inclusion_reason = excluded.inclusion_reason,
            updated_at = CURRENT_TIMESTAMP;
        """,
        (
            name,
            canonical_name,
            domain,
            siret_or_identifier,
            company_type,
            sector,
            size_band,
            headquarters_city,
            as_sqlite_bool(has_toulouse_presence),
            toulouse_relevance_score,
            careers_url,
            ats_type,
            as_sqlite_bool(spontaneous_application_possible),
            spontaneous_application_url,
            spontaneous_application_email,
            best_positioning_angle,
            secondary_positioning_angle,
            fit_score,
            priority_score,
            last_investigated_at,
            next_refresh_at,
            notes,
            inclusion_reason,
        ),
    )
    company = get_company_by_canonical_name(connection, canonical_name)
    if company is None:  # pragma: no cover - defensive guard
        raise RuntimeError("failed to load company after upsert")
    return company


def update_company_partial(
    connection: sqlite3.Connection,
    *,
    company_id: int,
    updates: dict[str, object],
) -> CompanyRecord | None:
    company = get_company_by_id(connection, company_id)
    if company is None:
        return None
    if not updates:
        return company

    assignments: list[str] = []
    parameters: list[object] = []

    for field_name, value in updates.items():
        assignments.append(f"{field_name} = ?")
        if field_name in {
            "has_toulouse_presence",
            "spontaneous_application_possible",
        }:
            parameters.append(as_sqlite_bool(bool(value)))
        else:
            parameters.append(value)

    assignments.append("updated_at = CURRENT_TIMESTAMP")
    parameters.append(company_id)

    connection.execute(
        f"""
        UPDATE companies
        SET {", ".join(assignments)}
        WHERE id = ?;
        """,
        parameters,
    )
    connection.commit()

    refreshed = get_company_by_id(connection, company_id)
    if refreshed is None:  # pragma: no cover - defensive guard
        raise RuntimeError("failed to load company after partial update")
    return refreshed
