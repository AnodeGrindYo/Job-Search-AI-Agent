"""Application channel dispatcher for automated sends.

The dispatcher is intentionally conservative for EVO-0026-D: email is the only
implemented send channel, while webform and platform API channels remain
explicitly unsupported until a future bounded slice adds real adapters.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from app.applier.adapters.email import EMAIL_CHANNEL, EmailPreflightIssue, build_email_send_preflight

WEBFORM_CHANNEL = "webform"
API_CHANNEL = "api"
SUPPORTED_CHANNELS = (EMAIL_CHANNEL,)
DEFERRED_CHANNELS = (WEBFORM_CHANNEL, API_CHANNEL)


@dataclass(frozen=True, slots=True)
class ChannelDecision:
    application_id: int
    channel: str | None
    ready: bool
    reason: str
    issues: tuple[EmailPreflightIssue, ...]
    deferred_channels: tuple[str, ...] = DEFERRED_CHANNELS


def select_application_channel(
    connection: sqlite3.Connection,
    application_id: int,
) -> ChannelDecision:
    """Select the best available send channel for an application.

    For now, "best available" means email if and only if the email preflight is
    ready. Unsupported channels are returned as deferred metadata rather than
    silently pretending they exist.
    """

    email_preflight = build_email_send_preflight(connection, application_id)
    if email_preflight.ready:
        return ChannelDecision(
            application_id=application_id,
            channel=EMAIL_CHANNEL,
            ready=True,
            reason="email_preflight_ready",
            issues=(),
        )

    return ChannelDecision(
        application_id=application_id,
        channel=None,
        ready=False,
        reason="no_supported_channel_ready",
        issues=email_preflight.issues,
    )
