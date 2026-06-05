"""Tests for POST /api/v1/game/commands/* — EVO-0092."""

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.db.persistence.users import create_session
from app.server.app import create_app


# ---------------------------------------------------------------------------
# Mock controller
# ---------------------------------------------------------------------------


class _MockWorkflowController:
    """Configurable mock for WorkflowController in game command tests."""

    def __init__(self) -> None:
        self.run_step_response: dict[str, Any] = {
            "status": "ok",
            "step_name": "test_step",
            "dry_run": False,
            "result": {"processed": 0},
        }
        self.start_response: dict[str, Any] = {
            "status": "starting",
            "mode": "once",
            "dry_run": False,
            "thread_name": "mock",
        }
        self.pause_response: dict[str, Any] = {
            "status": "pause_requested",
            "lock_info": {"pid": 1234},
        }

        # Recorded call details
        self.last_step_name: str | None = None
        self.last_step_dry_run: bool | None = None
        self.last_start_config: Any = None

    def run_step(self, connection: Any, *, step_name: str, config: Any) -> dict[str, Any]:
        self.last_step_name = step_name
        self.last_step_dry_run = config.dry_run
        result = dict(self.run_step_response)
        result["step_name"] = step_name
        result["dry_run"] = config.dry_run
        return result

    def start(self, config: Any) -> dict[str, Any]:
        self.last_start_config = config
        return dict(self.start_response)

    def pause(self) -> dict[str, Any]:
        return dict(self.pause_response)

    def resume(self, config: Any) -> dict[str, Any]:
        return self.start(config)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_env() -> tuple[Path, object, TestClient, _MockWorkflowController]:
    root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_gcmds_")).resolve()
    config = load_config(root_dir)
    bootstrap_from_config(config)
    app = create_app(root_dir=root_dir)
    mock_controller = _MockWorkflowController()
    app.state.workflow_controller = mock_controller
    client = TestClient(app, raise_server_exceptions=True)
    client.headers.update(_auth_headers(app))
    return root_dir, config, client, mock_controller


def _auth_headers(app: Any) -> dict[str, str]:
    connection = connect_database(app.state.sqlite_path)
    try:
        token, _session = create_session(connection, 1, label="game-commands-test")
        connection.commit()
        return {"Authorization": f"Bearer {token}"}
    finally:
        connection.close()


# ---------------------------------------------------------------------------
# Step commands: accepted
# ---------------------------------------------------------------------------


class GameCommandStepAcceptedTests(unittest.TestCase):
    """Step commands return 200/accepted when worker is not busy."""

    def setUp(self) -> None:
        self.root_dir, self.config, self.client, self.mock = _make_env()

    def tearDown(self) -> None:
        self.client.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)

    def test_scan_accepted(self) -> None:
        resp = self.client.post("/api/v1/game/commands/scan", json={"dry_run": True})
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "accepted")
        self.assertEqual(data["command"], "scan")

    def test_scan_calls_crawl_openings_step(self) -> None:
        self.client.post("/api/v1/game/commands/scan", json={"dry_run": True})
        self.assertEqual(self.mock.last_step_name, "crawl_openings")

    def test_scan_dry_run_propagated(self) -> None:
        self.client.post("/api/v1/game/commands/scan", json={"dry_run": True})
        self.assertTrue(self.mock.last_step_dry_run)

    def test_scan_result_present(self) -> None:
        resp = self.client.post("/api/v1/game/commands/scan", json={"dry_run": True})
        data = resp.json()
        self.assertIn("result", data)

    def test_qualify_accepted(self) -> None:
        resp = self.client.post("/api/v1/game/commands/qualify", json={"dry_run": True})
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "accepted")
        self.assertEqual(data["command"], "qualify")

    def test_qualify_calls_qualification_step(self) -> None:
        self.client.post("/api/v1/game/commands/qualify", json={"dry_run": True})
        self.assertEqual(self.mock.last_step_name, "qualification")

    def test_build_drafts_accepted(self) -> None:
        resp = self.client.post("/api/v1/game/commands/build-drafts", json={"dry_run": True})
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "accepted")
        self.assertEqual(data["command"], "build-drafts")

    def test_build_drafts_calls_candidate_generation_step(self) -> None:
        self.client.post("/api/v1/game/commands/build-drafts", json={"dry_run": True})
        self.assertEqual(self.mock.last_step_name, "candidate_generation")

    def test_game_command_requires_authentication(self) -> None:
        with TestClient(self.client.app, raise_server_exceptions=True) as client:
            resp = client.post("/api/v1/game/commands/scan", json={})
        self.assertEqual(resp.status_code, 401)
        self.assertEqual(
            resp.json(),
            {"detail": "Authentication required. Provide a Bearer token."},
        )


# ---------------------------------------------------------------------------
# Step commands: busy (worker already running)
# ---------------------------------------------------------------------------


class GameCommandStepBusyTests(unittest.TestCase):
    """Step commands return 409/GAME_WORKER_BUSY when worker is locked."""

    def setUp(self) -> None:
        self.root_dir, self.config, self.client, self.mock = _make_env()
        self.mock.run_step_response = {
            "status": "rejected",
            "reason": "worker_already_running",
            "lock_info": {"pid": 9999},
        }

    def tearDown(self) -> None:
        self.client.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)

    def test_scan_busy(self) -> None:
        resp = self.client.post("/api/v1/game/commands/scan", json={"dry_run": True})
        self.assertEqual(resp.status_code, 409)
        data = resp.json()
        self.assertEqual(data["status"], "busy")
        self.assertEqual(data["code"], "GAME_WORKER_BUSY")

    def test_qualify_busy(self) -> None:
        resp = self.client.post("/api/v1/game/commands/qualify", json={"dry_run": True})
        self.assertEqual(resp.status_code, 409)
        data = resp.json()
        self.assertEqual(data["code"], "GAME_WORKER_BUSY")

    def test_build_drafts_busy(self) -> None:
        resp = self.client.post("/api/v1/game/commands/build-drafts", json={"dry_run": True})
        self.assertEqual(resp.status_code, 409)
        data = resp.json()
        self.assertEqual(data["code"], "GAME_WORKER_BUSY")


# ---------------------------------------------------------------------------
# Step commands: degraded (step execution error)
# ---------------------------------------------------------------------------


class GameCommandStepDegradedTests(unittest.TestCase):
    """Step commands return 500/GAME_STEP_FAILED when step raises an error."""

    def setUp(self) -> None:
        self.root_dir, self.config, self.client, self.mock = _make_env()
        self.mock.run_step_response = {
            "status": "error",
            "step_name": "crawl_openings",
            "dry_run": False,
            "error": "Model not available",
        }

    def tearDown(self) -> None:
        self.client.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)

    def test_scan_step_failed(self) -> None:
        resp = self.client.post("/api/v1/game/commands/scan", json={"dry_run": True})
        self.assertEqual(resp.status_code, 500)
        data = resp.json()
        self.assertEqual(data["status"], "error")
        self.assertEqual(data["code"], "GAME_STEP_FAILED")
        self.assertEqual(data["command"], "scan")

    def test_scan_step_failed_message(self) -> None:
        resp = self.client.post("/api/v1/game/commands/scan", json={"dry_run": True})
        data = resp.json()
        self.assertIn("Model not available", data["message"])


# ---------------------------------------------------------------------------
# Pause command
# ---------------------------------------------------------------------------


class GameCommandPauseTests(unittest.TestCase):
    """Pause command covers: accepted, no-worker, already-pausing."""

    def setUp(self) -> None:
        self.root_dir, self.config, self.client, self.mock = _make_env()

    def tearDown(self) -> None:
        self.client.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)

    def test_pause_accepted_with_worker(self) -> None:
        resp = self.client.post("/api/v1/game/commands/pause")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "accepted")
        self.assertEqual(data["command"], "pause")

    def test_pause_no_worker_returns_409(self) -> None:
        self.mock.pause_response = {
            "status": "no_worker",
            "reason": "no worker lock found",
        }
        resp = self.client.post("/api/v1/game/commands/pause")
        self.assertEqual(resp.status_code, 409)
        data = resp.json()
        self.assertEqual(data["code"], "GAME_NO_WORKER")

    def test_pause_already_requested_is_idempotent(self) -> None:
        self.mock.pause_response = {
            "status": "already_requested",
            "lock_info": {"pid": 1234},
        }
        resp = self.client.post("/api/v1/game/commands/pause")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "accepted")


# ---------------------------------------------------------------------------
# Resume command
# ---------------------------------------------------------------------------


class GameCommandResumeTests(unittest.TestCase):
    """Resume command covers: accepted, busy."""

    def setUp(self) -> None:
        self.root_dir, self.config, self.client, self.mock = _make_env()

    def tearDown(self) -> None:
        self.client.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)

    def test_resume_accepted(self) -> None:
        resp = self.client.post("/api/v1/game/commands/resume", json={"dry_run": True})
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "accepted")
        self.assertEqual(data["command"], "resume")

    def test_resume_busy_rejected(self) -> None:
        self.mock.start_response = {
            "status": "rejected",
            "reason": "worker_already_running",
            "lock_info": {"pid": 9999},
        }
        resp = self.client.post("/api/v1/game/commands/resume", json={"dry_run": True})
        self.assertEqual(resp.status_code, 409)
        data = resp.json()
        self.assertEqual(data["code"], "GAME_WORKER_BUSY")

    def test_resume_dry_run_propagated(self) -> None:
        resp = self.client.post("/api/v1/game/commands/resume", json={"dry_run": True})
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data["dry_run"])

    def test_resume_uses_once_mode(self) -> None:
        self.client.post("/api/v1/game/commands/resume", json={"dry_run": True})
        self.assertIsNotNone(self.mock.last_start_config)
        self.assertEqual(self.mock.last_start_config.mode, "once")


# ---------------------------------------------------------------------------
# Consent gate: INIT-0153-B
# ---------------------------------------------------------------------------


class GameCommandConsentGateTests(unittest.TestCase):
    """Live game commands require automation_permission=True (INIT-0153-B)."""

    def setUp(self) -> None:
        self.root_dir, self.config, self.client, self.mock = _make_env()

    def tearDown(self) -> None:
        self.client.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)

    def _grant_automation_consent(self) -> None:
        resp = self.client.put(
            "/api/v1/game/consent",
            json={"automation_permission": True},
        )
        self.assertEqual(resp.status_code, 200)

    # --- blocked: live action without consent ---

    def test_scan_live_blocked_without_consent(self) -> None:
        resp = self.client.post("/api/v1/game/commands/scan", json={"dry_run": False})
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(resp.json()["detail"], "AUTOMATION_CONSENT_REQUIRED")

    def test_qualify_live_blocked_without_consent(self) -> None:
        resp = self.client.post("/api/v1/game/commands/qualify", json={"dry_run": False})
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(resp.json()["detail"], "AUTOMATION_CONSENT_REQUIRED")

    def test_build_drafts_live_blocked_without_consent(self) -> None:
        resp = self.client.post("/api/v1/game/commands/build-drafts", json={"dry_run": False})
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(resp.json()["detail"], "AUTOMATION_CONSENT_REQUIRED")

    # --- allowed: dry-run without consent ---

    def test_scan_dry_run_allowed_without_consent(self) -> None:
        resp = self.client.post("/api/v1/game/commands/scan", json={"dry_run": True})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "accepted")

    def test_qualify_dry_run_allowed_without_consent(self) -> None:
        resp = self.client.post("/api/v1/game/commands/qualify", json={"dry_run": True})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "accepted")

    def test_build_drafts_dry_run_allowed_without_consent(self) -> None:
        resp = self.client.post("/api/v1/game/commands/build-drafts", json={"dry_run": True})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "accepted")

    # --- allowed: live action with consent ---

    def test_scan_live_allowed_with_consent(self) -> None:
        self._grant_automation_consent()
        resp = self.client.post("/api/v1/game/commands/scan", json={"dry_run": False})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "accepted")
        self.assertFalse(resp.json()["dry_run"])

    def test_qualify_live_allowed_with_consent(self) -> None:
        self._grant_automation_consent()
        resp = self.client.post("/api/v1/game/commands/qualify", json={"dry_run": False})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "accepted")

    def test_build_drafts_live_allowed_with_consent(self) -> None:
        self._grant_automation_consent()
        resp = self.client.post("/api/v1/game/commands/build-drafts", json={"dry_run": False})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "accepted")

    def test_revoked_consent_blocks_live_again(self) -> None:
        self._grant_automation_consent()
        self.client.put("/api/v1/game/consent", json={"automation_permission": False})
        resp = self.client.post("/api/v1/game/commands/scan", json={"dry_run": False})
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(resp.json()["detail"], "AUTOMATION_CONSENT_REQUIRED")

    # --- resume: consent gate (INIT-0153-I) ---

    def test_resume_live_blocked_without_consent(self) -> None:
        resp = self.client.post("/api/v1/game/commands/resume", json={"dry_run": False})
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(resp.json()["detail"], "AUTOMATION_CONSENT_REQUIRED")

    def test_resume_dry_run_allowed_without_consent(self) -> None:
        resp = self.client.post("/api/v1/game/commands/resume", json={"dry_run": True})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "accepted")

    def test_resume_live_allowed_with_consent(self) -> None:
        self._grant_automation_consent()
        resp = self.client.post("/api/v1/game/commands/resume", json={"dry_run": False})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "accepted")
        self.assertFalse(resp.json()["dry_run"])


# ---------------------------------------------------------------------------
# Audit: INIT-0153-E
# ---------------------------------------------------------------------------


class GameCommandAuditTests(unittest.TestCase):
    """live_action_audit_log rows are written at game command consent-gate boundary."""

    def setUp(self) -> None:
        self.root_dir, self.config, self.client, self.mock = _make_env()
        self.audit_conn = connect_database(self.client.app.state.sqlite_path)

    def tearDown(self) -> None:
        self.audit_conn.close()
        self.client.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)

    def _grant_automation_consent(self) -> None:
        resp = self.client.put(
            "/api/v1/game/consent",
            json={"automation_permission": True},
        )
        self.assertEqual(resp.status_code, 200)

    def _audit_rows(self) -> list:
        from app.db.persistence.live_action_audit import list_live_action_audit_entries
        return list_live_action_audit_entries(self.audit_conn)

    def test_scan_blocked_without_consent_writes_audit_row(self) -> None:
        resp = self.client.post("/api/v1/game/commands/scan", json={"dry_run": False})

        self.assertEqual(resp.status_code, 403)
        rows = self._audit_rows()
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["action_type"], "game_command_scan")
        self.assertFalse(row["allowed"])
        self.assertEqual(row["status"], "blocked")
        self.assertEqual(row["consent_key"], "automation_permission")
        self.assertEqual(row["error_code"], "AUTOMATION_CONSENT_REQUIRED")
        self.assertFalse(row["dry_run"])
        self.assertEqual(row["target_type"], "game_command")
        self.assertEqual(row["target_id"], "scan")

    def test_scan_allowed_with_consent_writes_audit_row(self) -> None:
        self._grant_automation_consent()
        resp = self.client.post("/api/v1/game/commands/scan", json={"dry_run": False})

        self.assertEqual(resp.status_code, 200)
        rows = [r for r in self._audit_rows() if r["action_type"] == "game_command_scan" and not r["dry_run"]]
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertTrue(row["allowed"])
        self.assertEqual(row["status"], "allowed")
        self.assertEqual(row["consent_key"], "automation_permission")
        self.assertTrue(row["consent_value"])

    def test_scan_dry_run_writes_audit_row(self) -> None:
        resp = self.client.post("/api/v1/game/commands/scan", json={"dry_run": True})

        self.assertEqual(resp.status_code, 200)
        rows = [r for r in self._audit_rows() if r["action_type"] == "game_command_scan" and r["dry_run"]]
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertTrue(row["dry_run"])
        self.assertTrue(row["allowed"])
        self.assertEqual(row["status"], "allowed")
        self.assertEqual(row["consent_key"], "automation_permission")
        # consent_value reflects observed value (False when no consent file exists)
        self.assertFalse(row["consent_value"])

    def test_qualify_blocked_without_consent_writes_audit_row(self) -> None:
        resp = self.client.post("/api/v1/game/commands/qualify", json={"dry_run": False})

        self.assertEqual(resp.status_code, 403)
        rows = self._audit_rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["action_type"], "game_command_qualify")
        self.assertFalse(rows[0]["allowed"])
        self.assertEqual(rows[0]["target_id"], "qualify")

    def test_build_drafts_blocked_without_consent_writes_audit_row(self) -> None:
        resp = self.client.post("/api/v1/game/commands/build-drafts", json={"dry_run": False})

        self.assertEqual(resp.status_code, 403)
        rows = self._audit_rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["action_type"], "game_command_build_drafts")
        self.assertFalse(rows[0]["allowed"])
        self.assertEqual(rows[0]["target_id"], "build-drafts")


if __name__ == "__main__":
    unittest.main()
