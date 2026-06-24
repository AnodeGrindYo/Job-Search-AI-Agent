"""Tests for operator/admin console primitives (INIT-0138).

Covers:
- Admin routes reject normal users (authorization boundary)
- Admin actions are audit-logged
- Disable/enable user controls
- Bug report listing
- Funnel metrics
"""

import sqlite3
import unittest
from unittest.mock import MagicMock, patch

from app.auth.session import AuthUser
from app.db.persistence.users import create_user, get_user_by_id, create_session
from app.observability.bug_report import create_bug_report, ensure_bug_reports_table
from app.observability.diagnostics import ensure_diagnostics_table, list_recent_events
from app.observability.telemetry import TelemetryEvent, emit, query_behavior_summary
from app.usage.ledger import record_llm_usage
from app.server.routes.admin_console import (
    _audit,
    AdminCreateSessionPayload,
    AdminUserUpdatePayload,
    admin_create_user_session,
    admin_disable_user,
    admin_enable_user,
    admin_list_user_sessions,
    admin_list_bug_reports,
    admin_list_users,
    admin_revoke_user_sessions,
    admin_revoke_single_user_session,
    admin_update_user,
    admin_user_data_inventory,
    admin_user_activity,
    admin_funnel_metrics,
)


# ---------------------------------------------------------------------------
# In-memory DB fixture
# ---------------------------------------------------------------------------

def _make_db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.executescript("""
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL UNIQUE,
            display_name TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'active',
            is_admin INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE user_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            token_hash TEXT NOT NULL UNIQUE,
            label TEXT,
            expires_at TEXT,
            revoked INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE llm_usage (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            model TEXT NOT NULL,
            operation TEXT,
            prompt_tokens INTEGER NOT NULL DEFAULT 0,
            completion_tokens INTEGER NOT NULL DEFAULT 0,
            total_tokens INTEGER NOT NULL DEFAULT 0,
            is_synthetic INTEGER NOT NULL DEFAULT 0,
            correlation_id TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
    """)
    ensure_diagnostics_table(conn)
    ensure_bug_reports_table(conn)
    return conn


def _make_request(db) -> MagicMock:
    req = MagicMock()
    req.state.db = db
    return req


def _admin_user(user_id: int = 1) -> AuthUser:
    return AuthUser(
        id=user_id, email="admin@test.com", display_name="Admin",
        is_admin=True, is_local_dev=False,
    )


def _normal_user(user_id: int = 2) -> AuthUser:
    return AuthUser(
        id=user_id, email="user@test.com", display_name="User",
        is_admin=False, is_local_dev=False,
    )


# ---------------------------------------------------------------------------
# Authorization boundary
# ---------------------------------------------------------------------------

class TestAdminAuthorization(unittest.TestCase):
    """Verify require_admin raises 403 for non-admin users.

    The actual FastAPI dependency enforcement is tested via the dependency
    itself (require_admin raises HTTPException 403). Here we verify the
    dependency logic directly.
    """

    def test_require_admin_raises_for_non_admin(self):
        from fastapi import HTTPException
        from app.auth.session import require_admin
        normal = _normal_user()
        with self.assertRaises(HTTPException) as ctx:
            require_admin(user=normal)
        self.assertEqual(ctx.exception.status_code, 403)

    def test_require_admin_passes_for_admin(self):
        from app.auth.session import require_admin
        admin = _admin_user()
        result = require_admin(user=admin)
        self.assertEqual(result.id, admin.id)

    def test_local_dev_user_not_admin_by_default(self):
        from fastapi import HTTPException
        from app.auth.session import require_admin
        local_non_admin = AuthUser(
            id=1, email="dev@local", display_name="Dev",
            is_admin=False, is_local_dev=True,
        )
        with self.assertRaises(HTTPException) as ctx:
            require_admin(user=local_non_admin)
        self.assertEqual(ctx.exception.status_code, 403)


# ---------------------------------------------------------------------------
# Audit logging
# ---------------------------------------------------------------------------

class TestAuditLogging(unittest.TestCase):

    def setUp(self):
        self.conn = _make_db()
        self.admin = _admin_user()

    def tearDown(self):
        self.conn.close()

    def test_audit_writes_event(self):
        _audit(self.conn, self.admin, "test_action")
        events = list_recent_events(self.conn, event_type="auth_event")
        self.assertEqual(len(events), 1)

    def test_audit_records_action_name(self):
        _audit(self.conn, self.admin, "list_users")
        events = list_recent_events(self.conn, event_type="auth_event")
        detail = events[0]["detail"]
        self.assertEqual(detail["admin_action"], "list_users")

    def test_audit_records_admin_user_id(self):
        _audit(self.conn, self.admin, "disable_user", {"target_user_id": 2})
        events = list_recent_events(self.conn, event_type="auth_event")
        detail = events[0]["detail"]
        self.assertEqual(detail["admin_user_id"], self.admin.id)
        self.assertEqual(detail["target_user_id"], 2)

    def test_audit_with_detail(self):
        _audit(self.conn, self.admin, "export_diagnostics", {"events_count": 42})
        events = list_recent_events(self.conn, event_type="auth_event")
        self.assertEqual(events[0]["detail"]["events_count"], 42)


# ---------------------------------------------------------------------------
# User management
# ---------------------------------------------------------------------------

class TestAdminUserManagement(unittest.TestCase):

    def setUp(self):
        self.conn = _make_db()
        self.admin = _admin_user(1)
        # Insert admin and normal user
        self.conn.execute(
            "INSERT INTO users (id, email, display_name, status, is_admin) "
            "VALUES (1, 'admin@test.com', 'Admin', 'active', 1)"
        )
        self.conn.execute(
            "INSERT INTO users (id, email, display_name, status, is_admin) "
            "VALUES (2, 'user@test.com', 'Bob', 'active', 0)"
        )

    def tearDown(self):
        self.conn.close()

    def test_list_users_returns_all(self):
        req = _make_request(self.conn)
        result = admin_list_users(req, connection=self.conn, admin=self.admin)
        self.assertEqual(len(result), 2)

    def test_list_users_exposes_email_for_admin_management(self):
        req = _make_request(self.conn)
        result = admin_list_users(req, connection=self.conn, admin=self.admin)
        for user in result:
            self.assertIn("email", user)

    def test_list_users_has_required_fields(self):
        req = _make_request(self.conn)
        result = admin_list_users(req, connection=self.conn, admin=self.admin)
        for user in result:
            self.assertIn("user_id", user)
            self.assertIn("email", user)
            self.assertIn("display_name", user)
            self.assertIn("status", user)
            self.assertIn("sessions_count", user)

    def test_update_user_changes_display_name(self):
        req = _make_request(self.conn)
        result = admin_update_user(
            2,
            AdminUserUpdatePayload(display_name="Robert"),
            req,
            connection=self.conn,
            admin=self.admin,
        )
        self.assertEqual(result["display_name"], "Robert")
        self.assertEqual(get_user_by_id(self.conn, 2).display_name, "Robert")

    def test_create_user_session_returns_token_once(self):
        req = _make_request(self.conn)
        result = admin_create_user_session(
            2,
            AdminCreateSessionPayload(label="console"),
            req,
            connection=self.conn,
            admin=self.admin,
        )
        self.assertIn("token", result)
        self.assertEqual(result["user_id"], 2)

    def test_list_user_sessions_never_exposes_raw_token(self):
        req = _make_request(self.conn)
        raw_token, session = create_session(self.conn, 2, label="browser")
        result = admin_list_user_sessions(2, req, connection=self.conn, admin=self.admin)
        self.assertEqual(result["sessions"][0]["session_id"], session.id)
        self.assertNotIn(raw_token, str(result))
        self.assertIn("token_fingerprint", result["sessions"][0])

    def test_revoke_single_user_session(self):
        req = _make_request(self.conn)
        raw_token, session = create_session(self.conn, 2, label="browser")
        result = admin_revoke_single_user_session(
            2,
            session.id,
            req,
            connection=self.conn,
            admin=self.admin,
        )
        self.assertTrue(result["revoked"])
        from app.db.persistence.users import get_session_by_token
        self.assertTrue(get_session_by_token(self.conn, raw_token).revoked)

    def test_user_data_inventory_counts_user_owned_tables(self):
        self.conn.execute(
            "CREATE TABLE applications (id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, status TEXT);"
        )
        self.conn.execute("INSERT INTO applications (user_id, status) VALUES (2, 'draft');")
        req = _make_request(self.conn)
        result = admin_user_data_inventory(2, req, connection=self.conn, admin=self.admin)
        self.assertEqual(result["total_rows"], 1)
        self.assertIn({"table": "applications", "rows": 1}, result["tables"])

    def test_disable_user_suspends_account(self):
        req = _make_request(self.conn)
        admin_disable_user(2, req, connection=self.conn, admin=self.admin)
        row = self.conn.execute("SELECT status FROM users WHERE id=2").fetchone()
        self.assertEqual(row[0], "suspended")

    def test_disable_user_returns_correct_status(self):
        req = _make_request(self.conn)
        result = admin_disable_user(2, req, connection=self.conn, admin=self.admin)
        self.assertEqual(result["status"], "suspended")
        self.assertTrue(result["sessions_revoked"])

    def test_cannot_disable_own_account(self):
        from fastapi import HTTPException
        req = _make_request(self.conn)
        with self.assertRaises(HTTPException) as ctx:
            admin_disable_user(1, req, connection=self.conn, admin=self.admin)  # admin.id == 1
        self.assertEqual(ctx.exception.status_code, 400)

    def test_disable_nonexistent_user_raises_404(self):
        from fastapi import HTTPException
        req = _make_request(self.conn)
        with self.assertRaises(HTTPException) as ctx:
            admin_disable_user(999, req, connection=self.conn, admin=self.admin)
        self.assertEqual(ctx.exception.status_code, 404)

    def test_enable_user_restores_active(self):
        self.conn.execute("UPDATE users SET status='suspended' WHERE id=2")
        req = _make_request(self.conn)
        admin_enable_user(2, req, connection=self.conn, admin=self.admin)
        row = self.conn.execute("SELECT status FROM users WHERE id=2").fetchone()
        self.assertEqual(row[0], "active")

    def test_revoke_sessions_audited(self):
        req = _make_request(self.conn)
        admin_revoke_user_sessions(2, req, connection=self.conn, admin=self.admin)
        events = list_recent_events(self.conn, event_type="auth_event")
        actions = [e["detail"].get("admin_action") for e in events]
        self.assertIn("revoke_sessions", actions)

    def test_user_activity_returns_funnel_and_usage_without_email(self):
        emit(self.conn, user_id=2, event=TelemetryEvent.WORKFLOW_STARTED, is_consented=True)
        emit(self.conn, user_id=2, event="ui.page_view", is_consented=True, properties={"path": "/cv"})
        emit(self.conn, user_id=2, event="ui.action", is_consented=True, properties={"target": "Importer"})
        record_llm_usage(
            self.conn,
            user_id=2,
            model="qwen3.5",
            prompt_tokens=100,
            completion_tokens=25,
        )
        req = _make_request(self.conn)
        result = admin_user_activity(2, req, connection=self.conn, admin=self.admin)

        self.assertEqual(result["user"]["user_id"], 2)
        self.assertNotIn("email", result["user"])
        self.assertEqual(result["funnel"]["workflows_started"], 1)
        self.assertEqual(result["usage"]["totals"]["total_tokens"], 125)
        self.assertEqual(result["behavior"]["totals"]["page_views"], 1)
        self.assertEqual(result["behavior"]["totals"]["actions"], 1)
        self.assertEqual(result["recent_events"][0]["user_id"], 2)
        self.assertIn("workflow.started", result["event_counts"])

    def test_behavior_summary_counts_pages_and_actions(self):
        emit(self.conn, user_id=2, event="ui.page_view", is_consented=True, properties={"path": "/cv"})
        emit(self.conn, user_id=2, event="ui.page_view", is_consented=True, properties={"path": "/cv"})
        emit(self.conn, user_id=2, event="ui.navigation", is_consented=True, properties={"target": "Assistant"})

        result = query_behavior_summary(self.conn)

        self.assertEqual(result["totals"]["page_views"], 2)
        self.assertEqual(result["totals"]["actions"], 1)
        self.assertEqual(result["top_pages"][0], {"path": "/cv", "events": 2})


# ---------------------------------------------------------------------------
# Bug reports listing
# ---------------------------------------------------------------------------

class TestAdminBugReports(unittest.TestCase):

    def setUp(self):
        self.conn = _make_db()
        self.admin = _admin_user(1)
        self.conn.execute(
            "INSERT INTO users (id, email, display_name) VALUES (1, 'admin@test.com', 'Admin')"
        )
        create_bug_report(self.conn, user_id=1, title="Bug A", severity="high", auto_create_tables=False)
        create_bug_report(self.conn, user_id=1, title="Bug B", severity="low", auto_create_tables=False)

    def tearDown(self):
        self.conn.close()

    def test_list_bug_reports_returns_all(self):
        req = _make_request(self.conn)
        result = admin_list_bug_reports(req, connection=self.conn, admin=self.admin, status_filter=None, limit=50)
        self.assertEqual(len(result), 2)

    def test_list_bug_reports_fields(self):
        req = _make_request(self.conn)
        result = admin_list_bug_reports(req, connection=self.conn, admin=self.admin, status_filter=None, limit=50)
        for r in result:
            self.assertIn("id", r)
            self.assertIn("title", r)
            self.assertIn("severity", r)
            self.assertIn("status", r)

    def test_list_bug_reports_audited(self):
        req = _make_request(self.conn)
        admin_list_bug_reports(req, connection=self.conn, admin=self.admin, status_filter=None, limit=50)
        events = list_recent_events(self.conn, event_type="auth_event")
        actions = [e["detail"].get("admin_action") for e in events]
        self.assertIn("list_bug_reports", actions)


# ---------------------------------------------------------------------------
# Funnel metrics
# ---------------------------------------------------------------------------

class TestAdminFunnel(unittest.TestCase):

    def setUp(self):
        self.conn = _make_db()
        self.admin = _admin_user(1)
        self.conn.execute(
            "INSERT INTO users (id, email, display_name) VALUES (1, 'admin@test.com', 'Admin')"
        )
        emit(self.conn, user_id=1, event=TelemetryEvent.WORKFLOW_STARTED, is_consented=True)
        emit(self.conn, user_id=1, event=TelemetryEvent.WORKFLOW_COMPLETED, is_consented=True)
        emit(self.conn, user_id=1, event=TelemetryEvent.SEND_ATTEMPTED, is_consented=True)

    def tearDown(self):
        self.conn.close()

    def test_funnel_returns_counts(self):
        req = _make_request(self.conn)
        result = admin_funnel_metrics(req, connection=self.conn, admin=self.admin, since=None)
        self.assertEqual(result["workflows_started"], 1)
        self.assertEqual(result["workflows_completed"], 1)
        self.assertEqual(result["sends_attempted"], 1)

    def test_funnel_audited(self):
        req = _make_request(self.conn)
        admin_funnel_metrics(req, connection=self.conn, admin=self.admin, since=None)
        events = list_recent_events(self.conn, event_type="auth_event")
        actions = [e["detail"].get("admin_action") for e in events]
        self.assertIn("view_funnel", actions)


if __name__ == "__main__":
    unittest.main()
