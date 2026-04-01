import sqlite3
from typing import Any, List, Optional
from .applications import ApplicationRecord, APPLICATION_SELECT
from dataclasses import asdict

def list_applications(
    connection: sqlite3.Connection,
    *,
    status: Optional[str] = None,
    company_id: Optional[int] = None,
    opening_id: Optional[int] = None,
    limit: Optional[int] = None,
) -> List[dict]:
    query = f"SELECT {APPLICATION_SELECT} FROM applications"
    filters = []
    params = []
    if status is not None:
        filters.append("status = ?")
        params.append(status)
    if company_id is not None:
        filters.append("company_id = ?")
        params.append(company_id)
    if opening_id is not None:
        filters.append("job_opening_id = ?")
        params.append(opening_id)
    if filters:
        query += " WHERE " + " AND ".join(filters)
    query += " ORDER BY id"
    if limit is not None:
        query += " LIMIT ?"
        params.append(limit)
    rows = connection.execute(query, params).fetchall()
    return [asdict(ApplicationRecord.from_row(row)) for row in rows]


def inspect_application(
    connection: sqlite3.Connection,
    application_id: int,
) -> Optional[dict]:
    from .applications import get_application_by_id
    app = get_application_by_id(connection, application_id)
    if app is None:
        return None
    return asdict(app)


def update_application_partial(
    connection: sqlite3.Connection,
    *,
    application_id: int,
    status: Optional[str] = None,
    application_date: Optional[str] = None,
    channel: Optional[str] = None,
    notes: Optional[str] = None,
) -> Optional[dict]:
    from .applications import get_application_by_id
    app = get_application_by_id(connection, application_id)
    if app is None:
        return None
    # Only update provided fields, keep others unchanged
    updated = asdict(app).copy()
    if status is not None:
        updated['status'] = status
    if application_date is not None:
        updated['applied_at'] = application_date
    if channel is not None:
        updated['application_type'] = channel
    if notes is not None:
        updated['notes'] = notes
    from .applications import update_application
    update_application(
        connection,
        application_id=application_id,
        company_id=updated['company_id'],
        application_type=updated['application_type'],
        job_opening_id=updated['job_opening_id'],
        application_target_id=updated['application_target_id'],
        applied_at=updated['applied_at'],
        cv_version=updated['cv_version'],
        message_version=updated['message_version'],
        contact_used=updated['contact_used'],
        status=updated['status'],
        next_followup_at=updated['next_followup_at'],
        result=updated['result'],
        evidence_path=updated['evidence_path'],
        notes=updated['notes'],
    )
    connection.commit()
    return inspect_application(connection, application_id)
