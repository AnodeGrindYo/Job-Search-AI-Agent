"""Response detector — EVO-0027-D.

Polls an IMAP mailbox for email replies to job application send attempts.
Matches replies via In-Reply-To / References headers against
application_send_attempts.provider_message_id.

Security constraints (14a contract):
- TLS-only (IMAPS port 993 by default).
- Credentials are never logged.
- No email deletion: read + ``\\Seen`` flag only.
- Passive no-op when IMAP is not configured (missing or incomplete settings).
"""
from __future__ import annotations

import email as email_lib
import imaplib
import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from .escalator import escalate


IMAP_DEFAULT_PORT: int = 993
IMAP_DEFAULT_POLL_INTERVAL: int = 1800
IMAP_DEFAULT_MAILBOX: str = "INBOX"


@dataclass(frozen=True, slots=True)
class ImapConfig:
    """IMAP connection settings.  Credentials must never be logged."""

    host: str
    port: int
    username: str
    password: str
    poll_interval: int
    mailbox: str


def load_imap_config(user_data_dir: Path) -> ImapConfig | None:
    """Load IMAP configuration from ``user_data/imap_settings.json``.

    Returns ``None`` when:

    - The file does not exist (IMAP feature not set up).
    - Any of ``host``, ``username``, or ``password`` is empty (disabled).

    Credentials are never logged.
    """
    path = user_data_dir / "imap_settings.json"
    if not path.exists():
        return None
    with path.open(encoding="utf-8") as fh:
        data = json.load(fh)
    host = str(data.get("imap_host", "")).strip()
    username = str(data.get("imap_username", "")).strip()
    password = str(data.get("imap_password", "")).strip()
    if not host or not username or not password:
        return None
    return ImapConfig(
        host=host,
        port=int(data.get("imap_port", IMAP_DEFAULT_PORT)),
        username=username,
        password=password,
        poll_interval=int(data.get("imap_poll_interval", IMAP_DEFAULT_POLL_INTERVAL)),
        mailbox=str(data.get("imap_mailbox", IMAP_DEFAULT_MAILBOX)),
    )


def _now_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def _find_application_by_message_ids(
    connection: sqlite3.Connection,
    message_ids: list[str],
) -> int | None:
    """Lookup application_id from send attempts by provider_message_id."""
    for msg_id in message_ids:
        stripped = msg_id.strip()
        if not stripped:
            continue
        row = connection.execute(
            """
            SELECT application_id
            FROM application_send_attempts
            WHERE provider_message_id = ?
            LIMIT 1;
            """,
            (stripped,),
        ).fetchone()
        if row is not None:
            return int(row[0])
    return None


def _extract_reply_message_ids(msg: email_lib.message.Message) -> list[str]:
    """Extract reply message-IDs from In-Reply-To and References headers."""
    ids: list[str] = []
    in_reply_to = msg.get("In-Reply-To", "")
    if in_reply_to:
        ids.append(in_reply_to.strip())
    references = msg.get("References", "")
    if references:
        parts = references.split()
        if parts:
            ids.append(parts[0].strip())
    return ids


def _mark_responded(
    connection: sqlite3.Connection,
    application_id: int,
    *,
    now_utc_fn: Callable[[], str] = _now_utc,
) -> None:
    """Update application status to ``'responded'`` with timestamp and channel."""
    timestamp = now_utc_fn()
    connection.execute(
        """
        UPDATE applications
        SET status = 'responded',
            response_detected_at = ?,
            response_channel = 'email'
        WHERE id = ?;
        """,
        (timestamp, application_id),
    )
    connection.commit()


_ImapFactory = Callable[[str, int], imaplib.IMAP4_SSL]


def _default_imap_factory(host: str, port: int) -> imaplib.IMAP4_SSL:
    return imaplib.IMAP4_SSL(host, port)


def detect_responses(
    connection: sqlite3.Connection,
    config: ImapConfig,
    *,
    imap_factory: _ImapFactory | None = None,
    now_utc_fn: Callable[[], str] = _now_utc,
) -> list[int]:
    """Poll IMAP and match email replies to application send attempts.

    Parameters
    ----------
    connection:
        Open SQLite connection for DB reads and updates.
    config:
        IMAP configuration.  Credentials are not logged internally.
    imap_factory:
        Injectable factory creating IMAP4_SSL connections (for tests).
    now_utc_fn:
        Injectable UTC timestamp function (for tests).

    Returns
    -------
    list[int]
        Application IDs for which a response was detected and recorded.
    """
    if imap_factory is None:
        imap_factory = _default_imap_factory

    imap = imap_factory(config.host, config.port)
    matched: list[int] = []
    try:
        imap.login(config.username, config.password)
        imap.select(config.mailbox, readonly=False)
        _typ, data = imap.search(None, "UNSEEN")
        if not data or not data[0]:
            return matched

        for num in data[0].split():
            _typ2, msg_data = imap.fetch(num, "(RFC822.HEADER)")
            if not msg_data or not isinstance(msg_data[0], tuple):
                continue
            raw_header = msg_data[0][1]
            if not isinstance(raw_header, bytes):
                continue

            msg = email_lib.message_from_bytes(raw_header)
            reply_ids = _extract_reply_message_ids(msg)
            if not reply_ids:
                continue

            application_id = _find_application_by_message_ids(connection, reply_ids)
            if application_id is None:
                continue

            _mark_responded(connection, application_id, now_utc_fn=now_utc_fn)

            # Mark as read — no deletion (contract constraint).
            imap.store(num, "+FLAGS", r"\Seen")

            # Fetch body for keyword-based escalation classification.
            _typ3, body_data = imap.fetch(num, "(BODY[TEXT])")
            body_text = ""
            if body_data and isinstance(body_data[0], tuple):
                raw_body = body_data[0][1]
                if isinstance(raw_body, bytes):
                    body_text = raw_body.decode("utf-8", errors="replace")

            subject = str(msg.get("Subject", ""))
            escalate(application_id, subject, body_text)
            matched.append(application_id)
    finally:
        try:
            imap.logout()
        except Exception:
            pass

    return matched
