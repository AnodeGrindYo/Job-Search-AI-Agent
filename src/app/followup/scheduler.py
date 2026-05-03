"""Follow-up scheduler — EVO-0027-B.

Identifies applications that are due for an automatic follow-up relance.
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass

MAX_FOLLOWUPS = 2

# Delay in days before each follow-up attempt.
# Index 0 → first follow-up (J+7), index 1 → second follow-up (J+14).
FOLLOWUP_INTERVALS_DAYS: list[int] = [7, 14]


@dataclass(frozen=True, slots=True)
class FollowupCandidate:
    application_id: int
    company_id: int
    followup_count: int
    next_followup_at: str


def list_applications_due_for_followup(
    connection: sqlite3.Connection,
    now: str,
) -> tuple[FollowupCandidate, ...]:
    """Return applications that are due for a follow-up as of *now*.

    Eligible applications must:
    - have status 'sent' or 'awaiting_response'
    - have followup_count < MAX_FOLLOWUPS
    - have next_followup_at set and <= now

    Results are ordered by next_followup_at ASC (oldest first).
    """
    rows = connection.execute(
        """
        SELECT id, company_id, followup_count, next_followup_at
        FROM applications
        WHERE status IN ('sent', 'awaiting_response')
          AND followup_count < ?
          AND next_followup_at IS NOT NULL
          AND next_followup_at <= ?
        ORDER BY next_followup_at ASC;
        """,
        (MAX_FOLLOWUPS, now),
    ).fetchall()
    return tuple(
        FollowupCandidate(
            application_id=int(row[0]),
            company_id=int(row[1]),
            followup_count=int(row[2]),
            next_followup_at=str(row[3]),
        )
        for row in rows
    )
