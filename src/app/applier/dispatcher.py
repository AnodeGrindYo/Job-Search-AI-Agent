"""Application channel dispatcher for automated sends."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from app.applier.adapters.api import API_CHANNEL, ApiPreflightIssue, build_api_send_preflight
from app.applier.adapters.email import EMAIL_CHANNEL, EmailPreflightIssue, build_email_send_preflight
from app.applier.adapters.webform import (
    WEBFORM_CHANNEL,
    WebformPreflightIssue,
    build_webform_send_preflight,
)

SUPPORTED_CHANNELS = (EMAIL_CHANNEL, WEBFORM_CHANNEL, API_CHANNEL)
DEFERRED_CHANNELS: tuple[str, ...] = ()

ChannelIssue = EmailPreflightIssue | WebformPreflightIssue | ApiPreflightIssue


@dataclass(frozen=True, slots=True)
class ChannelDecision:
    application_id: int
    channel: str | None
    ready: bool
    reason: str
    issues: tuple[ChannelIssue, ...]
    deferred_channels: tuple[str, ...] = DEFERRED_CHANNELS


def select_application_channel(
    connection: sqlite3.Connection,
    application_id: int,
) -> ChannelDecision:
    """Select the best available send channel for an application.

    Email stays first because it is cheaper and fully automated. Webform is
    selected when email is blocked and a deterministic form plan is ready. API
    is selected only after those local-first channels are blocked.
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

    webform_preflight = build_webform_send_preflight(connection, application_id)
    if webform_preflight.ready:
        return ChannelDecision(
            application_id=application_id,
            channel=WEBFORM_CHANNEL,
            ready=True,
            reason="webform_preflight_ready",
            issues=(),
        )

    api_preflight = build_api_send_preflight(connection, application_id)
    if api_preflight.ready:
        return ChannelDecision(
            application_id=application_id,
            channel=API_CHANNEL,
            ready=True,
            reason="api_preflight_ready",
            issues=(),
        )

    return ChannelDecision(
        application_id=application_id,
        channel=None,
        ready=False,
        reason="no_supported_channel_ready",
        issues=(*email_preflight.issues, *webform_preflight.issues, *api_preflight.issues),
    )
