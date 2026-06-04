"""Tests for live_action_audit_log table and persistence helper (INIT-0153-D)."""

from __future__ import annotations

import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from app.db.bootstrap import bootstrap_database, connect_database


def _make_db() -> tuple[Path, sqlite3.Connection]:
    tmp = tempfile.mkdtemp(prefix="fjc_audit_test_")
    db_path = Path(tmp) / "test.sqlite3"
    bootstrap_database(db_path)
    conn = connect_database(db_path)
    return db_path, conn


class LiveActionAuditSchemaTests(unittest.TestCase):
    """Schema/bootstrap: table and indexes must exist after bootstrap."""

    def setUp(self) -> None:
        self._db_path, self.conn = _make_db()

    def tearDown(self) -> None:
        self.conn.close()
        import shutil
        shutil.rmtree(self._db_path.parent, ignore_errors=True)

    def test_table_exists_after_bootstrap(self) -> None:
        row = self.conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='live_action_audit_log';"
        ).fetchone()
        self.assertIsNotNone(row)

    def test_required_indexes_exist(self) -> None:
        rows = self.conn.execute(
            """
            SELECT name FROM sqlite_master
            WHERE type='index' AND tbl_name='live_action_audit_log';
            """
        ).fetchall()
        index_names = {row[0] for row in rows}
        self.assertIn("idx_live_action_audit_log_user_id", index_names)
        self.assertIn("idx_live_action_audit_log_action_type", index_names)
        self.assertIn("idx_live_action_audit_log_created_at", index_names)
        self.assertIn("idx_live_action_audit_log_user_action_created", index_names)

    def test_migration_on_db_missing_table(self) -> None:
        """Re-bootstrap a DB with the audit table dropped recreates it."""
        self.conn.execute("DROP TABLE IF EXISTS live_action_audit_log;")
        self.conn.execute("PRAGMA user_version = 0;")
        self.conn.commit()
        self.conn.close()

        bootstrap_database(self._db_path)

        self.conn = connect_database(self._db_path)
        row = self.conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='live_action_audit_log';"
        ).fetchone()
        self.assertIsNotNone(row)


class LiveActionAuditInsertTests(unittest.TestCase):
    """Persistence helper: insert and retrieve audit rows."""

    def setUp(self) -> None:
        self._db_path, self.conn = _make_db()
        from app.db.persistence.live_action_audit import (
            record_live_action_attempt,
            list_live_action_audit_entries,
        )
        self.record = record_live_action_attempt
        self.list_entries = list_live_action_audit_entries

    def tearDown(self) -> None:
        self.conn.close()
        import shutil
        shutil.rmtree(self._db_path.parent, ignore_errors=True)

    def test_insert_allowed_live_action(self) -> None:
        row_id = self.record(
            self.conn,
            user_id=1,
            action_type="application_email_send",
            dry_run=False,
            allowed=True,
            status="completed",
            target_type="application",
            target_id="42",
            consent_key="send_permission",
            consent_value=True,
        )
        self.conn.commit()
        self.assertGreater(row_id, 0)

        entries = self.list_entries(self.conn, user_id=1)
        self.assertEqual(len(entries), 1)
        e = entries[0]
        self.assertEqual(e["action_type"], "application_email_send")
        self.assertFalse(e["dry_run"])
        self.assertTrue(e["allowed"])
        self.assertEqual(e["status"], "completed")
        self.assertEqual(e["target_type"], "application")
        self.assertEqual(e["target_id"], "42")
        self.assertEqual(e["consent_key"], "send_permission")
        self.assertTrue(e["consent_value"])

    def test_insert_blocked_live_action(self) -> None:
        self.record(
            self.conn,
            user_id=1,
            action_type="application_email_send",
            dry_run=False,
            allowed=False,
            status="blocked",
            consent_key="send_permission",
            consent_value=False,
            error_code="SEND_CONSENT_REQUIRED",
            error_detail="send_permission not granted",
        )
        self.conn.commit()

        entries = self.list_entries(self.conn, user_id=1)
        self.assertEqual(len(entries), 1)
        e = entries[0]
        self.assertFalse(e["allowed"])
        self.assertEqual(e["status"], "blocked")
        self.assertEqual(e["error_code"], "SEND_CONSENT_REQUIRED")
        self.assertFalse(e["consent_value"])

    def test_insert_dry_run_action(self) -> None:
        self.record(
            self.conn,
            user_id=1,
            action_type="application_email_send",
            dry_run=True,
            allowed=True,
            status="completed",
        )
        self.conn.commit()

        entries = self.list_entries(self.conn, user_id=1)
        self.assertEqual(len(entries), 1)
        self.assertTrue(entries[0]["dry_run"])
        self.assertTrue(entries[0]["allowed"])

    def test_metadata_json_roundtrip(self) -> None:
        metadata = {"application_id": 7, "channel": "email", "notes": "test"}
        self.record(
            self.conn,
            user_id=1,
            action_type="application_email_send",
            dry_run=False,
            allowed=True,
            status="completed",
            metadata=metadata,
        )
        self.conn.commit()

        entries = self.list_entries(self.conn, user_id=1)
        stored = json.loads(entries[0]["metadata_json"])
        self.assertEqual(stored["application_id"], 7)
        self.assertEqual(stored["channel"], "email")

    def test_default_metadata_is_empty_dict(self) -> None:
        self.record(
            self.conn,
            user_id=1,
            action_type="workflow_start",
            dry_run=False,
            allowed=True,
            status="completed",
        )
        self.conn.commit()

        entries = self.list_entries(self.conn)
        self.assertEqual(entries[0]["metadata_json"], "{}")


class LiveActionAuditFilterTests(unittest.TestCase):
    """Filter behavior: user_id and action_type isolation."""

    def setUp(self) -> None:
        self._db_path, self.conn = _make_db()
        from app.db.persistence.live_action_audit import (
            record_live_action_attempt,
            list_live_action_audit_entries,
        )
        self.record = record_live_action_attempt
        self.list_entries = list_live_action_audit_entries

        # user 1 — two rows
        self.record(self.conn, user_id=1, action_type="application_email_send",
                    dry_run=False, allowed=True, status="completed")
        self.record(self.conn, user_id=1, action_type="workflow_start",
                    dry_run=False, allowed=True, status="completed")
        # user 2 — one row
        self.record(self.conn, user_id=2, action_type="application_email_send",
                    dry_run=False, allowed=False, status="blocked",
                    error_code="SEND_CONSENT_REQUIRED")
        self.conn.commit()

    def tearDown(self) -> None:
        self.conn.close()
        import shutil
        shutil.rmtree(self._db_path.parent, ignore_errors=True)

    def test_filter_by_user_id(self) -> None:
        entries_1 = self.list_entries(self.conn, user_id=1)
        entries_2 = self.list_entries(self.conn, user_id=2)
        self.assertEqual(len(entries_1), 2)
        self.assertEqual(len(entries_2), 1)

    def test_user_a_not_in_user_b_filtered_list(self) -> None:
        entries_2 = self.list_entries(self.conn, user_id=2)
        for e in entries_2:
            self.assertEqual(e["user_id"], 2)

    def test_filter_by_action_type(self) -> None:
        send_entries = self.list_entries(self.conn, action_type="application_email_send")
        self.assertEqual(len(send_entries), 2)
        for e in send_entries:
            self.assertEqual(e["action_type"], "application_email_send")

    def test_filter_by_user_id_and_action_type(self) -> None:
        entries = self.list_entries(
            self.conn,
            user_id=1,
            action_type="application_email_send",
        )
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["user_id"], 1)
        self.assertEqual(entries[0]["action_type"], "application_email_send")

    def test_unfiltered_returns_all_rows(self) -> None:
        all_entries = self.list_entries(self.conn)
        self.assertEqual(len(all_entries), 3)

    def test_limit_caps_results(self) -> None:
        entries = self.list_entries(self.conn, limit=1)
        self.assertEqual(len(entries), 1)


class LiveActionSafetyAuditIntegrationTests(unittest.TestCase):
    """require_automation_consent and require_send_consent write audit rows when given connection."""

    def setUp(self) -> None:
        self._db_path, self.conn = _make_db()
        import tempfile as _tmp
        self._prefs_root = Path(_tmp.mkdtemp(prefix="fjc_safety_prefs_"))
        self._prefs_dir = self._prefs_root / "game_preferences"
        self._prefs_dir.mkdir(parents=True, exist_ok=True)

        class _FakePaths:
            def __init__(self, data_dir: Path) -> None:
                self.data_dir = data_dir

        class _FakeConfig:
            def __init__(self, data_dir: Path) -> None:
                self.paths = _FakePaths(data_dir)

        self.runtime_config = _FakeConfig(self._prefs_root)
        from app.db.persistence.live_action_audit import list_live_action_audit_entries
        self.list_entries = list_live_action_audit_entries

    def tearDown(self) -> None:
        self.conn.close()
        import shutil
        shutil.rmtree(self._db_path.parent, ignore_errors=True)
        shutil.rmtree(self._prefs_root, ignore_errors=True)

    def _set_automation_permission(self, value: bool, user_id: int = 1) -> None:
        pref_file = self._prefs_dir / f"user_{user_id}.json"
        pref_file.write_text(
            json.dumps({"consent": {"automation_permission": value, "send_permission": False}}),
            encoding="utf-8",
        )

    def _set_send_permission(self, value: bool, user_id: int = 1) -> None:
        pref_file = self._prefs_dir / f"user_{user_id}.json"
        pref_file.write_text(
            json.dumps({"consent": {"automation_permission": True, "send_permission": value}}),
            encoding="utf-8",
        )

    # ------------------------------------------------------------------
    # require_automation_consent
    # ------------------------------------------------------------------

    def test_automation_blocked_writes_audit_row(self) -> None:
        from app.server.services.live_action_safety import require_automation_consent
        from fastapi import HTTPException

        with self.assertRaises(HTTPException) as ctx:
            require_automation_consent(
                self.runtime_config,
                user_id=1,
                dry_run=False,
                connection=self.conn,
                action_type="game_command_scan",
                target_type="game_command",
                target_id="scan",
                metadata={"route": "game.commands.scan"},
            )

        self.assertEqual(ctx.exception.status_code, 403)
        entries = self.list_entries(self.conn, user_id=1)
        self.assertEqual(len(entries), 1)
        e = entries[0]
        self.assertEqual(e["action_type"], "game_command_scan")
        self.assertFalse(e["allowed"])
        self.assertEqual(e["status"], "blocked")
        self.assertEqual(e["consent_key"], "automation_permission")
        self.assertFalse(e["consent_value"])
        self.assertEqual(e["error_code"], "AUTOMATION_CONSENT_REQUIRED")
        self.assertFalse(e["dry_run"])

    def test_automation_allowed_writes_audit_row(self) -> None:
        from app.server.services.live_action_safety import require_automation_consent

        self._set_automation_permission(True)
        require_automation_consent(
            self.runtime_config,
            user_id=1,
            dry_run=False,
            connection=self.conn,
            action_type="game_command_qualify",
            target_type="game_command",
            target_id="qualify",
        )

        entries = self.list_entries(self.conn, user_id=1)
        self.assertEqual(len(entries), 1)
        e = entries[0]
        self.assertEqual(e["action_type"], "game_command_qualify")
        self.assertTrue(e["allowed"])
        self.assertEqual(e["status"], "allowed")
        self.assertTrue(e["consent_value"])
        self.assertFalse(e["dry_run"])

    def test_automation_dry_run_writes_audit_row_with_observed_consent(self) -> None:
        from app.server.services.live_action_safety import require_automation_consent

        # no consent file → consent_value should be False, but allowed=True (dry-run)
        require_automation_consent(
            self.runtime_config,
            user_id=1,
            dry_run=True,
            connection=self.conn,
            action_type="game_command_scan",
            target_type="game_command",
            target_id="scan",
        )

        entries = self.list_entries(self.conn, user_id=1)
        self.assertEqual(len(entries), 1)
        e = entries[0]
        self.assertTrue(e["dry_run"])
        self.assertTrue(e["allowed"])
        self.assertEqual(e["status"], "allowed")
        self.assertFalse(e["consent_value"])  # observed consent was False

    def test_automation_no_connection_no_audit(self) -> None:
        from app.server.services.live_action_safety import require_automation_consent
        from fastapi import HTTPException

        with self.assertRaises(HTTPException):
            require_automation_consent(
                self.runtime_config,
                user_id=1,
                dry_run=False,
            )

        # No connection passed → no audit row written
        entries = self.list_entries(self.conn, user_id=1)
        self.assertEqual(len(entries), 0)

    # ------------------------------------------------------------------
    # require_send_consent
    # ------------------------------------------------------------------

    def test_send_blocked_writes_audit_row(self) -> None:
        from app.server.services.live_action_safety import require_send_consent
        from fastapi import HTTPException

        with self.assertRaises(HTTPException) as ctx:
            require_send_consent(
                self.runtime_config,
                user_id=1,
                dry_run=False,
                connection=self.conn,
                action_type="application_email_send",
                target_type="application",
                target_id="99",
            )

        self.assertEqual(ctx.exception.status_code, 403)
        entries = self.list_entries(self.conn, user_id=1)
        self.assertEqual(len(entries), 1)
        e = entries[0]
        self.assertEqual(e["action_type"], "application_email_send")
        self.assertFalse(e["allowed"])
        self.assertEqual(e["error_code"], "SEND_CONSENT_REQUIRED")
        self.assertFalse(e["consent_value"])

    def test_send_allowed_writes_audit_row(self) -> None:
        from app.server.services.live_action_safety import require_send_consent

        self._set_send_permission(True)
        require_send_consent(
            self.runtime_config,
            user_id=1,
            dry_run=False,
            connection=self.conn,
            action_type="application_email_send",
            target_type="application",
            target_id="42",
        )

        entries = self.list_entries(self.conn, user_id=1)
        self.assertEqual(len(entries), 1)
        e = entries[0]
        self.assertTrue(e["allowed"])
        self.assertEqual(e["status"], "allowed")
        self.assertTrue(e["consent_value"])

    def test_send_no_connection_no_audit(self) -> None:
        from app.server.services.live_action_safety import require_send_consent
        from fastapi import HTTPException

        with self.assertRaises(HTTPException):
            require_send_consent(
                self.runtime_config,
                user_id=1,
                dry_run=False,
            )

        entries = self.list_entries(self.conn, user_id=1)
        self.assertEqual(len(entries), 0)
