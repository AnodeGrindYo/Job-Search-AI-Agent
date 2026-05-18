from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from ._common import fetch_optional_single


APPLICATION_TARGET_COLUMNS = (
    "id",
    "company_id",
    "job_opening_id",
    "apply_type",
    "apply_url",
    "contact_email",
    "contact_name",
    "confidence_score",
    "recommended_action",
    "api_contract_json",
    "discovered_at",
    "validated_at",
)

APPLICATION_TARGET_SELECT = ", ".join(APPLICATION_TARGET_COLUMNS)


@dataclass(frozen=True, slots=True)
class ApplicationTargetRecord:
    id: int
    company_id: int
    job_opening_id: int | None
    apply_type: str
    apply_url: str | None
    contact_email: str | None
    contact_name: str | None
    confidence_score: float | None
    recommended_action: str | None
    api_contract_json: str | None
    discovered_at: str
    validated_at: str | None

    @classmethod
    def from_row(cls, row: tuple[object, ...]) -> "ApplicationTargetRecord":
        return cls(
            id=row[0],
            company_id=row[1],
            job_opening_id=row[2],
            apply_type=row[3],
            apply_url=row[4],
            contact_email=row[5],
            contact_name=row[6],
            confidence_score=row[7],
            recommended_action=row[8],
            api_contract_json=row[9],
            discovered_at=row[10],
            validated_at=row[11],
        )


def _build_lookup(
    company_id: int,
    *,
    apply_type: str,
    job_opening_id: int | None,
    apply_url: str | None,
    contact_email: str | None,
) -> tuple[str, tuple[object, ...], str]:

    # CONTRAT STRICT : il faut au moins apply_url ou contact_email
    if apply_url is None and contact_email is None:
        raise ValueError("apply_url or contact_email required for application_target lookup/upsert")

    where_parts = ["company_id = ?"]
    parameters: list[object] = [company_id]
    lookup_parts = [f"company_id={company_id}"]

    if job_opening_id is None:
        where_parts.append("job_opening_id IS NULL")
        lookup_parts.append("job_opening_id=None")
    else:
        where_parts.append("job_opening_id = ?")
        parameters.append(job_opening_id)
        lookup_parts.append(f"job_opening_id={job_opening_id}")

    where_parts.append("apply_type = ?")
    parameters.append(apply_type)
    lookup_parts.append(f"apply_type={apply_type!r}")

    if apply_url is not None:
        where_parts.append("apply_url = ?")
        parameters.append(apply_url)
        lookup_parts.append(f"apply_url={apply_url!r}")
    elif contact_email is not None:
        where_parts.append("contact_email = ?")
        parameters.append(contact_email)
        lookup_parts.append(f"contact_email={contact_email!r}")

    return " AND ".join(where_parts), tuple(parameters), ", ".join(lookup_parts)


def get_application_target_by_id(
    connection: sqlite3.Connection,
    application_target_id: int,
) -> ApplicationTargetRecord | None:
    return fetch_optional_single(
        connection,
        (
            f"SELECT {APPLICATION_TARGET_SELECT} FROM application_targets "
            "WHERE id = ?;"
        ),
        (application_target_id,),
        ApplicationTargetRecord.from_row,
        entity_name="application target",
        lookup_description=f"id={application_target_id}",
    )


def get_application_target_by_lookup_key(
    connection: sqlite3.Connection,
    *,
    company_id: int,
    apply_type: str,
    job_opening_id: int | None = None,
    apply_url: str | None = None,
    contact_email: str | None = None,
) -> ApplicationTargetRecord | None:
    where_clause, parameters, lookup_description = _build_lookup(
        company_id,
        apply_type=apply_type,
        job_opening_id=job_opening_id,
        apply_url=apply_url,
        contact_email=contact_email,
    )
    return fetch_optional_single(
        connection,
        (
            f"SELECT {APPLICATION_TARGET_SELECT} FROM application_targets "
            f"WHERE {where_clause};"
        ),
        parameters,
        ApplicationTargetRecord.from_row,
        entity_name="application target",
        lookup_description=lookup_description,
    )


def create_application_target(
    connection: sqlite3.Connection,
    *,
    company_id: int,
    apply_type: str,
    job_opening_id: int | None = None,
    apply_url: str | None = None,
    contact_email: str | None = None,
    contact_name: str | None = None,
    confidence_score: float | None = None,
    recommended_action: str | None = None,
    api_contract_json: str | None = None,
    discovered_at: str | None = None,
    validated_at: str | None = None,
) -> ApplicationTargetRecord:
    cursor = connection.execute(
        """
        INSERT INTO application_targets (
            company_id,
            job_opening_id,
            apply_type,
            apply_url,
            contact_email,
            contact_name,
            confidence_score,
            recommended_action,
            api_contract_json,
            discovered_at,
            validated_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, COALESCE(?, CURRENT_TIMESTAMP), ?);
        """,
        (
            company_id,
            job_opening_id,
            apply_type,
            apply_url,
            contact_email,
            contact_name,
            confidence_score,
            recommended_action,
            api_contract_json,
            discovered_at,
            validated_at,
        ),
    )
    application_target = get_application_target_by_id(connection, cursor.lastrowid)
    if application_target is None:  # pragma: no cover - defensive guard
        raise RuntimeError("failed to load application target after insert")
    return application_target


def upsert_application_target(
    connection: sqlite3.Connection,
    *,
    company_id: int,
    apply_type: str,
    job_opening_id: int | None = None,
    apply_url: str | None = None,
    contact_email: str | None = None,
    contact_name: str | None = None,
    confidence_score: float | None = None,
    recommended_action: str | None = None,
    api_contract_json: str | None = None,
    discovered_at: str | None = None,
    validated_at: str | None = None,
) -> ApplicationTargetRecord:
    existing = get_application_target_by_lookup_key(
        connection,
        company_id=company_id,
        apply_type=apply_type,
        job_opening_id=job_opening_id,
        apply_url=apply_url,
        contact_email=contact_email,
    )
    if existing is None:
        return create_application_target(
            connection,
            company_id=company_id,
            apply_type=apply_type,
            job_opening_id=job_opening_id,
            apply_url=apply_url,
            contact_email=contact_email,
            contact_name=contact_name,
            confidence_score=confidence_score,
            recommended_action=recommended_action,
            api_contract_json=api_contract_json,
            discovered_at=discovered_at,
            validated_at=validated_at,
        )

    connection.execute(
        """
        UPDATE application_targets
        SET
            apply_url = ?,
            contact_email = ?,
            contact_name = ?,
            confidence_score = ?,
            recommended_action = ?,
            api_contract_json = ?,
            discovered_at = COALESCE(?, discovered_at),
            validated_at = ?
        WHERE id = ?;
        """,
        (
            apply_url,
            contact_email,
            contact_name,
            confidence_score,
            recommended_action,
            api_contract_json,
            discovered_at,
            validated_at,
            existing.id,
        ),
    )
    refreshed = get_application_target_by_id(connection, existing.id)
    if refreshed is None:  # pragma: no cover - defensive guard
        raise RuntimeError("failed to load application target after upsert")
    return refreshed
