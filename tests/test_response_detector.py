"""Tests for src/app/followup/response_detector.py — EVO-0027-D."""
from __future__ import annotations

import email as email_lib
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock

from src.app.followup.response_detector import (
    ImapConfig,
    _extract_reply_message_ids,
    _find_application_by_message_ids,
    detect_responses,
    load_imap_config,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_config(**overrides: object) -> ImapConfig:
    defaults: dict[str, object] = {
        "host": "imap.example.com",
        "port": 993,
        "username": "user@example.com",
        "password": "secret",
        "poll_interval": 1800,
        "mailbox": "INBOX",
    }
    defaults.update(overrides)
    return ImapConfig(**defaults)  # type: ignore[arg-type]


def _make_db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.execute(
        """
        CREATE TABLE applications (
            id INTEGER PRIMARY KEY,
            status TEXT,
            response_detected_at TEXT,
            response_channel TEXT
        );
        """
    )
    conn.execute(
        """
        CREATE TABLE application_send_attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            application_id INTEGER,
            provider_message_id TEXT
        );
        """
    )
    conn.commit()
    return conn


def _build_raw_header(
    in_reply_to: str = "",
    references: str = "",
    subject: str = "",
) -> bytes:
    lines: list[str] = []
    if in_reply_to:
        lines.append(f"In-Reply-To: {in_reply_to}")
    if references:
        lines.append(f"References: {references}")
    if subject:
        lines.append(f"Subject: {subject}")
    lines.append("")
    return "\r\n".join(lines).encode()


def _make_fake_imap(
    search_result: bytes = b"1",
    header_bytes: bytes = b"",
    body_bytes: bytes = b"",
    search_empty: bool = False,
) -> MagicMock:
    """Build a MagicMock that simulates imaplib.IMAP4_SSL."""
    imap = MagicMock()
    if search_empty:
        imap.search.return_value = ("OK", [b""])
    else:
        imap.search.return_value = ("OK", [search_result])

    def fake_fetch(num: object, what: str) -> tuple[str, list[object]]:
        if "RFC822.HEADER" in what:
            return ("OK", [(None, header_bytes)])
        return ("OK", [(None, body_bytes)])

    imap.fetch.side_effect = fake_fetch
    imap.store.return_value = ("OK", [])
    return imap


def _factory_for(imap: MagicMock):  # type: ignore[return]
    def factory(host: str, port: int) -> MagicMock:
        return imap

    return factory


# ---------------------------------------------------------------------------
# Tests: load_imap_config
# ---------------------------------------------------------------------------

class TestLoadImapConfig(unittest.TestCase):
    def test_returns_none_when_file_missing(self) -> None:
        result = load_imap_config(Path("/nonexistent/path/that/cannot/exist"))
        self.assertIsNone(result)

    def test_returns_none_when_host_empty(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "imap_settings.json"
            p.write_text(
                json.dumps(
                    {"imap_host": "", "imap_username": "u@ex.com", "imap_password": "pw"}
                )
            )
            result = load_imap_config(Path(td))
        self.assertIsNone(result)

    def test_returns_none_when_username_empty(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "imap_settings.json"
            p.write_text(
                json.dumps(
                    {"imap_host": "imap.ex.com", "imap_username": "", "imap_password": "pw"}
                )
            )
            result = load_imap_config(Path(td))
        self.assertIsNone(result)

    def test_returns_none_when_password_empty(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "imap_settings.json"
            p.write_text(
                json.dumps(
                    {
                        "imap_host": "imap.ex.com",
                        "imap_username": "u@ex.com",
                        "imap_password": "",
                    }
                )
            )
            result = load_imap_config(Path(td))
        self.assertIsNone(result)

    def test_returns_config_with_all_fields(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "imap_settings.json"
            p.write_text(
                json.dumps(
                    {
                        "imap_host": "imap.gmail.com",
                        "imap_port": 993,
                        "imap_username": "user@gmail.com",
                        "imap_password": "app_password",
                        "imap_poll_interval": 3600,
                        "imap_mailbox": "INBOX",
                    }
                )
            )
            result = load_imap_config(Path(td))
        self.assertIsNotNone(result)
        assert result is not None
        self.assertEqual(result.host, "imap.gmail.com")
        self.assertEqual(result.port, 993)
        self.assertEqual(result.username, "user@gmail.com")
        self.assertEqual(result.poll_interval, 3600)
        self.assertEqual(result.mailbox, "INBOX")

    def test_defaults_applied_when_optional_fields_absent(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "imap_settings.json"
            p.write_text(
                json.dumps(
                    {
                        "imap_host": "imap.ex.com",
                        "imap_username": "u@ex.com",
                        "imap_password": "pw",
                    }
                )
            )
            result = load_imap_config(Path(td))
        assert result is not None
        self.assertEqual(result.port, 993)
        self.assertEqual(result.poll_interval, 1800)
        self.assertEqual(result.mailbox, "INBOX")


# ---------------------------------------------------------------------------
# Tests: _extract_reply_message_ids
# ---------------------------------------------------------------------------

class TestExtractReplyMessageIds(unittest.TestCase):
    def test_extracts_in_reply_to(self) -> None:
        raw = b"In-Reply-To: <abc@mail.example.com>\r\n\r\n"
        msg = email_lib.message_from_bytes(raw)
        ids = _extract_reply_message_ids(msg)
        self.assertIn("<abc@mail.example.com>", ids)

    def test_extracts_first_reference(self) -> None:
        raw = b"References: <first@mail> <second@mail>\r\n\r\n"
        msg = email_lib.message_from_bytes(raw)
        ids = _extract_reply_message_ids(msg)
        self.assertIn("<first@mail>", ids)
        self.assertNotIn("<second@mail>", ids)

    def test_both_headers_present(self) -> None:
        raw = b"In-Reply-To: <irt@mail>\r\nReferences: <ref@mail>\r\n\r\n"
        msg = email_lib.message_from_bytes(raw)
        ids = _extract_reply_message_ids(msg)
        self.assertIn("<irt@mail>", ids)
        self.assertIn("<ref@mail>", ids)

    def test_no_reply_headers_returns_empty(self) -> None:
        raw = b"Subject: No reply headers here\r\n\r\n"
        msg = email_lib.message_from_bytes(raw)
        ids = _extract_reply_message_ids(msg)
        self.assertEqual(ids, [])


# ---------------------------------------------------------------------------
# Tests: _find_application_by_message_ids
# ---------------------------------------------------------------------------

class TestFindApplicationByMessageIds(unittest.TestCase):
    def setUp(self) -> None:
        self.conn = _make_db()
        self.conn.execute("INSERT INTO applications VALUES (1, 'sent', NULL, NULL)")
        self.conn.execute(
            "INSERT INTO application_send_attempts (application_id, provider_message_id)"
            " VALUES (1, '<msg-001@server>')"
        )
        self.conn.commit()

    def tearDown(self) -> None:
        self.conn.close()

    def test_finds_application_by_matching_id(self) -> None:
        result = _find_application_by_message_ids(self.conn, ["<msg-001@server>"])
        self.assertEqual(result, 1)

    def test_returns_none_for_unknown_message_id(self) -> None:
        result = _find_application_by_message_ids(self.conn, ["<unknown@other-server>"])
        self.assertIsNone(result)

    def test_empty_list_returns_none(self) -> None:
        result = _find_application_by_message_ids(self.conn, [])
        self.assertIsNone(result)

    def test_first_matching_id_wins(self) -> None:
        self.conn.execute("INSERT INTO applications VALUES (2, 'sent', NULL, NULL)")
        self.conn.execute(
            "INSERT INTO application_send_attempts (application_id, provider_message_id)"
            " VALUES (2, '<msg-002@server>')"
        )
        self.conn.commit()
        result = _find_application_by_message_ids(
            self.conn, ["<msg-001@server>", "<msg-002@server>"]
        )
        self.assertEqual(result, 1)


# ---------------------------------------------------------------------------
# Tests: detect_responses
# ---------------------------------------------------------------------------

class TestDetectResponses(unittest.TestCase):
    def setUp(self) -> None:
        self.conn = _make_db()
        self.conn.execute("INSERT INTO applications VALUES (1, 'sent', NULL, NULL)")
        self.conn.execute(
            "INSERT INTO application_send_attempts (application_id, provider_message_id)"
            " VALUES (1, '<msg-001@server>')"
        )
        self.conn.commit()
        self.config = _make_config()

    def tearDown(self) -> None:
        self.conn.close()

    def test_matches_in_reply_to_and_marks_responded(self) -> None:
        header = _build_raw_header(
            in_reply_to="<msg-001@server>", subject="Re: Job application"
        )
        imap = _make_fake_imap(header_bytes=header, body_bytes=b"Thanks for applying")
        matched = detect_responses(
            self.conn,
            self.config,
            imap_factory=_factory_for(imap),
            now_utc_fn=lambda: "2026-05-01T10:00:00+00:00",
        )
        self.assertEqual(matched, [1])
        row = self.conn.execute(
            "SELECT status, response_detected_at, response_channel FROM applications WHERE id=1"
        ).fetchone()
        self.assertEqual(row[0], "responded")
        self.assertEqual(row[1], "2026-05-01T10:00:00+00:00")
        self.assertEqual(row[2], "email")

    def test_marks_email_seen_after_match(self) -> None:
        header = _build_raw_header(in_reply_to="<msg-001@server>")
        imap = _make_fake_imap(header_bytes=header)
        detect_responses(self.conn, self.config, imap_factory=_factory_for(imap))
        imap.store.assert_called_once_with(b"1", "+FLAGS", r"\Seen")

    def test_empty_inbox_returns_empty_list(self) -> None:
        imap = _make_fake_imap(search_empty=True)
        matched = detect_responses(self.conn, self.config, imap_factory=_factory_for(imap))
        self.assertEqual(matched, [])

    def test_no_match_does_not_update_application(self) -> None:
        header = _build_raw_header(in_reply_to="<unknown@other-server>")
        imap = _make_fake_imap(header_bytes=header)
        detect_responses(self.conn, self.config, imap_factory=_factory_for(imap))
        row = self.conn.execute("SELECT status FROM applications WHERE id=1").fetchone()
        self.assertEqual(row[0], "sent")

    def test_logout_called_on_empty_inbox(self) -> None:
        imap = _make_fake_imap(search_empty=True)
        detect_responses(self.conn, self.config, imap_factory=_factory_for(imap))
        imap.logout.assert_called_once()

    def test_no_reply_headers_skips_message(self) -> None:
        header = _build_raw_header(subject="Unrelated email with no reply headers")
        imap = _make_fake_imap(header_bytes=header)
        matched = detect_responses(self.conn, self.config, imap_factory=_factory_for(imap))
        self.assertEqual(matched, [])

    def test_references_header_used_as_fallback(self) -> None:
        # No In-Reply-To, only References.
        header = _build_raw_header(references="<msg-001@server> <other@x>")
        imap = _make_fake_imap(header_bytes=header)
        matched = detect_responses(self.conn, self.config, imap_factory=_factory_for(imap))
        self.assertEqual(matched, [1])

    def test_multiple_messages_only_one_match(self) -> None:
        header_match = _build_raw_header(in_reply_to="<msg-001@server>")
        header_nomatch = _build_raw_header(in_reply_to="<unknown@xxx>")
        imap = MagicMock()
        imap.search.return_value = ("OK", [b"1 2"])
        call_count: list[int] = [0]

        def fake_fetch(num: object, what: str) -> tuple[str, list[object]]:
            if "RFC822.HEADER" in what:
                call_count[0] += 1
                hdr = header_match if call_count[0] == 1 else header_nomatch
                return ("OK", [(None, hdr)])
            return ("OK", [(None, b"some body")])

        imap.fetch.side_effect = fake_fetch
        imap.store.return_value = ("OK", [])
        matched = detect_responses(self.conn, self.config, imap_factory=_factory_for(imap))
        self.assertEqual(matched, [1])

    def test_store_not_called_when_no_match(self) -> None:
        header = _build_raw_header(in_reply_to="<no-match@x>")
        imap = _make_fake_imap(header_bytes=header)
        detect_responses(self.conn, self.config, imap_factory=_factory_for(imap))
        imap.store.assert_not_called()

    def test_login_uses_credentials_from_config(self) -> None:
        imap = _make_fake_imap(search_empty=True)
        cfg = _make_config(username="myuser@mail.com", password="mypass")
        detect_responses(self.conn, cfg, imap_factory=_factory_for(imap))
        imap.login.assert_called_once_with("myuser@mail.com", "mypass")

    def test_select_uses_mailbox_from_config(self) -> None:
        imap = _make_fake_imap(search_empty=True)
        cfg = _make_config(mailbox="Sent")
        detect_responses(self.conn, cfg, imap_factory=_factory_for(imap))
        imap.select.assert_called_once_with("Sent", readonly=False)


class TestImapConfigDataclass(unittest.TestCase):
    def test_fields_accessible(self) -> None:
        cfg = _make_config()
        self.assertEqual(cfg.host, "imap.example.com")
        self.assertEqual(cfg.port, 993)
        self.assertEqual(cfg.username, "user@example.com")
        self.assertEqual(cfg.poll_interval, 1800)
        self.assertEqual(cfg.mailbox, "INBOX")

    def test_is_frozen(self) -> None:
        cfg = _make_config()
        with self.assertRaises((AttributeError, TypeError)):
            cfg.host = "other.host"  # type: ignore[misc]


if __name__ == "__main__":
    unittest.main()
