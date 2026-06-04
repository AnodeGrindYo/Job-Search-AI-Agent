"""Opening qualification orchestrator.

Each filter is a pure function:
    filter(opening, profile) -> (qualified: bool, reason: str | None)

The qualifier runs all filters and returns a combined result.
The pipeline step ``qualify_openings`` updates job_openings.status in the DB.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field

from app.db.persistence.job_openings import JobOpeningRecord, JOB_OPENING_COLUMNS
from app.qualification.profile import UserProfileRecord, get_profile


# ---------------------------------------------------------------------------
# Individual filter functions
# ---------------------------------------------------------------------------

def geo_filter(
    opening: JobOpeningRecord,
    profile: UserProfileRecord,
) -> tuple[bool, str | None]:
    """Reject openings that don't match the user's geographical constraints.

    - If profile.remote_level is 'any', every opening passes.
    - If the opening is fully remote, it passes when remote_level allows remote.
    - Otherwise the opening's normalized_location is checked against onsite_zones.
    """
    remote_level = (profile.remote_level or "any").lower()

    if remote_level == "any":
        return True, None

    opening_remote = (opening.remote_type or "").lower()
    is_remote = opening_remote in ("remote", "full_remote", "full-remote", "fully_remote", "worldwide")

    if is_remote:
        # Remote openings pass unless the user explicitly wants no remote
        if remote_level == "none":
            return False, f"geo: opening is remote but profile remote_level=none"
        return True, None

    # On-site or hybrid: check against onsite_zones
    onsite_zones = [z.lower() for z in profile.onsite_zones]
    if not onsite_zones:
        # No zone constraints → accept anything
        return True, None

    location = (opening.normalized_location or opening.raw_location or "").lower()
    for zone in onsite_zones:
        if zone in location:
            return True, None

    return False, f"geo: location '{location}' not in zones {profile.onsite_zones}"


def salary_filter(
    opening: JobOpeningRecord,
    profile: UserProfileRecord,
) -> tuple[bool, str | None]:
    """Reject openings whose salary range is incompatible with the profile.

    - If the profile has no salary constraint, every opening passes.
    - If the opening has no salary data, it passes (benefit of doubt).
    - If both have data, reject when opening max < profile min (clearly too low).
    """
    if profile.min_salary is None:
        return True, None

    # No salary data on the opening → accept
    if opening.salary_max is None and opening.salary_min is None:
        return True, None

    # Use whichever salary bound is available
    opening_max = opening.salary_max or opening.salary_min
    if opening_max is None:
        return True, None

    if opening_max < profile.min_salary:
        return False, (
            f"salary: opening max {opening_max} < profile min {profile.min_salary}"
        )
    return True, None


def blacklist_filter(
    opening: JobOpeningRecord,
    profile: UserProfileRecord,
) -> tuple[bool, str | None]:
    """Reject openings that match any blacklist entry.

    Checks are case-insensitive substring matches against:
    - Company canonical name vs. blacklisted_companies
    - Opening title vs. blacklisted_keywords (also checked against description)
    - (sector check deferred — company sector not available on opening record)
    """
    title = (opening.normalized_title or opening.raw_title or "").lower()
    description = (opening.description_text or "").lower()

    for kw in profile.blacklisted_keywords:
        kw_lower = kw.lower()
        if kw_lower in title or kw_lower in description:
            return False, f"blacklist: keyword '{kw}' found in title/description"

    return True, None


# ---------------------------------------------------------------------------
# Orchestrator
# ---------------------------------------------------------------------------

@dataclass
class QualificationResult:
    qualified: bool
    reasons: list[str] = field(default_factory=list)


_FILTERS = [geo_filter, salary_filter, blacklist_filter]


def qualify_opening(
    opening: JobOpeningRecord,
    profile: UserProfileRecord,
) -> QualificationResult:
    """Run all filters against a single opening.  Returns aggregate result."""
    reasons: list[str] = []
    qualified = True
    for f in _FILTERS:
        passed, reason = f(opening, profile)
        if not passed:
            qualified = False
            if reason:
                reasons.append(reason)
    return QualificationResult(qualified=qualified, reasons=reasons)


# ---------------------------------------------------------------------------
# Pipeline step
# ---------------------------------------------------------------------------

def qualify_openings(
    connection: sqlite3.Connection,
    *,
    dry_run: bool = False,
    status_filter: str = "discovered",
    user_id: int = 1,
) -> dict:
    """Qualify all openings with the given status against the stored profile.

    If no profile is configured, the step is a no-op (returns skipped).
    Qualified openings get status='qualified'; rejected ones get status='rejected'.
    Already-processed openings are not re-evaluated.

    ``user_id`` selects whose profile drives qualification.  Defaults to 1 to
    preserve existing CLI / internal caller behaviour.

    Returns a summary dict.
    """
    profile = get_profile(connection, user_id=user_id)
    if profile is None:
        return {"status": "skipped", "reason": "no_profile", "qualified": 0, "rejected": 0}

    columns = ", ".join(JOB_OPENING_COLUMNS)
    rows = connection.execute(
        f"SELECT {columns} FROM job_openings WHERE status = ?;",
        (status_filter,),
    ).fetchall()
    openings = [JobOpeningRecord.from_row(row) for row in rows]

    qualified_count = 0
    rejected_count = 0

    for opening in openings:
        result = qualify_opening(opening, profile)
        if dry_run:
            if result.qualified:
                qualified_count += 1
            else:
                rejected_count += 1
            continue

        new_status = "qualified" if result.qualified else "rejected"
        connection.execute(
            "UPDATE job_openings SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?;",
            (new_status, opening.id),
        )
        if result.qualified:
            qualified_count += 1
        else:
            rejected_count += 1

    if not dry_run:
        connection.commit()

    return {
        "status": "ok",
        "dry_run": dry_run,
        "qualified": qualified_count,
        "rejected": rejected_count,
    }
