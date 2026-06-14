"""Tests for GDPR data lifecycle and beta launch gates (INIT-0142, 0143)."""

import json
import sqlite3
import unittest

from app.security.gdpr import (
    DATA_CATEGORIES,
    LAWFUL_BASIS,
    DeletionResult,
    UserDataExport,
    delete_user_data,
    export_user_data,
)
from app.beta.launch_gates import (
    BetaReadinessReport,
    GateResult,
    LaunchGate,
    LAUNCH_GATES,
    check_beta_readiness,
)


# ---------------------------------------------------------------------------
# DB fixtures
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
        CREATE TABLE user_profile (
            id INTEGER PRIMARY KEY,
            remote_level TEXT DEFAULT 'any',
            user_id INTEGER DEFAULT 1 REFERENCES users(id)
        );
        CREATE TABLE cv_profile (
            id INTEGER PRIMARY KEY,
            headline TEXT,
            user_id INTEGER DEFAULT 1 REFERENCES users(id)
        );
        CREATE TABLE cv_documents (
            id INTEGER PRIMARY KEY,
            template TEXT DEFAULT 'modern',
            user_id INTEGER DEFAULT 1 REFERENCES users(id)
        );
        CREATE TABLE applications (
            id INTEGER PRIMARY KEY,
            status TEXT DEFAULT 'draft',
            user_id INTEGER DEFAULT 1 REFERENCES users(id)
        );
        CREATE TABLE workflow_runs (
            id INTEGER PRIMARY KEY,
            status TEXT DEFAULT 'pending',
            user_id INTEGER DEFAULT 1 REFERENCES users(id)
        );
        CREATE TABLE user_onboarding (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL UNIQUE REFERENCES users(id),
            step_consent_done INTEGER NOT NULL DEFAULT 0,
            consent_json TEXT,
            wizard_completed_at TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE diagnostics_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            correlation_id TEXT NOT NULL,
            event_type TEXT NOT NULL,
            level TEXT NOT NULL DEFAULT 'info',
            user_id INTEGER,
            route TEXT,
            status TEXT,
            duration_ms REAL,
            error_class TEXT,
            error_summary TEXT,
            detail_json TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE bug_reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            correlation_id TEXT,
            title TEXT NOT NULL,
            description TEXT,
            severity TEXT NOT NULL DEFAULT 'medium',
            route TEXT,
            visible_error TEXT,
            env_json TEXT,
            log_snapshot_json TEXT,
            codex_handoff TEXT,
            status TEXT NOT NULL DEFAULT 'open',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        INSERT INTO users (id, email, display_name) VALUES (1, 'alice@test.com', 'Alice');
        INSERT INTO users (id, email, display_name) VALUES (2, 'bob@test.com', 'Bob');
    """)
    return conn


# ============================================================================
# GDPR Export
# ============================================================================

class TestGDPRExport(unittest.TestCase):

    def setUp(self):
        self.conn = _make_db()
        self.conn.execute("INSERT INTO applications (status, user_id) VALUES ('sent', 1)")
        self.conn.execute("INSERT INTO workflow_runs (status, user_id) VALUES ('done', 1)")
        self.conn.execute("INSERT INTO workflow_runs (status, user_id) VALUES ('done', 1)")

    def tearDown(self):
        self.conn.close()

    def test_returns_user_data_export(self):
        export = export_user_data(self.conn, user_id=1)
        self.assertIsInstance(export, UserDataExport)
        self.assertEqual(export.user_id, 1)

    def test_identity_included(self):
        export = export_user_data(self.conn, user_id=1)
        self.assertIn("identity", export.data_categories)
        self.assertEqual(export.data_categories["identity"]["display_name"], "Alice")

    def test_counts_accurate(self):
        export = export_user_data(self.conn, user_id=1)
        self.assertEqual(export.data_categories["applications_count"], 1)
        self.assertEqual(export.data_categories["workflow_runs_count"], 2)

    def test_data_categories_listed(self):
        export = export_user_data(self.conn, user_id=1)
        self.assertIn("data_categories", export.data_categories)
        self.assertIn("identity", export.data_categories["data_categories"])

    def test_lawful_basis_listed(self):
        export = export_user_data(self.conn, user_id=1)
        self.assertIn("lawful_basis", export.data_categories)

    def test_note_present(self):
        export = export_user_data(self.conn, user_id=1)
        self.assertIsNotNone(export.note)
        self.assertGreater(len(export.note), 0)

    def test_no_token_in_export(self):
        # Insert a session token (should NOT appear in export)
        self.conn.execute(
            "INSERT INTO user_sessions (user_id, token_hash) VALUES (1, 'abc123hash')"
        )
        export = export_user_data(self.conn, user_id=1)
        export_str = json.dumps(export.data_categories)
        self.assertNotIn("abc123hash", export_str)


# ============================================================================
# GDPR Deletion
# ============================================================================

class TestGDPRDeletion(unittest.TestCase):

    def setUp(self):
        self.conn = _make_db()
        self.conn.execute("INSERT INTO applications (status, user_id) VALUES ('sent', 1)")
        self.conn.execute("INSERT INTO workflow_runs (status, user_id) VALUES ('done', 1)")

    def tearDown(self):
        self.conn.close()

    def test_confirm_required(self):
        with self.assertRaises(ValueError) as ctx:
            delete_user_data(self.conn, user_id=1, confirm=False)
        self.assertIn("confirm=True", str(ctx.exception))

    def test_soft_delete_anonymizes(self):
        result = delete_user_data(self.conn, user_id=1, confirm=True, soft_delete=True)
        self.assertTrue(result.anonymized)
        row = self.conn.execute("SELECT email, display_name FROM users WHERE id=1").fetchone()
        self.assertIn("anonymized", row[0])
        self.assertEqual(row[1], "[deleted]")

    def test_soft_delete_clears_owned_rows(self):
        delete_user_data(self.conn, user_id=1, confirm=True, soft_delete=True)
        apps = self.conn.execute("SELECT COUNT(*) FROM applications WHERE user_id=1").fetchone()[0]
        self.assertEqual(apps, 0)

    def test_hard_delete_removes_user(self):
        delete_user_data(self.conn, user_id=1, confirm=True, soft_delete=False)
        row = self.conn.execute("SELECT id FROM users WHERE id=1").fetchone()
        self.assertIsNone(row)

    def test_hard_delete_clears_applications(self):
        delete_user_data(self.conn, user_id=1, confirm=True, soft_delete=False)
        apps = self.conn.execute("SELECT COUNT(*) FROM applications").fetchone()[0]
        self.assertEqual(apps, 0)

    def test_other_user_not_affected(self):
        delete_user_data(self.conn, user_id=1, confirm=True, soft_delete=False)
        row = self.conn.execute("SELECT id FROM users WHERE id=2").fetchone()
        self.assertIsNotNone(row, "User 2 should not be deleted")

    def test_returns_deletion_result(self):
        result = delete_user_data(self.conn, user_id=1, confirm=True, soft_delete=True)
        self.assertIsInstance(result, DeletionResult)
        self.assertEqual(result.user_id, 1)
        self.assertIsNotNone(result.deleted_at)


# ============================================================================
# Beta Launch Gates
# ============================================================================

class TestLaunchGates(unittest.TestCase):

    def setUp(self):
        self.conn = _make_db()

    def tearDown(self):
        self.conn.close()

    def test_ready_when_all_blocking_pass(self):
        report = check_beta_readiness(self.conn)
        blocking_failures = report.blocking_failures
        if blocking_failures:
            names = [g.gate.name for g in blocking_failures]
            reasons = [g.reason for g in blocking_failures]
            self.fail(f"Blocking gates failed: {list(zip(names, reasons))}")
        self.assertTrue(report.ready_for_testers)

    def test_not_ready_without_db(self):
        report = check_beta_readiness(connection=None)
        self.assertFalse(report.ready_for_testers)
        # DB-level gates should fail without a connection
        db_gates = [g for g in report.failed_gates if g.gate.name == "user_accounts"]
        self.assertTrue(len(db_gates) > 0)

    def test_report_has_checked_at(self):
        report = check_beta_readiness(self.conn)
        self.assertIsNotNone(report.checked_at)
        self.assertGreater(len(report.checked_at), 10)

    def test_to_dict_structure(self):
        report = check_beta_readiness(self.conn)
        d = report.to_dict()
        self.assertIn("ready_for_testers", d)
        self.assertIn("blocking_failures", d)
        self.assertIn("passed", d)
        self.assertIn("failed", d)

    def test_inference_gate_not_blocking(self):
        inference_gate = next(
            (g for g in LAUNCH_GATES if g.name == "inference_available"), None
        )
        self.assertIsNotNone(inference_gate)
        self.assertFalse(inference_gate.blocking)

    def test_auth_gates_blocking(self):
        for gate in LAUNCH_GATES:
            if gate.category == "auth":
                self.assertTrue(gate.blocking, f"{gate.name} should be blocking")

    def test_gdpr_gates_blocking(self):
        for gate in LAUNCH_GATES:
            if gate.category == "legal":
                self.assertTrue(gate.blocking, f"{gate.name} should be blocking")

    def test_gate_categories_covered(self):
        categories = {g.category for g in LAUNCH_GATES}
        self.assertIn("auth", categories)
        self.assertIn("isolation", categories)
        self.assertIn("observability", categories)
        self.assertIn("legal", categories)
        self.assertIn("ux", categories)

    def test_data_inventory_complete(self):
        self.assertIn("identity", DATA_CATEGORIES)
        self.assertIn("job_search_profile", DATA_CATEGORIES)
        self.assertIn("sessions", DATA_CATEGORIES)
        self.assertIn("telemetry", DATA_CATEGORIES)

    def test_lawful_basis_all_categories(self):
        for cat in DATA_CATEGORIES:
            self.assertIn(cat, LAWFUL_BASIS, f"No lawful basis for {cat}")


if __name__ == "__main__":
    unittest.main()
