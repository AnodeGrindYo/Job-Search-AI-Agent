"""Tests for INIT-0153-H: continuous worker auto-apply consent gate.

Verifies that _run_step_auto_apply enforces automation_permission and
send_permission before live (dry_run=False) sends, writes audit rows for
blocked and allowed attempts, and leaves dry_run=True untouched.

No real SMTP, network, browser, LLM, Sheets, or crawl calls are made.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, call, patch

from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.db.persistence.live_action_audit import list_live_action_audit_entries
from app.workers.continuous import (
    CycleBudget,
    WorkerConfig,
    _run_step_auto_apply,
)


# ---------------------------------------------------------------------------
# Base with a real temp DB
# ---------------------------------------------------------------------------

class _BaseAutoApplySafetyTest(unittest.TestCase):
    def setUp(self):
        import app.workers.continuous as _mod
        self._tmpdir = tempfile.mkdtemp(prefix="fjc_test_aas_")
        self.root_dir = Path(self._tmpdir)
        self.config = load_config(self.root_dir)
        bootstrap_from_config(self.config)
        self.connection = connect_database(self.config.database.sqlite_path)
        self._orig_worker_config = _mod._current_worker_config
        _mod._current_worker_config = None

    def tearDown(self):
        import app.workers.continuous as _mod
        import shutil
        self.connection.close()
        shutil.rmtree(self._tmpdir, ignore_errors=True)
        _mod._current_worker_config = self._orig_worker_config

    def _set_current_worker(self, user_id: int = 1):
        import app.workers.continuous as _mod
        _mod._current_worker_config = WorkerConfig(user_id=user_id, dry_run=False)

    def _audit_rows(self, user_id: int | None = None) -> list[dict]:
        return list_live_action_audit_entries(self.connection, user_id=user_id)


# ---------------------------------------------------------------------------
# 1. dry_run=True: no consent required, queue called with email_transport=None
# ---------------------------------------------------------------------------

class TestDryRunAllowedWithoutConsent(_BaseAutoApplySafetyTest):
    def test_dry_run_returns_without_blocking(self):
        """dry_run=True must not check consent and must not be blocked."""
        budget = CycleBudget()
        self._set_current_worker(user_id=7)

        with patch("app.applier.queue.run_auto_apply_queue", return_value={"status": "dry_run", "selected": 0}) as mock_q, \
             patch("app.workers.continuous._build_smtp_transport_from_environment") as mock_smtp:
            result = _run_step_auto_apply(self.connection, budget, dry_run=True)

        # Queue is called with dry_run=True and email_transport=None
        mock_q.assert_called_once()
        call_kwargs = mock_q.call_args[1]
        self.assertTrue(call_kwargs["dry_run"])
        self.assertIsNone(call_kwargs["email_transport"])

        # No consent functions called
        mock_smtp.assert_not_called()

        # Result is not "blocked"
        self.assertNotEqual(result.get("status"), "blocked")

    def test_dry_run_writes_no_audit_rows(self):
        """dry_run=True must produce no audit rows."""
        budget = CycleBudget()
        self._set_current_worker(user_id=7)

        with patch("app.applier.queue.run_auto_apply_queue", return_value={"status": "dry_run", "selected": 0}):
            _run_step_auto_apply(self.connection, budget, dry_run=True)

        rows = self._audit_rows(user_id=7)
        self.assertEqual(len(rows), 0)


# ---------------------------------------------------------------------------
# 2. Live, automation consent missing → blocked, audit row written
# ---------------------------------------------------------------------------

class TestLiveBlockedByAutomationConsent(_BaseAutoApplySafetyTest):
    def test_returns_blocked_result(self):
        """Live auto-apply without automation_permission returns blocked."""
        budget = CycleBudget()
        self._set_current_worker(user_id=42)

        with patch("app.config.settings.load_config", return_value=self.config), \
             patch("app.server.services.live_action_safety.check_automation_consent_flag", return_value=False), \
             patch("app.workers.continuous._build_smtp_transport_from_environment", return_value=None):
            result = _run_step_auto_apply(self.connection, budget, dry_run=False)

        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["reason"], "AUTOMATION_CONSENT_REQUIRED")
        self.assertEqual(result["sent"], 0)
        self.assertGreaterEqual(result["blocked"], 1)

    def test_queue_not_called_when_automation_blocked(self):
        """run_auto_apply_queue must not be called if automation consent is missing."""
        budget = CycleBudget()
        self._set_current_worker(user_id=42)

        with patch("app.config.settings.load_config", return_value=self.config), \
             patch("app.server.services.live_action_safety.check_automation_consent_flag", return_value=False), \
             patch("app.workers.continuous._build_smtp_transport_from_environment", return_value=None), \
             patch("app.applier.queue.run_auto_apply_queue") as mock_q:
            _run_step_auto_apply(self.connection, budget, dry_run=False)

        mock_q.assert_not_called()

    def test_blocked_audit_row_written(self):
        """A blocked audit row for continuous_worker_auto_apply must be recorded."""
        budget = CycleBudget()
        self._set_current_worker(user_id=42)

        with patch("app.config.settings.load_config", return_value=self.config), \
             patch("app.server.services.live_action_safety.check_automation_consent_flag", return_value=False), \
             patch("app.workers.continuous._build_smtp_transport_from_environment", return_value=None):
            _run_step_auto_apply(self.connection, budget, dry_run=False)

        rows = self._audit_rows(user_id=42)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["user_id"], 42)
        self.assertEqual(row["action_type"], "continuous_worker_auto_apply")
        self.assertFalse(row["allowed"])
        self.assertEqual(row["status"], "blocked")
        self.assertEqual(row["error_code"], "AUTOMATION_CONSENT_REQUIRED")
        self.assertFalse(row["dry_run"])

    def test_audit_row_owner_scoped_by_user_id(self):
        """Blocked audit row must carry the correct user_id."""
        budget = CycleBudget()
        self._set_current_worker(user_id=99)

        with patch("app.config.settings.load_config", return_value=self.config), \
             patch("app.server.services.live_action_safety.check_automation_consent_flag", return_value=False), \
             patch("app.workers.continuous._build_smtp_transport_from_environment", return_value=None):
            _run_step_auto_apply(self.connection, budget, dry_run=False)

        rows = self._audit_rows(user_id=99)
        self.assertEqual(len(rows), 1)
        # Different user_id must NOT see the row
        rows_other = self._audit_rows(user_id=1)
        self.assertEqual(len(rows_other), 0)


# ---------------------------------------------------------------------------
# 3. Live, automation OK but send consent missing → email transport suppressed
# ---------------------------------------------------------------------------

class TestLiveSendConsentMissing(_BaseAutoApplySafetyTest):
    def test_email_transport_suppressed_when_send_consent_missing(self):
        """send_permission=False with SMTP configured → email_transport passed as None."""
        budget = CycleBudget()
        self._set_current_worker(user_id=5)

        fake_smtp = MagicMock(name="smtp_transport")
        captured = {}

        def _fake_queue(connection, *, limit, dry_run, email_transport, webform_transport, api_transport):
            captured["email_transport"] = email_transport
            return {"status": "ok", "selected": 0, "sent": 0, "failed": 0, "blocked": 0, "skipped": 0}

        with patch("app.config.settings.load_config", return_value=self.config), \
             patch("app.server.services.live_action_safety.check_automation_consent_flag", return_value=True), \
             patch("app.server.services.live_action_safety.check_send_consent_flag", return_value=False), \
             patch("app.workers.continuous._build_smtp_transport_from_environment", return_value=fake_smtp), \
             patch("app.applier.queue.run_auto_apply_queue", side_effect=_fake_queue):
            _run_step_auto_apply(self.connection, budget, dry_run=False)

        # SMTP was configured but send consent was missing — transport suppressed
        self.assertIsNone(captured.get("email_transport"))

    def test_send_consent_blocked_audit_row_written(self):
        """Blocked send_permission must produce a continuous_worker_email_send audit row."""
        budget = CycleBudget()
        self._set_current_worker(user_id=5)

        fake_smtp = MagicMock(name="smtp_transport")

        with patch("app.config.settings.load_config", return_value=self.config), \
             patch("app.server.services.live_action_safety.check_automation_consent_flag", return_value=True), \
             patch("app.server.services.live_action_safety.check_send_consent_flag", return_value=False), \
             patch("app.workers.continuous._build_smtp_transport_from_environment", return_value=fake_smtp), \
             patch("app.applier.queue.run_auto_apply_queue", return_value={"status": "ok", "selected": 0, "sent": 0, "failed": 0, "blocked": 0, "skipped": 0}):
            _run_step_auto_apply(self.connection, budget, dry_run=False)

        rows = self._audit_rows(user_id=5)
        action_types = [r["action_type"] for r in rows]
        self.assertIn("continuous_worker_email_send", action_types)
        send_row = next(r for r in rows if r["action_type"] == "continuous_worker_email_send")
        self.assertFalse(send_row["allowed"])
        self.assertEqual(send_row["error_code"], "SEND_CONSENT_REQUIRED")

    def test_no_smtp_send_consent_not_checked(self):
        """If SMTP transport is not configured, send_permission is irrelevant."""
        budget = CycleBudget()
        self._set_current_worker(user_id=5)

        captured = {}

        def _fake_queue(connection, *, limit, dry_run, email_transport, **kw):
            captured["email_transport"] = email_transport
            return {"status": "ok", "selected": 0, "sent": 0, "failed": 0, "blocked": 0, "skipped": 0}

        with patch("app.config.settings.load_config", return_value=self.config), \
             patch("app.server.services.live_action_safety.check_automation_consent_flag", return_value=True), \
             patch("app.server.services.live_action_safety.check_send_consent_flag") as mock_send, \
             patch("app.workers.continuous._build_smtp_transport_from_environment", return_value=None), \
             patch("app.applier.queue.run_auto_apply_queue", side_effect=_fake_queue):
            _run_step_auto_apply(self.connection, budget, dry_run=False)

        # send consent function must not be called when SMTP is not configured
        mock_send.assert_not_called()
        self.assertIsNone(captured.get("email_transport"))


# ---------------------------------------------------------------------------
# 4. Live, both consents granted → queue called with SMTP transport, allowed audit row
# ---------------------------------------------------------------------------

class TestLiveBothConsentsGranted(_BaseAutoApplySafetyTest):
    def test_queue_called_with_smtp_transport(self):
        """With both consents, run_auto_apply_queue receives the real SMTP transport."""
        budget = CycleBudget()
        self._set_current_worker(user_id=3)

        fake_smtp = MagicMock(name="smtp_transport")
        captured = {}

        def _fake_queue(connection, *, limit, dry_run, email_transport, **kw):
            captured["email_transport"] = email_transport
            return {"status": "ok", "selected": 0, "sent": 0, "failed": 0, "blocked": 0, "skipped": 0}

        with patch("app.config.settings.load_config", return_value=self.config), \
             patch("app.server.services.live_action_safety.check_automation_consent_flag", return_value=True), \
             patch("app.server.services.live_action_safety.check_send_consent_flag", return_value=True), \
             patch("app.workers.continuous._build_smtp_transport_from_environment", return_value=fake_smtp), \
             patch("app.applier.queue.run_auto_apply_queue", side_effect=_fake_queue):
            result = _run_step_auto_apply(self.connection, budget, dry_run=False)

        self.assertIs(captured.get("email_transport"), fake_smtp)
        self.assertNotEqual(result.get("status"), "blocked")

    def test_allowed_audit_row_written(self):
        """Successful live auto-apply must produce an allowed continuous_worker_auto_apply row."""
        budget = CycleBudget()
        self._set_current_worker(user_id=3)

        fake_smtp = MagicMock(name="smtp_transport")

        with patch("app.config.settings.load_config", return_value=self.config), \
             patch("app.server.services.live_action_safety.check_automation_consent_flag", return_value=True), \
             patch("app.server.services.live_action_safety.check_send_consent_flag", return_value=True), \
             patch("app.workers.continuous._build_smtp_transport_from_environment", return_value=fake_smtp), \
             patch("app.applier.queue.run_auto_apply_queue", return_value={"status": "ok", "selected": 0, "sent": 0, "failed": 0, "blocked": 0, "skipped": 0}):
            _run_step_auto_apply(self.connection, budget, dry_run=False)

        rows = self._audit_rows(user_id=3)
        allowed_rows = [r for r in rows if r["action_type"] == "continuous_worker_auto_apply" and r["allowed"]]
        self.assertEqual(len(allowed_rows), 1)
        self.assertEqual(allowed_rows[0]["status"], "allowed")
        self.assertFalse(allowed_rows[0]["dry_run"])

    def test_allowed_audit_row_owner_scoped(self):
        """Allowed audit row must carry the correct user_id."""
        budget = CycleBudget()
        self._set_current_worker(user_id=77)

        fake_smtp = MagicMock(name="smtp_transport")

        with patch("app.config.settings.load_config", return_value=self.config), \
             patch("app.server.services.live_action_safety.check_automation_consent_flag", return_value=True), \
             patch("app.server.services.live_action_safety.check_send_consent_flag", return_value=True), \
             patch("app.workers.continuous._build_smtp_transport_from_environment", return_value=fake_smtp), \
             patch("app.applier.queue.run_auto_apply_queue", return_value={"status": "ok", "selected": 0, "sent": 0, "failed": 0, "blocked": 0, "skipped": 0}):
            _run_step_auto_apply(self.connection, budget, dry_run=False)

        rows_77 = self._audit_rows(user_id=77)
        rows_1 = self._audit_rows(user_id=1)
        self.assertGreater(len(rows_77), 0)
        self.assertEqual(len(rows_1), 0)


# ---------------------------------------------------------------------------
# 5. No runtime_config (load_config fails) → consent skipped, queue called
# ---------------------------------------------------------------------------

class TestLiveNoRuntimeConfig(_BaseAutoApplySafetyTest):
    def test_queue_still_called_when_load_config_fails(self):
        """If load_config raises, consent gates are skipped but queue still runs."""
        budget = CycleBudget()
        self._set_current_worker(user_id=1)

        with patch("app.config.settings.load_config", side_effect=RuntimeError("no config")), \
             patch("app.workers.continuous._build_smtp_transport_from_environment", return_value=None), \
             patch("app.applier.queue.run_auto_apply_queue", return_value={"status": "ok", "selected": 0, "sent": 0, "failed": 0, "blocked": 0, "skipped": 0}) as mock_q:
            result = _run_step_auto_apply(self.connection, budget, dry_run=False)

        mock_q.assert_called_once()
        self.assertNotEqual(result.get("status"), "blocked")


# ---------------------------------------------------------------------------
# 6. WorkerConfig user_id is None (no current worker config set)
# ---------------------------------------------------------------------------

class TestNoCurrentWorkerConfig(_BaseAutoApplySafetyTest):
    def test_defaults_to_user_id_1_when_no_worker_config(self):
        """When _current_worker_config is None, user_id defaults to 1."""
        import app.workers.continuous as _mod
        _mod._current_worker_config = None  # explicitly unset

        budget = CycleBudget()

        with patch("app.config.settings.load_config", return_value=self.config), \
             patch("app.server.services.live_action_safety.check_automation_consent_flag", return_value=False), \
             patch("app.workers.continuous._build_smtp_transport_from_environment", return_value=None):
            _run_step_auto_apply(self.connection, budget, dry_run=False)

        # Blocked row must be scoped to user_id=1
        rows = self._audit_rows(user_id=1)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["user_id"], 1)


# ---------------------------------------------------------------------------
# 7. Email quota gate (INIT-0153-J)
# ---------------------------------------------------------------------------

class TestWorkerEmailQuota(_BaseAutoApplySafetyTest):
    """Worker email path is suppressed when daily email send quota is exceeded."""

    def test_quota_exceeded_suppresses_email_transport(self):
        """Quota exceeded → email_transport passed as None to queue."""
        budget = CycleBudget()
        self._set_current_worker(user_id=9)

        fake_smtp = MagicMock(name="smtp_transport")
        captured = {}

        def _fake_queue(connection, *, limit, dry_run, email_transport, **kw):
            captured["email_transport"] = email_transport
            return {"status": "ok", "selected": 0, "sent": 0, "failed": 0, "blocked": 0, "skipped": 0}

        with patch("app.config.settings.load_config", return_value=self.config), \
             patch("app.server.services.live_action_safety.check_automation_consent_flag", return_value=True), \
             patch("app.server.services.live_action_safety.check_send_consent_flag", return_value=True), \
             patch("app.server.services.live_action_safety.check_email_send_quota", return_value=False), \
             patch("app.workers.continuous._build_smtp_transport_from_environment", return_value=fake_smtp), \
             patch("app.applier.queue.run_auto_apply_queue", side_effect=_fake_queue):
            _run_step_auto_apply(self.connection, budget, dry_run=False)

        self.assertIsNone(captured.get("email_transport"))

    def test_quota_exceeded_writes_blocked_audit_row(self):
        """Quota exceeded → blocked audit row with EMAIL_QUOTA_EXCEEDED."""
        budget = CycleBudget()
        self._set_current_worker(user_id=9)

        fake_smtp = MagicMock(name="smtp_transport")

        with patch("app.config.settings.load_config", return_value=self.config), \
             patch("app.server.services.live_action_safety.check_automation_consent_flag", return_value=True), \
             patch("app.server.services.live_action_safety.check_send_consent_flag", return_value=True), \
             patch("app.server.services.live_action_safety.check_email_send_quota", return_value=False), \
             patch("app.workers.continuous._build_smtp_transport_from_environment", return_value=fake_smtp), \
             patch("app.applier.queue.run_auto_apply_queue", return_value={"status": "ok", "selected": 0, "sent": 0, "failed": 0, "blocked": 0, "skipped": 0}):
            _run_step_auto_apply(self.connection, budget, dry_run=False)

        rows = self._audit_rows(user_id=9)
        quota_rows = [r for r in rows if r.get("error_code") == "EMAIL_QUOTA_EXCEEDED"]
        self.assertEqual(len(quota_rows), 1)
        self.assertFalse(quota_rows[0]["allowed"])
        self.assertEqual(quota_rows[0]["consent_key"], "daily_email_send_quota")

    def test_dry_run_skips_quota_check(self):
        """dry_run=True must not invoke the quota check."""
        budget = CycleBudget()
        self._set_current_worker(user_id=9)

        with patch("app.server.services.live_action_safety.check_email_send_quota") as mock_quota, \
             patch("app.workers.continuous._build_smtp_transport_from_environment", return_value=None), \
             patch("app.applier.queue.run_auto_apply_queue", return_value={"status": "ok", "selected": 0, "sent": 0, "failed": 0, "blocked": 0, "skipped": 0}):
            _run_step_auto_apply(self.connection, budget, dry_run=True)

        mock_quota.assert_not_called()

    def test_user_a_quota_does_not_block_user_b(self):
        """Quota state for user A must not affect user B's email transport."""
        budget = CycleBudget()

        fake_smtp = MagicMock(name="smtp_transport")
        captured_by_user: dict[int, object] = {}

        def _fake_queue(connection, *, limit, dry_run, email_transport, **kw):
            return {"status": "ok", "selected": 0, "sent": 0, "failed": 0, "blocked": 0, "skipped": 0}

        def _quota_for_user(connection, runtime_config, *, user_id):
            return user_id != 9  # user 9 quota exceeded, user 10 ok

        import app.workers.continuous as _mod

        for uid in (9, 10):
            captured = {}

            def _fake_queue_cap(connection, *, limit, dry_run, email_transport, **kw):
                captured["email_transport"] = email_transport
                return {"status": "ok", "selected": 0, "sent": 0, "failed": 0, "blocked": 0, "skipped": 0}

            _mod._current_worker_config = WorkerConfig(user_id=uid, dry_run=False)
            with patch("app.config.settings.load_config", return_value=self.config), \
                 patch("app.server.services.live_action_safety.check_automation_consent_flag", return_value=True), \
                 patch("app.server.services.live_action_safety.check_send_consent_flag", return_value=True), \
                 patch("app.server.services.live_action_safety.check_email_send_quota", side_effect=_quota_for_user), \
                 patch("app.workers.continuous._build_smtp_transport_from_environment", return_value=fake_smtp), \
                 patch("app.applier.queue.run_auto_apply_queue", side_effect=_fake_queue_cap):
                _run_step_auto_apply(self.connection, budget, dry_run=False)
            captured_by_user[uid] = captured.get("email_transport")

        self.assertIsNone(captured_by_user[9])   # quota exceeded → suppressed
        self.assertIsNotNone(captured_by_user[10])  # ok → transport passed through


if __name__ == "__main__":
    unittest.main()
