"""Beta onboarding wizard state and consent gates (INIT-0133).

The wizard has three sequential steps:

  IDENTITY  -> who are you? (display_name, preferred language)
  PROFILE   -> what are you looking for? (roles, locations, remote policy,
               skills, exclusions) — produces a TargetProfile snapshot
  CONSENT   -> what may the agent do? (scraping, CV storage, auto-send, telemetry)

A user may not trigger personalized automation until PROFILE + CONSENT are
both complete. The local dev user (id=1) bypasses all gates.

Key types:

  OnboardingState   — current state of a user's wizard
  ConsentFlags      — parsed consent payload
  OnboardingGate    — result of is_automation_allowed()

Persistence is backed by the user_onboarding table (INIT-0133 migration).
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from app.db.ownership import LOCAL_DEV_USER_ID
from app.profile.target_profile import (
    COMPATIBILITY_DEFAULT,
    TargetProfile,
    normalize_profile,
)


# ---------------------------------------------------------------------------
# Wizard steps
# ---------------------------------------------------------------------------

STEP_IDENTITY = "identity"
STEP_PROFILE  = "profile"
STEP_CONSENT  = "consent"

WIZARD_STEPS = (STEP_IDENTITY, STEP_PROFILE, STEP_CONSENT)


# ---------------------------------------------------------------------------
# Consent flags
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ConsentFlags:
    """Explicit consent choices for the automation agent."""
    consent_scraping: bool = False          # crawl/scrape job boards
    consent_cv_storage: bool = False        # store CV and generated documents
    consent_automation_send: bool = False   # automated application sending
    consent_telemetry: bool = False         # anonymous usage telemetry
    consented_at: str | None = None

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "ConsentFlags":
        return cls(
            consent_scraping=bool(d.get("consent_scraping", False)),
            consent_cv_storage=bool(d.get("consent_cv_storage", False)),
            consent_automation_send=bool(d.get("consent_automation_send", False)),
            consent_telemetry=bool(d.get("consent_telemetry", False)),
            consented_at=d.get("consented_at"),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "consent_scraping": self.consent_scraping,
            "consent_cv_storage": self.consent_cv_storage,
            "consent_automation_send": self.consent_automation_send,
            "consent_telemetry": self.consent_telemetry,
            "consented_at": self.consented_at,
        }

    @property
    def any_consent_given(self) -> bool:
        return any([
            self.consent_scraping,
            self.consent_cv_storage,
            self.consent_automation_send,
            self.consent_telemetry,
        ])


EMPTY_CONSENT = ConsentFlags()


# ---------------------------------------------------------------------------
# Onboarding state
# ---------------------------------------------------------------------------

@dataclass
class OnboardingState:
    """Full onboarding state for one user."""
    user_id: int
    step_identity_done: bool = False
    step_profile_done: bool = False
    step_consent_done: bool = False
    identity_data: dict[str, Any] = field(default_factory=dict)
    profile_data: dict[str, Any] = field(default_factory=dict)
    consent_data: dict[str, Any] = field(default_factory=dict)
    wizard_started_at: str | None = None
    wizard_completed_at: str | None = None

    # ---- derived properties ----

    @property
    def is_complete(self) -> bool:
        """All three wizard steps done."""
        return self.step_identity_done and self.step_profile_done and self.step_consent_done

    @property
    def minimum_profile_ready(self) -> bool:
        """At least profile step done — required before personalized results."""
        return self.step_profile_done

    @property
    def consent(self) -> ConsentFlags:
        return ConsentFlags.from_dict(self.consent_data) if self.consent_data else EMPTY_CONSENT

    @property
    def target_profile(self) -> TargetProfile:
        """Return the TargetProfile built from profile_data, or COMPATIBILITY_DEFAULT."""
        if not self.profile_data:
            return COMPATIBILITY_DEFAULT
        return normalize_profile(self.profile_data)

    @property
    def next_step(self) -> str | None:
        """Return the next incomplete wizard step, or None if all done."""
        if not self.step_identity_done:
            return STEP_IDENTITY
        if not self.step_profile_done:
            return STEP_PROFILE
        if not self.step_consent_done:
            return STEP_CONSENT
        return None


# ---------------------------------------------------------------------------
# Automation gate
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class OnboardingGate:
    """Result of checking whether automation is allowed for a user."""
    allowed: bool
    reason: str                   # human-readable explanation
    missing_steps: tuple[str, ...] = ()
    missing_consents: tuple[str, ...] = ()


def check_automation_gate(state: OnboardingState) -> OnboardingGate:
    """Return an OnboardingGate describing whether automation is permitted.

    Automation requires:
    - PROFILE step complete (so the agent uses a real profile, not Toulouse defaults)
    - CONSENT step complete with consent_automation_send = True
    """
    missing_steps: list[str] = []
    missing_consents: list[str] = []

    if not state.step_profile_done:
        missing_steps.append(STEP_PROFILE)
    if not state.step_consent_done:
        missing_steps.append(STEP_CONSENT)

    if state.step_consent_done:
        if not state.consent.consent_automation_send:
            missing_consents.append("consent_automation_send")

    if missing_steps or missing_consents:
        parts = []
        if missing_steps:
            parts.append(f"incomplete wizard steps: {', '.join(missing_steps)}")
        if missing_consents:
            parts.append(f"missing consents: {', '.join(missing_consents)}")
        return OnboardingGate(
            allowed=False,
            reason="; ".join(parts),
            missing_steps=tuple(missing_steps),
            missing_consents=tuple(missing_consents),
        )

    return OnboardingGate(allowed=True, reason="profile and consent complete")


# ---------------------------------------------------------------------------
# Persistence helpers
# ---------------------------------------------------------------------------

def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _loads(text: str | None) -> dict[str, Any]:
    if not text:
        return {}
    try:
        parsed = json.loads(text)
        return parsed if isinstance(parsed, dict) else {}
    except (json.JSONDecodeError, TypeError):
        return {}


def _row_to_state(row: tuple[Any, ...]) -> OnboardingState:
    return OnboardingState(
        user_id=row[0],
        step_identity_done=bool(row[1]),
        step_profile_done=bool(row[2]),
        step_consent_done=bool(row[3]),
        identity_data=_loads(row[4]),
        profile_data=_loads(row[5]),
        consent_data=_loads(row[6]),
        wizard_started_at=row[7],
        wizard_completed_at=row[8],
    )


def get_onboarding_state(
    connection: sqlite3.Connection,
    user_id: int,
) -> OnboardingState:
    """Return the onboarding state for user_id; creates a fresh row if absent."""
    row = connection.execute(
        """
        SELECT user_id, step_identity_done, step_profile_done, step_consent_done,
               identity_json, profile_json, consent_json,
               wizard_started_at, wizard_completed_at
        FROM user_onboarding WHERE user_id = ?;
        """,
        (user_id,),
    ).fetchone()

    if row:
        return _row_to_state(row)

    # Create fresh onboarding row
    now = _now()
    connection.execute(
        """
        INSERT INTO user_onboarding
            (user_id, wizard_started_at, created_at, updated_at)
        VALUES (?, ?, ?, ?);
        """,
        (user_id, now, now, now),
    )
    return OnboardingState(user_id=user_id, wizard_started_at=now)


def save_identity_step(
    connection: sqlite3.Connection,
    user_id: int,
    identity_data: dict[str, Any],
) -> OnboardingState:
    """Save the IDENTITY step and mark it complete."""
    _ensure_row(connection, user_id)
    now = _now()
    connection.execute(
        """
        UPDATE user_onboarding
        SET step_identity_done = 1,
            identity_json = ?,
            updated_at = ?
        WHERE user_id = ?;
        """,
        (json.dumps(identity_data, ensure_ascii=False), now, user_id),
    )
    return _maybe_mark_complete(connection, user_id)


def save_profile_step(
    connection: sqlite3.Connection,
    user_id: int,
    profile_data: dict[str, Any],
) -> OnboardingState:
    """Save the PROFILE step, validate it produces a real TargetProfile, mark complete."""
    profile = normalize_profile(profile_data)
    if profile.is_compat_default:
        raise ValueError(
            "Profile data does not define any target roles or locations. "
            "A real TargetProfile is required — the system must not silently "
            "default to Toulouse/AI settings."
        )
    _ensure_row(connection, user_id)
    now = _now()
    connection.execute(
        """
        UPDATE user_onboarding
        SET step_profile_done = 1,
            profile_json = ?,
            updated_at = ?
        WHERE user_id = ?;
        """,
        (json.dumps(profile_data, ensure_ascii=False), now, user_id),
    )
    return _maybe_mark_complete(connection, user_id)


def save_consent_step(
    connection: sqlite3.Connection,
    user_id: int,
    consent_data: dict[str, Any],
) -> OnboardingState:
    """Save the CONSENT step and mark it complete."""
    _ensure_row(connection, user_id)
    now = _now()
    # Stamp consent timestamp if not provided
    if "consented_at" not in consent_data:
        consent_data = {**consent_data, "consented_at": now}
    connection.execute(
        """
        UPDATE user_onboarding
        SET step_consent_done = 1,
            consent_json = ?,
            updated_at = ?
        WHERE user_id = ?;
        """,
        (json.dumps(consent_data, ensure_ascii=False), now, user_id),
    )
    return _maybe_mark_complete(connection, user_id)


def revoke_consent(
    connection: sqlite3.Connection,
    user_id: int,
) -> OnboardingState:
    """Revoke all consent flags and reset the consent step to incomplete."""
    _ensure_row(connection, user_id)
    now = _now()
    connection.execute(
        """
        UPDATE user_onboarding
        SET step_consent_done = 0,
            consent_json = NULL,
            wizard_completed_at = NULL,
            updated_at = ?
        WHERE user_id = ?;
        """,
        (now, user_id),
    )
    return get_onboarding_state(connection, user_id)


def is_automation_allowed(
    connection: sqlite3.Connection,
    user_id: int,
) -> OnboardingGate:
    """Return whether the user may run personalized automation.

    Local dev user (id=1) is always allowed — call site may bypass gate
    check when LOCAL_DEV_MODE is active.
    """
    state = get_onboarding_state(connection, user_id)
    return check_automation_gate(state)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _ensure_row(connection: sqlite3.Connection, user_id: int) -> None:
    """Create the onboarding row if it doesn't exist."""
    exists = connection.execute(
        "SELECT 1 FROM user_onboarding WHERE user_id = ?;", (user_id,)
    ).fetchone()
    if not exists:
        now = _now()
        connection.execute(
            """
            INSERT INTO user_onboarding (user_id, wizard_started_at, created_at, updated_at)
            VALUES (?, ?, ?, ?);
            """,
            (user_id, now, now, now),
        )


def _maybe_mark_complete(
    connection: sqlite3.Connection,
    user_id: int,
) -> OnboardingState:
    """If all steps are done, set wizard_completed_at."""
    state = get_onboarding_state(connection, user_id)
    if state.is_complete and state.wizard_completed_at is None:
        now = _now()
        connection.execute(
            "UPDATE user_onboarding SET wizard_completed_at = ?, updated_at = ? "
            "WHERE user_id = ?;",
            (now, now, user_id),
        )
        return get_onboarding_state(connection, user_id)
    return state
