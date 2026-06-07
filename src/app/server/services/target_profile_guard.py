"""Route-facing guard for the explicit target-profile requirement (INIT-0154-B).

Loads the authenticated user's active TargetProfile from their onboarding
profile data and enforces ``require_complete_profile`` before any
personalized product flow (workflow run, search, scoring, source discovery,
application generation) is allowed to proceed.

A COMPATIBILITY_DEFAULT profile means the user has not completed the
onboarding PROFILE step — running personalized automation in that state would
silently fall back to placeholder assumptions, which commercial/beta mode must
not do.
"""

from __future__ import annotations

import sqlite3

from fastapi import HTTPException

from app.onboarding.wizard import get_onboarding_state
from app.profile.target_profile import (
    ProfileRequiredError,
    TargetProfile,
    require_complete_profile,
)

TARGET_PROFILE_REQUIRED_DETAIL = "TARGET_PROFILE_REQUIRED"


def load_active_target_profile_for_user(
    connection: sqlite3.Connection,
    *,
    user_id: int,
) -> TargetProfile:
    """Return the active TargetProfile for ``user_id`` from onboarding data.

    Returns COMPATIBILITY_DEFAULT when the user has not completed the
    onboarding PROFILE step — callers that require a real profile must call
    ``require_active_target_profile_for_user`` instead.
    """
    return get_onboarding_state(connection, user_id).target_profile


def require_active_target_profile_for_user(
    connection: sqlite3.Connection,
    *,
    user_id: int,
) -> TargetProfile:
    """Return the active TargetProfile, or raise HTTP 422 if it is incomplete.

    Raises
    ------
    fastapi.HTTPException
        With status 422 and detail ``TARGET_PROFILE_REQUIRED`` when the user's
        profile is the COMPATIBILITY_DEFAULT placeholder (onboarding PROFILE
        step not completed with real target roles/locations/countries).
    """
    profile = load_active_target_profile_for_user(connection, user_id=user_id)
    try:
        require_complete_profile(profile)
    except ProfileRequiredError as exc:
        raise HTTPException(status_code=422, detail=TARGET_PROFILE_REQUIRED_DETAIL) from exc
    return profile
