"""Tests for structured diagnostics and PII redaction (INIT-0135).

Covers:
- Correlation ID generation, propagation, context manager
- Redaction: email, phone, tokens, blob fields, nested dicts, sensitive keys
- DiagEvent write/read round-trip with redacted payload
- list_recent_events filtering
"""

import sqlite3
import tempfile
import unittest
from pathlib import Path

from app.observability.correlation import (
    correlation_context,
    get_correlation_id,
    new_correlation_id,
    set_correlation_id,
)
from app.observability.redaction import (
    redact,
    redact_dict,
    redact_json_str,
    redact_value,
)
from app.observability.diagnostics import (
    DiagEvent,
    configure_diagnostics_file_sink,
    ensure_diagnostics_table,
    get_diagnostics_file_sink,
    list_recent_events,
    log_event,
)


# ---------------------------------------------------------------------------
# Correlation IDs
# ---------------------------------------------------------------------------

class TestCorrelationId(unittest.TestCase):

    def test_new_id_is_string(self):
        cid = new_correlation_id()
        self.assertIsInstance(cid, str)
        self.assertGreater(len(cid), 8)

    def test_ids_are_unique(self):
        ids = {new_correlation_id() for _ in range(100)}
        self.assertEqual(len(ids), 100)

    def test_get_returns_consistent_value(self):
        with correlation_context("abc123") as cid:
            self.assertEqual(cid, "abc123")
            self.assertEqual(get_correlation_id(), "abc123")
            self.assertEqual(get_correlation_id(), "abc123")

    def test_nested_context_restores_outer(self):
        with correlation_context("outer") as outer_cid:
            with correlation_context("inner") as inner_cid:
                self.assertEqual(get_correlation_id(), "inner")
            self.assertEqual(get_correlation_id(), "outer")

    def test_context_generates_if_none_given(self):
        with correlation_context() as cid:
            self.assertIsNotNone(cid)
            self.assertEqual(get_correlation_id(), cid)

    def test_set_correlation_id(self):
        with correlation_context("base"):
            set_correlation_id("custom-id")
            self.assertEqual(get_correlation_id(), "custom-id")


# ---------------------------------------------------------------------------
# Redaction
# ---------------------------------------------------------------------------

class TestRedactText(unittest.TestCase):

    def test_redacts_email(self):
        result = redact("Contact: alice@example.com pour info")
        self.assertNotIn("alice@example.com", result)
        self.assertIn("[EMAIL]", result)

    def test_redacts_phone_fr(self):
        result = redact("Tél: 06 12 34 56 78")
        self.assertNotIn("06 12 34 56 78", result)
        self.assertIn("[PHONE]", result)

    def test_redacts_long_token(self):
        token = "a" * 45
        result = redact(f"Bearer {token}")
        self.assertNotIn(token, result)
        self.assertIn("[TOKEN]", result)

    def test_clean_text_unchanged(self):
        text = "FastJobCrawler version 1.0 — robot de recherche"
        result = redact(text)
        self.assertEqual(result, text)

    def test_empty_string_unchanged(self):
        self.assertEqual(redact(""), "")


class TestRedactValue(unittest.TestCase):

    def test_email_field_always_redacted(self):
        result = redact_value("email", "alice@example.com")
        self.assertEqual(result, "[REDACTED]")

    def test_token_field_always_redacted(self):
        result = redact_value("token", "some-api-key-value")
        self.assertEqual(result, "[REDACTED]")

    def test_github_token_redacted(self):
        result = redact_value("github_token", "ghp_abc123xyz")
        self.assertEqual(result, "[REDACTED]")

    def test_none_value_preserved(self):
        result = redact_value("email", None)
        self.assertIsNone(result)

    def test_empty_string_preserved(self):
        result = redact_value("email", "")
        self.assertEqual(result, "")

    def test_cv_raw_always_redacted(self):
        # cv_raw is in _SENSITIVE_FIELD_NAMES — always fully redacted (CVs contain PII)
        result = redact_value("cv_raw", "A" * 200)
        self.assertEqual(result, "[REDACTED]")

    def test_cv_raw_short_also_redacted(self):
        # Even short cv_raw values are redacted for safety
        result = redact_value("cv_raw", "Python developer with 5 years experience")
        self.assertEqual(result, "[REDACTED]")

    def test_blob_field_cover_letter_truncated(self):
        # cover_letter_body is in both SENSITIVE and BLOB — sensitive wins → REDACTED
        result = redact_value("cover_letter_body", "C" * 200)
        self.assertEqual(result, "[REDACTED]")

    def test_numeric_value_unchanged(self):
        result = redact_value("score", 0.87)
        self.assertEqual(result, 0.87)

    def test_bool_value_unchanged(self):
        result = redact_value("active", True)
        self.assertTrue(result)

    def test_safe_field_with_email_in_content(self):
        result = redact_value("notes", "Contact alice@example.com")
        self.assertNotIn("alice@example.com", result)
        self.assertIn("[EMAIL]", result)


class TestRedactDict(unittest.TestCase):

    def test_email_key_redacted(self):
        d = redact_dict({"email": "bob@test.com", "name": "Bob"})
        self.assertEqual(d["email"], "[REDACTED]")
        self.assertEqual(d["name"], "Bob")

    def test_nested_email_redacted(self):
        d = redact_dict({"user": {"email": "carol@test.com", "score": 0.9}})
        self.assertEqual(d["user"]["email"], "[REDACTED]")
        self.assertEqual(d["user"]["score"], 0.9)

    def test_list_of_strings_redacted(self):
        d = redact_dict({"emails": ["alice@test.com", "bob@test.com"]})
        for item in d["emails"]:
            self.assertNotIn("@test.com", item)

    def test_safe_dict_unchanged(self):
        d = {"score": 0.9, "bucket": "high_priority", "openings": 5}
        result = redact_dict(d)
        self.assertEqual(result, d)

    def test_depth_limit_respected(self):
        # Build deeply nested dict
        deep = {"a": {}}
        node = deep
        for _ in range(10):
            node["a"] = {"a": {}}
            node = node["a"]
        # Should not raise
        result = redact_dict(deep)
        self.assertIsNotNone(result)

    def test_multiple_sensitive_keys(self):
        d = redact_dict({
            "email": "x@y.com",
            "phone": "0612345678",
            "token": "abc",
            "score": 0.5,
        })
        self.assertEqual(d["email"], "[REDACTED]")
        self.assertEqual(d["phone"], "[REDACTED]")
        self.assertEqual(d["token"], "[REDACTED]")
        self.assertEqual(d["score"], 0.5)


class TestRedactJsonStr(unittest.TestCase):

    def test_json_dict_redacted(self):
        import json
        payload = json.dumps({"email": "secret@test.com", "count": 3})
        result = redact_json_str(payload)
        d = json.loads(result)
        self.assertEqual(d["email"], "[REDACTED]")
        self.assertEqual(d["count"], 3)

    def test_none_returns_none(self):
        self.assertIsNone(redact_json_str(None))

    def test_invalid_json_text_redacted(self):
        result = redact_json_str("not json - email: alice@test.com")
        self.assertNotIn("alice@test.com", result)


# ---------------------------------------------------------------------------
# Diagnostics log write/read
# ---------------------------------------------------------------------------

def _make_diag_db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    ensure_diagnostics_table(conn)
    return conn


class TestDiagnosticsLog(unittest.TestCase):

    def setUp(self):
        self.conn = _make_diag_db()

    def tearDown(self):
        self.conn.close()
        configure_diagnostics_file_sink(None)

    def test_log_event_returns_row_id(self):
        event = DiagEvent(
            event_type="api_request",
            level="info",
            route="/api/v1/openings",
            user_id=1,
            status="ok",
            duration_ms=12.5,
        )
        row_id = log_event(self.conn, event, auto_create_table=False)
        self.assertIsNotNone(row_id)
        self.assertGreater(row_id, 0)

    def test_event_stored_and_retrievable(self):
        with correlation_context("test-cid"):
            log_event(self.conn, DiagEvent(
                event_type="api_request",
                status="ok",
                user_id=1,
                correlation_id="test-cid",
            ), auto_create_table=False)
        events = list_recent_events(self.conn, correlation_id="test-cid")
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["status"], "ok")

    def test_pii_in_detail_is_redacted_at_write(self):
        log_event(self.conn, DiagEvent(
            event_type="api_request",
            status="ok",
            user_id=1,
            detail={"email": "alice@secret.com", "score": 0.9},
        ), auto_create_table=False)
        events = list_recent_events(self.conn, limit=1)
        detail = events[0]["detail"]
        self.assertNotIn("alice@secret.com", str(detail))
        self.assertEqual(detail["email"], "[REDACTED]")
        self.assertEqual(detail["score"], 0.9)

    def test_filter_by_user_id(self):
        log_event(self.conn, DiagEvent(event_type="api_request", user_id=1, status="ok"), auto_create_table=False)
        log_event(self.conn, DiagEvent(event_type="api_request", user_id=2, status="ok"), auto_create_table=False)
        events_u1 = list_recent_events(self.conn, user_id=1)
        events_u2 = list_recent_events(self.conn, user_id=2)
        self.assertEqual(len(events_u1), 1)
        self.assertEqual(len(events_u2), 1)

    def test_filter_by_level(self):
        log_event(self.conn, DiagEvent(event_type="system", level="error", status="error"), auto_create_table=False)
        log_event(self.conn, DiagEvent(event_type="system", level="info", status="ok"), auto_create_table=False)
        errors = list_recent_events(self.conn, level="error")
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0]["level"], "error")

    def test_filter_by_event_type(self):
        log_event(self.conn, DiagEvent(event_type="auth_event", status="ok"), auto_create_table=False)
        log_event(self.conn, DiagEvent(event_type="api_request", status="ok"), auto_create_table=False)
        auth_events = list_recent_events(self.conn, event_type="auth_event")
        self.assertEqual(len(auth_events), 1)

    def test_limit_respected(self):
        for i in range(20):
            log_event(self.conn, DiagEvent(event_type="system", status="ok"), auto_create_table=False)
        events = list_recent_events(self.conn, limit=5)
        self.assertEqual(len(events), 5)

    def test_correlation_id_auto_set(self):
        with correlation_context("auto-test"):
            event = DiagEvent(event_type="system", status="ok")
            # correlation_id should be auto-set in __post_init__
            self.assertEqual(event.correlation_id, "auto-test")

    def test_error_event_stores_class_and_summary(self):
        log_event(self.conn, DiagEvent(
            event_type="api_error",
            level="error",
            status="error",
            error_class="ValueError",
            error_summary="Invalid request parameter",
        ), auto_create_table=False)
        events = list_recent_events(self.conn, level="error")
        self.assertEqual(events[0]["error_class"], "ValueError")
        self.assertEqual(events[0]["error_summary"], "Invalid request parameter")

    def test_session_token_not_stored(self):
        token = "a" * 50  # long token-like string
        log_event(self.conn, DiagEvent(
            event_type="auth_event",
            status="ok",
            detail={"token": token, "action": "login"},
        ), auto_create_table=False)
        events = list_recent_events(self.conn, event_type="auth_event")
        detail_str = str(events[0]["detail"])
        self.assertNotIn(token, detail_str)

    def test_log_event_can_mirror_to_jsonl_file(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            sink = Path(tmpdir) / "diagnostics.jsonl"
            configure_diagnostics_file_sink(sink)

            row_id = log_event(
                self.conn,
                DiagEvent(
                    event_type="api_request",
                    status="ok",
                    route="/api/v1/test",
                    detail={"email": "secret@example.test", "count": 2},
                ),
                auto_create_table=False,
            )

            self.assertEqual(get_diagnostics_file_sink(), sink.resolve())
            self.assertIsNotNone(row_id)
            self.assertTrue(sink.exists())
            payload = sink.read_text(encoding="utf-8").strip()
            self.assertIn('"route": "/api/v1/test"', payload)
            self.assertNotIn("secret@example.test", payload)


if __name__ == "__main__":
    unittest.main()
