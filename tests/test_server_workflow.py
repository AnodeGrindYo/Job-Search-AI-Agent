from __future__ import annotations

import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.db import connect_database
from app.db.persistence import (
    create_workflow_run,
    create_workflow_run_step,
    finish_workflow_run,
    finish_workflow_run_step,
)
from app.db.persistence.users import create_session
from app.onboarding.wizard import save_profile_step
from app.server import create_app


def _seed_target_profile(connection, user_id: int = 1) -> None:
    """Seed a complete (non-compat-default) TargetProfile for ``user_id``.

    workflow/start, workflow/step, and workflow/resume require an active
    target profile (INIT-0154-B); tests that exercise these routes must seed
    one explicitly rather than relying on the COMPATIBILITY_DEFAULT fallback.
    """
    save_profile_step(
        connection,
        user_id,
        {
            "display_name": "Test User",
            "target_roles": ["restaurant server"],
            "target_locations": ["lyon"],
            "target_countries": ["fr"],
            "remote_policy": "no_remote",
        },
    )
    connection.commit()


class ServerWorkflowTests(unittest.TestCase):
    def setUp(self) -> None:
        self._temp_dir = tempfile.TemporaryDirectory()
        self.root_dir = Path(self._temp_dir.name)
        self.app = create_app(root_dir=self.root_dir)
        self.connection = connect_database(self.app.state.sqlite_path)
        self.client = TestClient(self.app)
        token, _session = create_session(self.connection, 1, label="workflow-api-test")
        self.connection.commit()
        _seed_target_profile(self.connection, 1)
        self.client.headers.update({"Authorization": f"Bearer {token}"})

    def tearDown(self) -> None:
        self.client.close()
        self.connection.close()
        self._temp_dir.cleanup()

    def _write_worker_lock(self, payload: dict[str, object]) -> None:
        data_dir = self.app.state.runtime_config.paths.data_dir
        data_dir.mkdir(parents=True, exist_ok=True)
        (data_dir / "worker.lock").write_text(
            json.dumps(payload, sort_keys=True),
            encoding="utf-8",
        )

    def _write_worker_stop(self, payload: dict[str, object]) -> None:
        data_dir = self.app.state.runtime_config.paths.data_dir
        data_dir.mkdir(parents=True, exist_ok=True)
        (data_dir / "worker.stop").write_text(
            json.dumps(payload, sort_keys=True),
            encoding="utf-8",
        )

    def test_workflow_status_requires_authentication(self) -> None:
        with TestClient(self.app) as client:
            response = client.get("/api/v1/workflow/status")

        self.assertEqual(response.status_code, 401)

    def test_workflow_status_empty_state_is_stable(self) -> None:
        response = self.client.get("/api/v1/workflow/status")

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertFalse(payload["running"])
        self.assertIsNone(payload["pid"])
        self.assertIsNone(payload["started_at"])
        self.assertFalse(payload["stop_requested"])
        self.assertIsNone(payload["current_cycle"])
        self.assertIsNone(payload["current_step"])
        self.assertIsNone(payload["uptime_seconds"])
        self.assertIsNone(payload["workflow_run_status"])

    def test_workflow_status_reports_running_worker_and_current_step(self) -> None:
        workflow_run = create_workflow_run(
            self.connection,
            workflow_name="continuous-worker",
            triggered_by="continuous-worker",
            started_at="2026-04-08 12:00:00",
        )
        create_workflow_run_step(
            self.connection,
            workflow_run_id=workflow_run.id,
            step_name="crawl_openings",
            started_at="2026-04-08 12:00:05",
        )
        finished_run = create_workflow_run(
            self.connection,
            workflow_name="continuous-worker",
            triggered_by="continuous-worker",
            started_at="2026-04-07 12:00:00",
        )
        finish_workflow_run(
            self.connection,
            finished_run.id,
            status="ok",
            finished_at="2026-04-07 12:05:00",
            duration_seconds=300.0,
        )
        self.connection.commit()
        self._write_worker_lock({"pid": 4321, "started_at": "2026-04-08 12:00:00"})

        response = self.client.get("/api/v1/workflow/status")

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertTrue(payload["running"])
        self.assertEqual(payload["pid"], 4321)
        self.assertEqual(payload["started_at"], "2026-04-08 12:00:00")
        self.assertFalse(payload["stop_requested"])
        self.assertEqual(payload["current_cycle"], workflow_run.id)
        self.assertEqual(payload["current_step"], "crawl_openings")
        self.assertIsInstance(payload["uptime_seconds"], int)
        self.assertGreaterEqual(payload["uptime_seconds"], 0)
        self.assertEqual(payload["workflow_run_status"], "running")
        self.assertEqual(payload["contract_status"], "running")

    def test_workflow_status_reports_stop_request_without_lock(self) -> None:
        self._write_worker_stop({"pid": 9999, "requested_at": "2026-04-08 12:10:00"})

        response = self.client.get("/api/v1/workflow/status")

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertFalse(payload["running"])
        self.assertTrue(payload["stop_requested"])
        self.assertIsNone(payload["current_cycle"])
        self.assertIsNone(payload["current_step"])

    def test_post_workflow_start_launches_background_worker(self) -> None:
        controller = self.app.state.workflow_controller
        started = threading.Event()
        captured: dict[str, object] = {}

        def fake_runner(data_dir: Path, sqlite_path: Path, config) -> dict[str, object]:
            captured["data_dir"] = data_dir
            captured["sqlite_path"] = sqlite_path
            captured["config"] = config
            started.set()
            return {"status": "ok", "cycles_completed": 1}

        controller._worker_runner = fake_runner

        response = self.client.post(
            "/api/v1/workflow/start",
            json={
                "once": True,
                "dry_run": True,
                "max_cycles": 1,
                "max_sources_crawl": 2,
                "max_cv_generations": 4,
            },
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertEqual(payload["status"], "starting")
        self.assertEqual(payload["mode"], "once")
        self.assertTrue(payload["dry_run"])
        self.assertEqual(payload["thread_name"], "fastjobcrawler-workflow")
        self.assertTrue(started.wait(2.0))

        config = captured["config"]
        self.assertEqual(captured["data_dir"], self.app.state.runtime_config.paths.data_dir)
        self.assertEqual(captured["sqlite_path"], self.app.state.sqlite_path)
        self.assertEqual(config.mode, "once")
        self.assertEqual(config.max_cycles, 1)
        self.assertTrue(config.dry_run)
        self.assertEqual(config.budget.max_sources_to_crawl, 2)
        self.assertEqual(config.budget.max_cv_generations, 4)

    def test_post_workflow_start_rejects_existing_worker(self) -> None:
        self._write_worker_lock({"pid": 4321, "started_at": "2026-04-08 12:00:00"})

        response = self.client.post("/api/v1/workflow/start", json={})

        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            response.json(),
            {
                "error": {
                    "code": "WORKFLOW_ALREADY_RUNNING",
                    "message": "Workflow worker is already running",
                    "details": {
                        "lock_info": {"pid": 4321, "started_at": "2026-04-08 12:00:00"}
                    },
                },
            },
        )

    def test_post_workflow_stop_requests_graceful_stop(self) -> None:
        self._write_worker_lock({"pid": 4321, "started_at": "2026-04-08 12:00:00"})

        response = self.client.post("/api/v1/workflow/stop")

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertEqual(payload["status"], "stop_requested")
        self.assertEqual(payload["lock_info"]["pid"], 4321)
        self.assertTrue(
            (self.app.state.runtime_config.paths.data_dir / "worker.stop").exists()
        )

    def test_post_workflow_stop_reports_already_requested(self) -> None:
        self._write_worker_lock({"pid": 4321, "started_at": "2026-04-08 12:00:00"})
        self._write_worker_stop({"pid": 9999, "requested_at": "2026-04-08 12:10:00"})

        response = self.client.post("/api/v1/workflow/stop")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["data"]["status"], "already_requested")

    def test_post_workflow_stop_rejects_when_worker_missing(self) -> None:
        response = self.client.post("/api/v1/workflow/stop")

        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            response.json(),
            {
                "error": {
                    "code": "WORKFLOW_NOT_RUNNING",
                    "message": "Workflow worker is not running",
                },
            },
        )

    def test_post_workflow_pause_requests_graceful_pause(self) -> None:
        self._write_worker_lock({"pid": 4321, "started_at": "2026-04-08 12:00:00"})

        response = self.client.post("/api/v1/workflow/pause")

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertEqual(payload["status"], "pause_requested")
        self.assertEqual(payload["lock_info"]["pid"], 4321)
        self.assertTrue(
            (self.app.state.runtime_config.paths.data_dir / "worker.stop").exists()
        )

    def test_post_workflow_pause_reports_already_requested(self) -> None:
        self._write_worker_lock({"pid": 4321, "started_at": "2026-04-08 12:00:00"})
        self._write_worker_stop({"pid": 9999, "requested_at": "2026-04-08 12:10:00"})

        response = self.client.post("/api/v1/workflow/pause")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["data"]["status"], "already_requested")

    def test_post_workflow_pause_rejects_when_worker_missing(self) -> None:
        response = self.client.post("/api/v1/workflow/pause")

        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            response.json(),
            {
                "error": {
                    "code": "WORKFLOW_NOT_RUNNING",
                    "message": "Workflow worker is not running",
                },
            },
        )

    def test_post_workflow_resume_launches_background_worker(self) -> None:
        controller = self.app.state.workflow_controller
        started = threading.Event()
        captured: dict[str, object] = {}

        def fake_runner(data_dir: Path, sqlite_path: Path, config) -> dict[str, object]:
            captured["data_dir"] = data_dir
            captured["sqlite_path"] = sqlite_path
            captured["config"] = config
            started.set()
            return {"status": "ok", "cycles_completed": 1}

        controller._worker_runner = fake_runner

        response = self.client.post(
            "/api/v1/workflow/resume",
            json={
                "once": True,
                "dry_run": True,
                "max_cycles": 1,
                "max_candidate_promotions": 5,
            },
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertEqual(payload["status"], "starting")
        self.assertEqual(payload["mode"], "once")
        self.assertTrue(payload["dry_run"])
        self.assertEqual(payload["thread_name"], "fastjobcrawler-workflow")
        self.assertTrue(started.wait(2.0))

        config = captured["config"]
        self.assertEqual(captured["data_dir"], self.app.state.runtime_config.paths.data_dir)
        self.assertEqual(captured["sqlite_path"], self.app.state.sqlite_path)
        self.assertEqual(config.mode, "once")
        self.assertEqual(config.max_cycles, 1)
        self.assertTrue(config.dry_run)
        self.assertEqual(config.budget.max_candidate_promotions, 5)

    def test_post_workflow_resume_rejects_existing_worker(self) -> None:
        self._write_worker_lock({"pid": 4321, "started_at": "2026-04-08 12:00:00"})

        response = self.client.post("/api/v1/workflow/resume", json={})

        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["error"]["code"], "WORKFLOW_ALREADY_RUNNING")

    @patch("app.server.services.workflow_control._get_step_fn")
    def test_post_workflow_step_executes_supported_step(self, mock_get_step_fn) -> None:
        def fake_step(connection, budget, dry_run):
            self.assertTrue(dry_run)
            self.assertEqual(budget.max_sources_to_expand, 3)
            return {"status": "ok", "expanded": 3}

        mock_get_step_fn.return_value = fake_step

        response = self.client.post(
            "/api/v1/workflow/step",
            json={
                "step_name": "source_expansion",
                "dry_run": True,
                "max_sources_expand": 3,
            },
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["step_name"], "source_expansion")
        self.assertTrue(payload["dry_run"])
        self.assertEqual(payload["result"], {"status": "ok", "expanded": 3})

    def test_post_workflow_step_rejects_invalid_step(self) -> None:
        response = self.client.post(
            "/api/v1/workflow/step",
            json={"step_name": "not-a-step"},
        )

        self.assertEqual(response.status_code, 400)
        payload = response.json()
        self.assertEqual(payload["error"]["code"], "WORKFLOW_STEP_INVALID")
        self.assertIn("supported_steps", payload["error"]["details"])

    def test_post_workflow_step_rejects_when_worker_running(self) -> None:
        self._write_worker_lock({"pid": 4321, "started_at": "2026-04-08 12:00:00"})

        response = self.client.post(
            "/api/v1/workflow/step",
            json={"step_name": "source_expansion"},
        )

        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["error"]["code"], "WORKFLOW_ALREADY_RUNNING")

    @patch("app.server.services.workflow_control._get_step_fn")
    def test_post_workflow_step_reports_execution_error(self, mock_get_step_fn) -> None:
        def fake_step(connection, budget, dry_run):
            raise RuntimeError("boom")

        mock_get_step_fn.return_value = fake_step

        response = self.client.post(
            "/api/v1/workflow/step",
            json={"step_name": "source_expansion"},
        )

        self.assertEqual(response.status_code, 500)
        self.assertEqual(
            response.json(),
            {
                "error": {
                    "code": "WORKFLOW_STEP_FAILED",
                    "message": "Workflow step failed: source_expansion",
                    "details": {
                        "step_name": "source_expansion",
                        "reason": "boom",
                    },
                },
            },
        )

    @patch("app.server.services.workflow_control._get_step_fn")
    def test_workflow_step_default_dry_run_is_true(self, mock_get_step_fn) -> None:
        """WorkflowControlPayload must default dry_run=True (INIT-0153-A safety gate)."""
        captured: list[bool] = []

        def fake_step(connection, budget, dry_run):
            captured.append(dry_run)
            return {"status": "ok"}

        mock_get_step_fn.return_value = fake_step

        response = self.client.post(
            "/api/v1/workflow/step",
            json={"step_name": "source_expansion"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(captured), 1)
        self.assertTrue(captured[0], "dry_run must default to True; live pipeline must be opt-in")

    def test_list_workflow_runs_returns_paginated_filtered_runs(self) -> None:
        run_a = create_workflow_run(
            self.connection,
            workflow_name="continuous-worker",
            triggered_by="continuous-worker",
            started_at="2026-04-08 12:00:00",
        )
        finish_workflow_run(
            self.connection,
            run_a.id,
            status="ok",
            finished_at="2026-04-08 12:01:00",
            duration_seconds=60.0,
            summary_json=json.dumps({"status": "ok", "cycle": 1}, sort_keys=True),
        )

        run_b = create_workflow_run(
            self.connection,
            workflow_name="continuous-worker",
            triggered_by="continuous-worker",
            started_at="2026-04-08 13:00:00",
        )
        finish_workflow_run(
            self.connection,
            run_b.id,
            status="error",
            finished_at="2026-04-08 13:01:00",
            duration_seconds=60.0,
            error_message="boom",
        )

        run_c = create_workflow_run(
            self.connection,
            workflow_name="other-workflow",
            triggered_by="cli",
            started_at="2026-04-08 14:00:00",
        )
        finish_workflow_run(
            self.connection,
            run_c.id,
            status="ok",
            finished_at="2026-04-08 14:02:00",
            duration_seconds=120.0,
        )
        self.connection.commit()

        response = self.client.get(
            "/api/v1/workflow/runs",
            params={
                "workflow_name": "continuous-worker",
                "status": "ok",
                "limit": 1,
                "offset": 0,
            },
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["total"], 1)
        self.assertEqual(payload["limit"], 1)
        self.assertEqual(payload["offset"], 0)
        self.assertEqual(payload["pagination"]["total"], 1)
        self.assertEqual(payload["pagination"]["limit"], 1)
        self.assertEqual(payload["pagination"]["offset"], 0)
        self.assertFalse(payload["pagination"]["has_more"])
        self.assertEqual(payload["items"], payload["data"])
        self.assertEqual(len(payload["data"]), 1)
        record = payload["data"][0]
        self.assertEqual(record["id"], run_a.id)
        self.assertEqual(record["workflow_name"], "continuous-worker")
        self.assertEqual(record["status"], "ok")
        self.assertEqual(record["contract_status"], "completed")
        self.assertEqual(record["summary"], {"status": "ok", "cycle": 1})
        self.assertTrue(record["dry_run"] is False)

    def test_list_workflow_runs_offset_paginates(self) -> None:
        first = create_workflow_run(self.connection, workflow_name="continuous-worker")
        second = create_workflow_run(self.connection, workflow_name="continuous-worker")
        third = create_workflow_run(self.connection, workflow_name="continuous-worker")
        self.connection.commit()

        response = self.client.get(
            "/api/v1/workflow/runs",
            params={"limit": 1, "offset": 1},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["total"], 3)
        self.assertEqual(len(payload["data"]), 1)
        self.assertEqual(payload["data"][0]["id"], second.id)
        self.assertNotEqual(payload["data"][0]["id"], first.id)
        self.assertNotEqual(payload["data"][0]["id"], third.id)

    def test_get_workflow_run_returns_detail_with_steps(self) -> None:
        workflow_run = create_workflow_run(
            self.connection,
            workflow_name="continuous-worker",
            triggered_by="continuous-worker",
            started_at="2026-04-08 12:00:00",
        )
        step_one = create_workflow_run_step(
            self.connection,
            workflow_run_id=workflow_run.id,
            step_name="seed_discovery",
            started_at="2026-04-08 12:00:05",
        )
        step_two = create_workflow_run_step(
            self.connection,
            workflow_run_id=workflow_run.id,
            step_name="crawl_openings",
            started_at="2026-04-08 12:00:10",
        )
        finish_workflow_run_step(
            self.connection,
            step_one.id,
            status="ok",
            finished_at="2026-04-08 12:00:08",
            duration_seconds=3.0,
            summary_json=json.dumps({"candidates_created": 2}, sort_keys=True),
        )
        finish_workflow_run_step(
            self.connection,
            step_two.id,
            status="error",
            finished_at="2026-04-08 12:00:20",
            duration_seconds=10.0,
            error_message="network failure",
        )
        finish_workflow_run(
            self.connection,
            workflow_run.id,
            status="error",
            finished_at="2026-04-08 12:00:25",
            duration_seconds=25.0,
            summary_json=json.dumps({"step_failed": "crawl_openings"}, sort_keys=True),
            error_message="network failure",
        )
        self.connection.commit()

        response = self.client.get(f"/api/v1/workflow/runs/{workflow_run.id}")

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertEqual(payload["id"], workflow_run.id)
        self.assertEqual(payload["workflow_name"], "continuous-worker")
        self.assertEqual(payload["status"], "error")
        self.assertEqual(payload["contract_status"], "failed")
        self.assertEqual(payload["summary"], {"step_failed": "crawl_openings"})
        self.assertEqual(len(payload["steps"]), 2)
        self.assertEqual(payload["steps"][0]["step_name"], "seed_discovery")
        self.assertEqual(payload["steps"][0]["summary"], {"candidates_created": 2})
        self.assertEqual(payload["steps"][1]["step_name"], "crawl_openings")
        self.assertIsNone(payload["steps"][1]["summary"])
        self.assertEqual(payload["steps"][1]["error_message"], "network failure")
        self.assertEqual(
            payload["target_profile_summary"],
            {
                "target_roles": ["restaurant server"],
                "target_locations": ["lyon"],
                "target_countries": ["fr"],
                "remote_policy": "no_remote",
                "is_compat_default": False,
            },
        )
        self.assertNotIn("display_name", payload["target_profile_summary"])
        self.assertNotIn("cv_text", payload["target_profile_summary"])
        self.assertNotIn("notes", payload["target_profile_summary"])

    def test_get_latest_workflow_run_returns_latest_detail(self) -> None:
        older = create_workflow_run(
            self.connection,
            workflow_name="continuous-worker",
            started_at="2026-04-08 09:00:00",
        )
        finish_workflow_run(
            self.connection,
            older.id,
            status="ok",
            finished_at="2026-04-08 09:01:00",
            duration_seconds=60.0,
        )
        newer = create_workflow_run(
            self.connection,
            workflow_name="continuous-worker",
            started_at="2026-04-08 10:00:00",
        )
        create_workflow_run_step(
            self.connection,
            workflow_run_id=newer.id,
            step_name="master_tracker_refresh",
            started_at="2026-04-08 10:00:05",
        )
        finish_workflow_run(
            self.connection,
            newer.id,
            status="ok",
            finished_at="2026-04-08 10:02:00",
            duration_seconds=120.0,
        )
        self.connection.commit()

        response = self.client.get(
            "/api/v1/workflow/runs/latest",
            params={"workflow_name": "continuous-worker"},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertEqual(payload["id"], newer.id)
        self.assertEqual(payload["workflow_name"], "continuous-worker")
        self.assertEqual(len(payload["steps"]), 1)
        self.assertEqual(payload["steps"][0]["step_name"], "master_tracker_refresh")
        self.assertEqual(
            payload["target_profile_summary"],
            {
                "target_roles": ["restaurant server"],
                "target_locations": ["lyon"],
                "target_countries": ["fr"],
                "remote_policy": "no_remote",
                "is_compat_default": False,
            },
        )

    def test_not_found_routes_return_api_error_shape(self) -> None:
        detail_response = self.client.get("/api/v1/workflow/runs/999")
        self.assertEqual(detail_response.status_code, 404)
        self.assertEqual(
            detail_response.json(),
            {
                "error": {
                    "code": "WORKFLOW_RUN_NOT_FOUND",
                    "message": "Workflow run not found: 999",
                },
            },
        )

        latest_response = self.client.get("/api/v1/workflow/runs/latest")
        self.assertEqual(latest_response.status_code, 404)
        self.assertEqual(
            latest_response.json(),
            {
                "error": {
                    "code": "WORKFLOW_RUN_NOT_FOUND",
                    "message": "No workflow runs found",
                },
            },
        )


class WorkflowStartConsentGateTests(unittest.TestCase):
    """workflow/start requires automation_permission when dry_run=False (INIT-0153-B)."""

    def setUp(self) -> None:
        self._temp_dir = tempfile.TemporaryDirectory()
        self.root_dir = Path(self._temp_dir.name)
        self.app = create_app(root_dir=self.root_dir)
        self.connection = connect_database(self.app.state.sqlite_path)
        self.client = TestClient(self.app)
        token, _session = create_session(self.connection, 1, label="workflow-consent-test")
        self.connection.commit()
        _seed_target_profile(self.connection, 1)
        self.client.headers.update({"Authorization": f"Bearer {token}"})

    def tearDown(self) -> None:
        self.client.close()
        self.connection.close()
        self._temp_dir.cleanup()

    def _grant_automation_consent(self) -> None:
        resp = self.client.put(
            "/api/v1/game/consent",
            json={"automation_permission": True},
        )
        self.assertEqual(resp.status_code, 200)

    def test_start_live_blocked_without_consent(self) -> None:
        resp = self.client.post("/api/v1/workflow/start", json={"dry_run": False})
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(resp.json()["detail"], "AUTOMATION_CONSENT_REQUIRED")

    def test_start_default_dry_run_allowed_without_consent(self) -> None:
        """Default payload (dry_run=True) must not be blocked by consent gate."""
        controller = self.app.state.workflow_controller
        started = []

        def fake_runner(data_dir, sqlite_path, config):
            started.append(config.dry_run)
            return {"status": "ok", "cycles_completed": 0}

        controller._worker_runner = fake_runner

        resp = self.client.post("/api/v1/workflow/start", json={})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["data"]["status"], "starting")

    def test_start_explicit_dry_run_true_allowed_without_consent(self) -> None:
        controller = self.app.state.workflow_controller

        def fake_runner(data_dir, sqlite_path, config):
            return {"status": "ok", "cycles_completed": 0}

        controller._worker_runner = fake_runner

        resp = self.client.post("/api/v1/workflow/start", json={"dry_run": True})
        self.assertEqual(resp.status_code, 200)

    def test_start_live_allowed_with_consent(self) -> None:
        self._grant_automation_consent()
        controller = self.app.state.workflow_controller

        def fake_runner(data_dir, sqlite_path, config):
            return {"status": "ok", "cycles_completed": 0}

        controller._worker_runner = fake_runner

        resp = self.client.post("/api/v1/workflow/start", json={"dry_run": False})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["data"]["status"], "starting")
        self.assertFalse(resp.json()["data"]["dry_run"])

    def test_start_live_blocked_after_consent_revoked(self) -> None:
        self._grant_automation_consent()
        self.client.put("/api/v1/game/consent", json={"automation_permission": False})
        resp = self.client.post("/api/v1/workflow/start", json={"dry_run": False})
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(resp.json()["detail"], "AUTOMATION_CONSENT_REQUIRED")


class WorkflowStartAuditTests(unittest.TestCase):
    """INIT-0153-E: live_action_audit_log rows are written at workflow/start consent-gate boundary."""

    def setUp(self) -> None:
        self._temp_dir = tempfile.TemporaryDirectory()
        self.root_dir = Path(self._temp_dir.name)
        self.app = create_app(root_dir=self.root_dir)
        self.connection = connect_database(self.app.state.sqlite_path)
        self.client = TestClient(self.app)
        token, _session = create_session(self.connection, 1, label="workflow-audit-test")
        self.connection.commit()
        _seed_target_profile(self.connection, 1)
        self.client.headers.update({"Authorization": f"Bearer {token}"})

    def tearDown(self) -> None:
        self.client.close()
        self.connection.close()
        self._temp_dir.cleanup()

    def _grant_automation_consent(self) -> None:
        resp = self.client.put(
            "/api/v1/game/consent",
            json={"automation_permission": True},
        )
        self.assertEqual(resp.status_code, 200)

    def _audit_rows(self) -> list:
        from app.db.persistence.live_action_audit import list_live_action_audit_entries
        return list_live_action_audit_entries(self.connection)

    def test_start_live_blocked_writes_audit_row(self) -> None:
        resp = self.client.post("/api/v1/workflow/start", json={"dry_run": False})

        self.assertEqual(resp.status_code, 403)
        rows = self._audit_rows()
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["action_type"], "workflow_start")
        self.assertFalse(row["allowed"])
        self.assertEqual(row["status"], "blocked")
        self.assertEqual(row["consent_key"], "automation_permission")
        self.assertEqual(row["error_code"], "AUTOMATION_CONSENT_REQUIRED")
        self.assertFalse(row["dry_run"])
        self.assertEqual(row["target_type"], "workflow")
        self.assertEqual(row["target_id"], "start")

    def test_start_live_allowed_writes_audit_row(self) -> None:
        self._grant_automation_consent()

        def fake_runner(data_dir, sqlite_path, config):
            return {"status": "ok", "cycles_completed": 0}

        self.app.state.workflow_controller._worker_runner = fake_runner

        resp = self.client.post("/api/v1/workflow/start", json={"dry_run": False})

        self.assertEqual(resp.status_code, 200)
        rows = [r for r in self._audit_rows() if r["action_type"] == "workflow_start" and not r["dry_run"]]
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertTrue(row["allowed"])
        self.assertEqual(row["status"], "allowed")
        self.assertEqual(row["consent_key"], "automation_permission")
        self.assertTrue(row["consent_value"])

    def test_start_default_dry_run_writes_audit_row(self) -> None:
        """Default payload (dry_run=True) writes an audit row with dry_run=True, allowed=True."""
        def fake_runner(data_dir, sqlite_path, config):
            return {"status": "ok", "cycles_completed": 0}

        self.app.state.workflow_controller._worker_runner = fake_runner

        resp = self.client.post("/api/v1/workflow/start", json={})

        self.assertEqual(resp.status_code, 200)
        rows = [r for r in self._audit_rows() if r["action_type"] == "workflow_start" and r["dry_run"]]
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertTrue(row["dry_run"])
        self.assertTrue(row["allowed"])
        self.assertEqual(row["status"], "allowed")
        self.assertEqual(row["consent_key"], "automation_permission")


class WorkflowStepConsentGateTests(unittest.TestCase):
    """workflow/step requires automation_permission when dry_run=False (INIT-0153-F)."""

    def setUp(self) -> None:
        self._temp_dir = tempfile.TemporaryDirectory()
        self.root_dir = Path(self._temp_dir.name)
        self.app = create_app(root_dir=self.root_dir)
        self.connection = connect_database(self.app.state.sqlite_path)
        self.client = TestClient(self.app)
        token, _session = create_session(self.connection, 1, label="step-consent-test")
        self.connection.commit()
        _seed_target_profile(self.connection, 1)
        self.client.headers.update({"Authorization": f"Bearer {token}"})

    def tearDown(self) -> None:
        self.client.close()
        self.connection.close()
        self._temp_dir.cleanup()

    def _grant_automation_consent(self) -> None:
        resp = self.client.put(
            "/api/v1/game/consent",
            json={"automation_permission": True},
        )
        self.assertEqual(resp.status_code, 200)

    def test_step_live_blocked_without_consent(self) -> None:
        resp = self.client.post(
            "/api/v1/workflow/step",
            json={"step_name": "source_expansion", "dry_run": False},
        )
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(resp.json()["detail"], "AUTOMATION_CONSENT_REQUIRED")

    @patch("app.server.services.workflow_control._get_step_fn")
    def test_step_default_dry_run_allowed_without_consent(self, mock_get_step_fn) -> None:
        """Default payload (dry_run=True) must not be blocked by consent gate."""
        def fake_step(connection, budget, dry_run):
            return {"status": "ok"}

        mock_get_step_fn.return_value = fake_step

        resp = self.client.post(
            "/api/v1/workflow/step",
            json={"step_name": "source_expansion"},
        )
        self.assertEqual(resp.status_code, 200)

    @patch("app.server.services.workflow_control._get_step_fn")
    def test_step_explicit_dry_run_true_allowed_without_consent(self, mock_get_step_fn) -> None:
        def fake_step(connection, budget, dry_run):
            return {"status": "ok"}

        mock_get_step_fn.return_value = fake_step

        resp = self.client.post(
            "/api/v1/workflow/step",
            json={"step_name": "source_expansion", "dry_run": True},
        )
        self.assertEqual(resp.status_code, 200)

    @patch("app.server.services.workflow_control._get_step_fn")
    def test_step_live_allowed_with_consent(self, mock_get_step_fn) -> None:
        self._grant_automation_consent()

        def fake_step(connection, budget, dry_run):
            return {"status": "ok"}

        mock_get_step_fn.return_value = fake_step

        resp = self.client.post(
            "/api/v1/workflow/step",
            json={"step_name": "source_expansion", "dry_run": False},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["data"]["status"], "ok")
        self.assertFalse(resp.json()["data"]["dry_run"])

    def test_step_live_blocked_after_consent_revoked(self) -> None:
        self._grant_automation_consent()
        self.client.put("/api/v1/game/consent", json={"automation_permission": False})
        resp = self.client.post(
            "/api/v1/workflow/step",
            json={"step_name": "source_expansion", "dry_run": False},
        )
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(resp.json()["detail"], "AUTOMATION_CONSENT_REQUIRED")


class WorkflowStepAuditTests(unittest.TestCase):
    """INIT-0153-F: live_action_audit_log rows written at workflow/step consent-gate boundary."""

    def setUp(self) -> None:
        self._temp_dir = tempfile.TemporaryDirectory()
        self.root_dir = Path(self._temp_dir.name)
        self.app = create_app(root_dir=self.root_dir)
        self.connection = connect_database(self.app.state.sqlite_path)
        self.client = TestClient(self.app)
        token, _session = create_session(self.connection, 1, label="step-audit-test")
        self.connection.commit()
        _seed_target_profile(self.connection, 1)
        self.client.headers.update({"Authorization": f"Bearer {token}"})

    def tearDown(self) -> None:
        self.client.close()
        self.connection.close()
        self._temp_dir.cleanup()

    def _grant_automation_consent(self) -> None:
        resp = self.client.put(
            "/api/v1/game/consent",
            json={"automation_permission": True},
        )
        self.assertEqual(resp.status_code, 200)

    def _audit_rows(self) -> list:
        from app.db.persistence.live_action_audit import list_live_action_audit_entries
        return list_live_action_audit_entries(self.connection)

    def test_step_live_blocked_writes_audit_row(self) -> None:
        resp = self.client.post(
            "/api/v1/workflow/step",
            json={"step_name": "source_expansion", "dry_run": False},
        )
        self.assertEqual(resp.status_code, 403)
        rows = [r for r in self._audit_rows() if r["action_type"] == "workflow_step"]
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertFalse(row["allowed"])
        self.assertEqual(row["status"], "blocked")
        self.assertEqual(row["consent_key"], "automation_permission")
        self.assertEqual(row["error_code"], "AUTOMATION_CONSENT_REQUIRED")
        self.assertFalse(row["dry_run"])
        self.assertEqual(row["target_type"], "workflow")
        self.assertEqual(row["target_id"], "step")

    @patch("app.server.services.workflow_control._get_step_fn")
    def test_step_live_allowed_writes_audit_row(self, mock_get_step_fn) -> None:
        self._grant_automation_consent()

        def fake_step(connection, budget, dry_run):
            return {"status": "ok"}

        mock_get_step_fn.return_value = fake_step

        resp = self.client.post(
            "/api/v1/workflow/step",
            json={"step_name": "source_expansion", "dry_run": False},
        )
        self.assertEqual(resp.status_code, 200)
        rows = [r for r in self._audit_rows() if r["action_type"] == "workflow_step" and not r["dry_run"]]
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertTrue(row["allowed"])
        self.assertEqual(row["status"], "allowed")
        self.assertEqual(row["consent_key"], "automation_permission")
        self.assertTrue(row["consent_value"])

    @patch("app.server.services.workflow_control._get_step_fn")
    def test_step_dry_run_writes_audit_row(self, mock_get_step_fn) -> None:
        """Default payload (dry_run=True) writes an audit row with dry_run=True, allowed=True."""
        def fake_step(connection, budget, dry_run):
            return {"status": "ok"}

        mock_get_step_fn.return_value = fake_step

        resp = self.client.post(
            "/api/v1/workflow/step",
            json={"step_name": "source_expansion"},
        )
        self.assertEqual(resp.status_code, 200)
        rows = [r for r in self._audit_rows() if r["action_type"] == "workflow_step" and r["dry_run"]]
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertTrue(row["dry_run"])
        self.assertTrue(row["allowed"])
        self.assertEqual(row["status"], "allowed")
        self.assertEqual(row["consent_key"], "automation_permission")


class WorkflowResumeConsentGateTests(unittest.TestCase):
    """workflow/resume requires automation_permission when dry_run=False (INIT-0153-F)."""

    def setUp(self) -> None:
        self._temp_dir = tempfile.TemporaryDirectory()
        self.root_dir = Path(self._temp_dir.name)
        self.app = create_app(root_dir=self.root_dir)
        self.connection = connect_database(self.app.state.sqlite_path)
        self.client = TestClient(self.app)
        token, _session = create_session(self.connection, 1, label="resume-consent-test")
        self.connection.commit()
        _seed_target_profile(self.connection, 1)
        self.client.headers.update({"Authorization": f"Bearer {token}"})

    def tearDown(self) -> None:
        self.client.close()
        self.connection.close()
        self._temp_dir.cleanup()

    def _grant_automation_consent(self) -> None:
        resp = self.client.put(
            "/api/v1/game/consent",
            json={"automation_permission": True},
        )
        self.assertEqual(resp.status_code, 200)

    def test_resume_live_blocked_without_consent(self) -> None:
        resp = self.client.post("/api/v1/workflow/resume", json={"dry_run": False})
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(resp.json()["detail"], "AUTOMATION_CONSENT_REQUIRED")

    def test_resume_default_dry_run_allowed_without_consent(self) -> None:
        """Default payload (dry_run=True) must not be blocked by consent gate."""
        controller = self.app.state.workflow_controller

        def fake_runner(data_dir, sqlite_path, config):
            return {"status": "ok", "cycles_completed": 0}

        controller._worker_runner = fake_runner

        resp = self.client.post("/api/v1/workflow/resume", json={})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["data"]["status"], "starting")

    def test_resume_explicit_dry_run_true_allowed_without_consent(self) -> None:
        controller = self.app.state.workflow_controller

        def fake_runner(data_dir, sqlite_path, config):
            return {"status": "ok", "cycles_completed": 0}

        controller._worker_runner = fake_runner

        resp = self.client.post("/api/v1/workflow/resume", json={"dry_run": True})
        self.assertEqual(resp.status_code, 200)

    def test_resume_live_allowed_with_consent(self) -> None:
        self._grant_automation_consent()
        controller = self.app.state.workflow_controller

        def fake_runner(data_dir, sqlite_path, config):
            return {"status": "ok", "cycles_completed": 0}

        controller._worker_runner = fake_runner

        resp = self.client.post("/api/v1/workflow/resume", json={"dry_run": False})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["data"]["status"], "starting")
        self.assertFalse(resp.json()["data"]["dry_run"])

    def test_resume_live_blocked_after_consent_revoked(self) -> None:
        self._grant_automation_consent()
        self.client.put("/api/v1/game/consent", json={"automation_permission": False})
        resp = self.client.post("/api/v1/workflow/resume", json={"dry_run": False})
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(resp.json()["detail"], "AUTOMATION_CONSENT_REQUIRED")


class WorkflowResumeAuditTests(unittest.TestCase):
    """INIT-0153-F: live_action_audit_log rows written at workflow/resume consent-gate boundary."""

    def setUp(self) -> None:
        self._temp_dir = tempfile.TemporaryDirectory()
        self.root_dir = Path(self._temp_dir.name)
        self.app = create_app(root_dir=self.root_dir)
        self.connection = connect_database(self.app.state.sqlite_path)
        self.client = TestClient(self.app)
        token, _session = create_session(self.connection, 1, label="resume-audit-test")
        self.connection.commit()
        _seed_target_profile(self.connection, 1)
        self.client.headers.update({"Authorization": f"Bearer {token}"})

    def tearDown(self) -> None:
        self.client.close()
        self.connection.close()
        self._temp_dir.cleanup()

    def _grant_automation_consent(self) -> None:
        resp = self.client.put(
            "/api/v1/game/consent",
            json={"automation_permission": True},
        )
        self.assertEqual(resp.status_code, 200)

    def _audit_rows(self) -> list:
        from app.db.persistence.live_action_audit import list_live_action_audit_entries
        return list_live_action_audit_entries(self.connection)

    def test_resume_live_blocked_writes_audit_row(self) -> None:
        resp = self.client.post("/api/v1/workflow/resume", json={"dry_run": False})
        self.assertEqual(resp.status_code, 403)
        rows = [r for r in self._audit_rows() if r["action_type"] == "workflow_resume"]
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertFalse(row["allowed"])
        self.assertEqual(row["status"], "blocked")
        self.assertEqual(row["consent_key"], "automation_permission")
        self.assertEqual(row["error_code"], "AUTOMATION_CONSENT_REQUIRED")
        self.assertFalse(row["dry_run"])
        self.assertEqual(row["target_type"], "workflow")
        self.assertEqual(row["target_id"], "resume")

    def test_resume_live_allowed_writes_audit_row(self) -> None:
        self._grant_automation_consent()

        def fake_runner(data_dir, sqlite_path, config):
            return {"status": "ok", "cycles_completed": 0}

        self.app.state.workflow_controller._worker_runner = fake_runner

        resp = self.client.post("/api/v1/workflow/resume", json={"dry_run": False})
        self.assertEqual(resp.status_code, 200)
        rows = [r for r in self._audit_rows() if r["action_type"] == "workflow_resume" and not r["dry_run"]]
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertTrue(row["allowed"])
        self.assertEqual(row["status"], "allowed")
        self.assertEqual(row["consent_key"], "automation_permission")
        self.assertTrue(row["consent_value"])

    def test_resume_dry_run_writes_audit_row(self) -> None:
        """Default payload (dry_run=True) writes an audit row with dry_run=True, allowed=True."""
        def fake_runner(data_dir, sqlite_path, config):
            return {"status": "ok", "cycles_completed": 0}

        self.app.state.workflow_controller._worker_runner = fake_runner

        resp = self.client.post("/api/v1/workflow/resume", json={})
        self.assertEqual(resp.status_code, 200)
        rows = [r for r in self._audit_rows() if r["action_type"] == "workflow_resume" and r["dry_run"]]
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertTrue(row["dry_run"])
        self.assertTrue(row["allowed"])
        self.assertEqual(row["status"], "allowed")
        self.assertEqual(row["consent_key"], "automation_permission")


# ---------------------------------------------------------------------------
# INIT-0154-B: workflow start/step/resume require an active target profile
# ---------------------------------------------------------------------------

class WorkflowTargetProfileGateTests(unittest.TestCase):
    """workflow/start, workflow/step, and workflow/resume require an active
    (non-COMPATIBILITY_DEFAULT) TargetProfile before they will run (INIT-0154-B).

    No onboarding profile_data is seeded in setUp — each test seeds (or
    deliberately omits) a profile to prove the gate's behavior explicitly.
    """

    def setUp(self) -> None:
        self._temp_dir = tempfile.TemporaryDirectory()
        self.root_dir = Path(self._temp_dir.name)
        self.app = create_app(root_dir=self.root_dir)
        self.connection = connect_database(self.app.state.sqlite_path)
        self.client = TestClient(self.app)
        token, _session = create_session(self.connection, 1, label="profile-gate-test")
        self.connection.commit()
        self.client.headers.update({"Authorization": f"Bearer {token}"})

    def tearDown(self) -> None:
        self.client.close()
        self.connection.close()
        self._temp_dir.cleanup()

    def _seed_profile(self, profile_data: dict[str, object]) -> None:
        save_profile_step(self.connection, 1, profile_data)
        self.connection.commit()

    def test_start_without_target_profile_returns_422(self) -> None:
        resp = self.client.post("/api/v1/workflow/start", json={})
        self.assertEqual(resp.status_code, 422)
        self.assertEqual(resp.json()["error"]["code"], "TARGET_PROFILE_REQUIRED")

    def test_resume_without_target_profile_returns_422(self) -> None:
        resp = self.client.post("/api/v1/workflow/resume", json={})
        self.assertEqual(resp.status_code, 422)
        self.assertEqual(resp.json()["error"]["code"], "TARGET_PROFILE_REQUIRED")

    def test_step_without_target_profile_returns_422(self) -> None:
        resp = self.client.post(
            "/api/v1/workflow/step",
            json={"step_name": "source_expansion", "dry_run": True},
        )
        self.assertEqual(resp.status_code, 422)
        self.assertEqual(resp.json()["error"]["code"], "TARGET_PROFILE_REQUIRED")

    def _use_fake_worker_runner(self) -> None:
        """Replace the real worker loop so /start and /resume don't spawn a
        background thread that outlives the test (and locks the SQLite file
        on Windows during TemporaryDirectory cleanup)."""
        controller = self.app.state.workflow_controller

        def fake_runner(data_dir, sqlite_path, config):
            return {"status": "ok", "cycles_completed": 0}

        controller._worker_runner = fake_runner

    def test_start_with_restaurant_profile_is_allowed(self) -> None:
        self._use_fake_worker_runner()
        self._seed_profile({
            "display_name": "Camille",
            "target_roles": ["serveur de restaurant", "commis de cuisine"],
            "target_locations": ["lyon"],
            "target_countries": ["fr"],
            "remote_policy": "no_remote",
        })
        resp = self.client.post("/api/v1/workflow/start", json={})
        self.assertEqual(resp.status_code, 200)

    def test_start_with_administrative_assistant_profile_is_allowed(self) -> None:
        self._use_fake_worker_runner()
        self._seed_profile({
            "display_name": "Nadia",
            "target_roles": ["assistante administrative", "secrétaire"],
            "target_locations": ["nantes"],
            "target_countries": ["fr"],
            "remote_policy": "hybrid",
        })
        resp = self.client.post("/api/v1/workflow/resume", json={})
        self.assertEqual(resp.status_code, 200)

    def test_step_with_healthcare_profile_is_allowed(self) -> None:
        self._seed_profile({
            "display_name": "Yasmine",
            "target_roles": ["infirmière", "aide-soignante"],
            "target_locations": ["bordeaux"],
            "target_countries": ["fr"],
            "remote_policy": "no_remote",
        })
        with patch("app.server.services.workflow_control._get_step_fn") as mock_get_step_fn:
            mock_get_step_fn.return_value = lambda connection, budget, dry_run: {"status": "ok"}
            resp = self.client.post(
                "/api/v1/workflow/step",
                json={"step_name": "source_expansion", "dry_run": True},
            )
        self.assertEqual(resp.status_code, 200)

    def test_start_with_construction_profile_is_allowed(self) -> None:
        self._use_fake_worker_runner()
        self._seed_profile({
            "display_name": "Karim",
            "target_roles": ["maçon", "chef de chantier"],
            "target_locations": ["marseille"],
            "target_countries": ["fr"],
            "remote_policy": "no_remote",
        })
        resp = self.client.post("/api/v1/workflow/start", json={})
        self.assertEqual(resp.status_code, 200)

    def test_start_with_explicit_legacy_toulouse_tech_profile_is_allowed(self) -> None:
        """An explicitly-set Toulouse/tech profile is a real profile too — it is
        only the silent COMPATIBILITY_DEFAULT placeholder that must be rejected."""
        self._use_fake_worker_runner()
        self._seed_profile({
            "display_name": "Legacy Demo User",
            "target_roles": ["python developer", "data engineer"],
            "target_locations": ["toulouse"],
            "target_countries": ["fr"],
            "remote_policy": "remote_ok",
        })
        resp = self.client.post("/api/v1/workflow/start", json={})
        self.assertEqual(resp.status_code, 200)


class TargetProfileGateScopeTests(unittest.TestCase):
    """The INIT-0154-B gate must stay scoped to workflow run/step/resume.

    Onboarding, profile read/update, and catalog browsing must keep working
    for a user with no completed TargetProfile (COMPATIBILITY_DEFAULT) — those
    are exactly the routes a new user needs before they *can* complete their
    profile, and read-only catalog browsing does not score or recommend.
    """

    def setUp(self) -> None:
        self._temp_dir = tempfile.TemporaryDirectory()
        self.root_dir = Path(self._temp_dir.name)
        self.app = create_app(root_dir=self.root_dir)
        self.connection = connect_database(self.app.state.sqlite_path)
        self.client = TestClient(self.app)
        token, _session = create_session(self.connection, 1, label="profile-gate-scope-test")
        self.connection.commit()
        self.client.headers.update({"Authorization": f"Bearer {token}"})

    def tearDown(self) -> None:
        self.client.close()
        self.connection.close()
        self._temp_dir.cleanup()

    def test_onboarding_progress_is_not_blocked_without_target_profile(self) -> None:
        resp = self.client.get("/api/v1/onboarding/progress")
        self.assertEqual(resp.status_code, 200)

    def test_onboarding_step_is_not_blocked_without_target_profile(self) -> None:
        with patch(
            "app.server.routes.onboarding.reformulate_step",
            return_value={"remote_level": "full"},
        ):
            resp = self.client.post(
                "/api/v1/onboarding/step/1",
                json={"language": "fr", "answers": {"background": "Dev"}},
            )
        self.assertEqual(resp.status_code, 200)

    def test_profile_read_is_not_blocked_without_target_profile(self) -> None:
        resp = self.client.get("/api/v1/profile")
        self.assertEqual(resp.status_code, 200)

    def test_profile_update_is_not_blocked_without_target_profile(self) -> None:
        resp = self.client.put("/api/v1/profile", json={"remote_level": "full"})
        self.assertEqual(resp.status_code, 200)

    def test_companies_catalog_browsing_is_not_blocked_without_target_profile(self) -> None:
        resp = self.client.get("/api/v1/companies")
        self.assertEqual(resp.status_code, 200)

    def test_workflow_runs_listing_is_not_blocked_without_target_profile(self) -> None:
        resp = self.client.get("/api/v1/workflow/runs")
        self.assertEqual(resp.status_code, 200)

    def test_workflow_status_is_not_blocked_without_target_profile(self) -> None:
        resp = self.client.get("/api/v1/workflow/status")
        self.assertEqual(resp.status_code, 200)


if __name__ == "__main__":
    unittest.main()
