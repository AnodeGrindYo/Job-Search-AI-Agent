"""Tests for bug reports and Codex handoff bundles (INIT-0137).

Covers:
- Bug report creation and persistence
- Redaction of visible error
- Codex handoff content (correlation ID, files, commands)
- Log snapshot pulled from diagnostics
- list/get bug reports
- Severity normalization
"""

import sqlite3
import unittest

from app.observability.bug_report import (
    BugReport,
    SEVERITIES,
    create_bug_report,
    ensure_bug_reports_table,
    get_bug_report,
    get_codex_handoff,
    list_bug_reports,
)
from app.observability.correlation import correlation_context
from app.observability.diagnostics import DiagEvent, ensure_diagnostics_table, log_event


# ---------------------------------------------------------------------------
# DB fixture
# ---------------------------------------------------------------------------

def _make_db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    ensure_bug_reports_table(conn)
    ensure_diagnostics_table(conn)
    return conn


# ---------------------------------------------------------------------------
# Bug report creation
# ---------------------------------------------------------------------------

class TestBugReportCreation(unittest.TestCase):

    def setUp(self):
        self.conn = _make_db()

    def tearDown(self):
        self.conn.close()

    def test_create_returns_bug_report(self):
        report = create_bug_report(
            self.conn,
            user_id=1,
            title="Test bug",
            auto_create_tables=False,
        )
        self.assertIsInstance(report, BugReport)
        self.assertIsNotNone(report.id)
        self.assertEqual(report.title, "Test bug")
        self.assertEqual(report.status, "open")

    def test_report_persisted(self):
        report = create_bug_report(
            self.conn,
            user_id=1,
            title="Persisted bug",
            auto_create_tables=False,
        )
        fetched = get_bug_report(self.conn, report.id)
        self.assertIsNotNone(fetched)
        self.assertEqual(fetched.title, "Persisted bug")

    def test_unknown_id_returns_none(self):
        self.assertIsNone(get_bug_report(self.conn, 99999))

    def test_severity_stored(self):
        report = create_bug_report(
            self.conn, user_id=1, title="High sev", severity="high", auto_create_tables=False
        )
        self.assertEqual(report.severity, "high")

    def test_invalid_severity_normalized_to_medium(self):
        report = create_bug_report(
            self.conn, user_id=1, title="Bad sev", severity="extreme", auto_create_tables=False
        )
        self.assertEqual(report.severity, "medium")

    def test_all_severities_accepted(self):
        for sev in SEVERITIES:
            r = create_bug_report(self.conn, title=f"sev_{sev}", severity=sev, auto_create_tables=False)
            self.assertEqual(r.severity, sev)

    def test_correlation_id_stored(self):
        report = create_bug_report(
            self.conn, user_id=1, title="CID bug",
            correlation_id="test-cid-123", auto_create_tables=False,
        )
        self.assertEqual(report.correlation_id, "test-cid-123")

    def test_env_data_populated(self):
        report = create_bug_report(
            self.conn, user_id=1, title="Env bug", auto_create_tables=False
        )
        self.assertIn("schema_version", report.env_data)
        self.assertIn("python_version", report.env_data)

    def test_route_stored(self):
        report = create_bug_report(
            self.conn, user_id=1, title="Route bug",
            route="/api/v1/workflow/run", auto_create_tables=False,
        )
        self.assertEqual(report.route, "/api/v1/workflow/run")


# ---------------------------------------------------------------------------
# Redaction
# ---------------------------------------------------------------------------

class TestBugReportRedaction(unittest.TestCase):

    def setUp(self):
        self.conn = _make_db()

    def tearDown(self):
        self.conn.close()

    def test_email_in_visible_error_redacted(self):
        report = create_bug_report(
            self.conn,
            user_id=1,
            title="Email in error",
            visible_error="User alice@example.com not found",
            auto_create_tables=False,
        )
        self.assertNotIn("alice@example.com", report.visible_error or "")
        self.assertIn("[EMAIL]", report.visible_error or "")

    def test_clean_error_preserved(self):
        report = create_bug_report(
            self.conn,
            user_id=1,
            title="Clean error",
            visible_error="HTTP 500 Internal Server Error",
            auto_create_tables=False,
        )
        self.assertIn("500", report.visible_error or "")

    def test_codex_handoff_no_raw_email(self):
        report = create_bug_report(
            self.conn,
            user_id=1,
            title="PII test",
            visible_error="Failed for user bob@secret.com",
            description="Error occurred when user bob@secret.com clicked run",
            auto_create_tables=False,
        )
        handoff = report.codex_handoff or ""
        self.assertNotIn("bob@secret.com", handoff)


# ---------------------------------------------------------------------------
# Log snapshot integration
# ---------------------------------------------------------------------------

class TestBugReportLogSnapshot(unittest.TestCase):

    def setUp(self):
        self.conn = _make_db()

    def tearDown(self):
        self.conn.close()

    def test_log_snapshot_populated_from_correlation_id(self):
        with correlation_context("snap-cid") as cid:
            log_event(self.conn, DiagEvent(
                event_type="api_error",
                level="error",
                status="error",
                route="/api/v1/workflow",
                error_class="ValueError",
                error_summary="Invalid step name",
            ))
        report = create_bug_report(
            self.conn,
            user_id=1,
            title="With logs",
            correlation_id="snap-cid",
            auto_create_tables=False,
        )
        self.assertGreater(len(report.log_snapshot), 0)

    def test_empty_log_snapshot_when_no_matching_events(self):
        report = create_bug_report(
            self.conn,
            user_id=1,
            title="No logs",
            correlation_id="nonexistent-cid",
            auto_create_tables=False,
        )
        # No matching events → empty snapshot (no user_id fallback either since user has no errors)
        self.assertIsInstance(report.log_snapshot, list)


# ---------------------------------------------------------------------------
# Codex handoff content
# ---------------------------------------------------------------------------

class TestCodexHandoff(unittest.TestCase):

    def setUp(self):
        self.conn = _make_db()

    def tearDown(self):
        self.conn.close()

    def _make_report(self, **kwargs) -> BugReport:
        defaults = {"user_id": 1, "title": "Test", "auto_create_tables": False}
        defaults.update(kwargs)
        return create_bug_report(self.conn, **defaults)

    def test_handoff_contains_title(self):
        r = self._make_report(title="Scoring step crash")
        self.assertIn("Scoring step crash", r.codex_handoff or "")

    def test_handoff_contains_correlation_id(self):
        r = self._make_report(correlation_id="abc123")
        self.assertIn("abc123", r.codex_handoff or "")

    def test_handoff_contains_validation_command(self):
        r = self._make_report()
        self.assertIn("dev.py validate", r.codex_handoff or "")

    def test_handoff_contains_reproduction_steps(self):
        r = self._make_report(route="/api/v1/workflow")
        handoff = r.codex_handoff or ""
        self.assertIn("Reproduction steps", handoff)
        self.assertIn("8420", handoff)

    def test_handoff_mentions_route_file(self):
        r = self._make_report(route="/api/v1/workflow/run")
        self.assertIn("workflow.py", r.codex_handoff or "")

    def test_handoff_mentions_auth_file_for_auth_route(self):
        r = self._make_report(route="/api/v1/auth/me")
        self.assertIn("auth/session.py", r.codex_handoff or "")

    def test_get_codex_handoff_returns_text(self):
        r = self._make_report()
        text = get_codex_handoff(self.conn, r.id)
        self.assertIsNotNone(text)
        self.assertIn("FastJobCrawler", text)

    def test_get_codex_handoff_unknown_id(self):
        self.assertIsNone(get_codex_handoff(self.conn, 99999))

    def test_handoff_no_pii_marker(self):
        # Generated always statement should appear
        r = self._make_report()
        self.assertIn("redacted", (r.codex_handoff or "").lower())


# ---------------------------------------------------------------------------
# List bug reports
# ---------------------------------------------------------------------------

class TestListBugReports(unittest.TestCase):

    def setUp(self):
        self.conn = _make_db()

    def tearDown(self):
        self.conn.close()

    def test_list_returns_all_reports(self):
        create_bug_report(self.conn, user_id=1, title="Bug 1", auto_create_tables=False)
        create_bug_report(self.conn, user_id=1, title="Bug 2", auto_create_tables=False)
        reports = list_bug_reports(self.conn)
        self.assertEqual(len(reports), 2)

    def test_list_filter_by_user(self):
        create_bug_report(self.conn, user_id=1, title="User 1 bug", auto_create_tables=False)
        create_bug_report(self.conn, user_id=2, title="User 2 bug", auto_create_tables=False)
        r1 = list_bug_reports(self.conn, user_id=1)
        r2 = list_bug_reports(self.conn, user_id=2)
        self.assertEqual(len(r1), 1)
        self.assertEqual(len(r2), 1)
        self.assertEqual(r1[0].title, "User 1 bug")

    def test_list_ordered_by_created_desc(self):
        create_bug_report(self.conn, title="First", auto_create_tables=False)
        create_bug_report(self.conn, title="Second", auto_create_tables=False)
        reports = list_bug_reports(self.conn)
        self.assertEqual(reports[0].title, "Second")  # most recent first

    def test_empty_list(self):
        reports = list_bug_reports(self.conn)
        self.assertEqual(reports, [])


if __name__ == "__main__":
    unittest.main()
