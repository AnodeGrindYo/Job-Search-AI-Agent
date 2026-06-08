"""Owner-scope tests for workflow run API routes."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.db import connect_database
from app.db.persistence import (
    create_workflow_run,
    create_workflow_run_step,
    finish_workflow_run,
)
from app.db.persistence.users import create_session, create_user
from app.onboarding.wizard import save_profile_step
from app.server import create_app


def _seed_target_profile(connection, user_id: int) -> None:
    """Seed a complete (non-compat-default) TargetProfile for ``user_id``.

    workflow/start, workflow/step, and workflow/resume require an active
    target profile (INIT-0154-B); each scoped owner needs their own.
    """
    save_profile_step(
        connection,
        user_id,
        {
            "display_name": f"Owner {user_id}",
            "target_roles": ["administrative assistant"],
            "target_locations": ["lyon"],
            "target_countries": ["fr"],
            "remote_policy": "no_remote",
        },
    )


class ServerWorkflowOwnerScopeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.app = create_app(root_dir=Path(self.tmpdir.name))
        self.client = TestClient(self.app)
        self.conn = connect_database(self.app.state.sqlite_path)

        token_a, _session_a = create_session(
            self.conn,
            1,
            label="workflow-owner-a",
        )
        self.user_b = create_user(
            self.conn,
            "workflow-owner-b@example.test",
            "Workflow Owner B",
        )
        token_b, _session_b = create_session(
            self.conn,
            self.user_b.id,
            label="workflow-owner-b",
        )
        _seed_target_profile(self.conn, 1)
        _seed_target_profile(self.conn, self.user_b.id)
        self.headers_a = {"Authorization": f"Bearer {token_a}"}
        self.headers_b = {"Authorization": f"Bearer {token_b}"}

        self.run_a = create_workflow_run(
            self.conn,
            user_id=1,
            workflow_name="continuous-worker",
            triggered_by="api",
            started_at="2026-06-03 09:00:00",
        )
        self.step_a = create_workflow_run_step(
            self.conn,
            workflow_run_id=self.run_a.id,
            step_name="seed_discovery",
            started_at="2026-06-03 09:00:01",
        )
        finish_workflow_run(
            self.conn,
            self.run_a.id,
            status="ok",
            finished_at="2026-06-03 09:01:00",
            duration_seconds=60.0,
        )

        self.run_b = create_workflow_run(
            self.conn,
            user_id=self.user_b.id,
            workflow_name="continuous-worker",
            triggered_by="api",
            started_at="2026-06-03 10:00:00",
        )
        self.step_b = create_workflow_run_step(
            self.conn,
            workflow_run_id=self.run_b.id,
            step_name="crawl_openings",
            started_at="2026-06-03 10:00:01",
        )
        finish_workflow_run(
            self.conn,
            self.run_b.id,
            status="error",
            finished_at="2026-06-03 10:01:00",
            duration_seconds=60.0,
            error_message="owned failure",
        )
        self.conn.commit()

    def tearDown(self) -> None:
        self.conn.close()
        self.client.close()
        self.tmpdir.cleanup()

    def test_list_workflow_runs_is_scoped_to_authenticated_owner(self) -> None:
        response_a = self.client.get("/api/v1/workflow/runs", headers=self.headers_a)
        self.assertEqual(response_a.status_code, 200)
        payload_a = response_a.json()
        self.assertEqual(payload_a["total"], 1)
        self.assertEqual(payload_a["data"][0]["id"], self.run_a.id)
        self.assertEqual(payload_a["data"][0]["user_id"], 1)

        response_b = self.client.get("/api/v1/workflow/runs", headers=self.headers_b)
        self.assertEqual(response_b.status_code, 200)
        payload_b = response_b.json()
        self.assertEqual(payload_b["total"], 1)
        self.assertEqual(payload_b["data"][0]["id"], self.run_b.id)
        self.assertEqual(payload_b["data"][0]["user_id"], self.user_b.id)

    def test_latest_workflow_run_is_scoped_to_authenticated_owner(self) -> None:
        latest_a = self.client.get(
            "/api/v1/workflow/runs/latest",
            headers=self.headers_a,
            params={"workflow_name": "continuous-worker"},
        )
        self.assertEqual(latest_a.status_code, 200)
        self.assertEqual(latest_a.json()["data"]["id"], self.run_a.id)
        self.assertEqual(latest_a.json()["data"]["steps"][0]["id"], self.step_a.id)

        latest_b = self.client.get(
            "/api/v1/workflow/runs/latest",
            headers=self.headers_b,
            params={"workflow_name": "continuous-worker"},
        )
        self.assertEqual(latest_b.status_code, 200)
        self.assertEqual(latest_b.json()["data"]["id"], self.run_b.id)
        self.assertEqual(latest_b.json()["data"]["steps"][0]["id"], self.step_b.id)

    def test_cross_user_run_detail_is_hidden(self) -> None:
        cross_detail = self.client.get(
            f"/api/v1/workflow/runs/{self.run_a.id}",
            headers=self.headers_b,
        )
        self.assertEqual(cross_detail.status_code, 404)
        self.assertEqual(cross_detail.json()["error"]["code"], "WORKFLOW_RUN_NOT_FOUND")

        own_detail = self.client.get(
            f"/api/v1/workflow/runs/{self.run_a.id}",
            headers=self.headers_a,
        )
        self.assertEqual(own_detail.status_code, 200)
        payload = own_detail.json()["data"]
        self.assertEqual(payload["id"], self.run_a.id)
        self.assertEqual(payload["user_id"], 1)
        self.assertEqual([step["id"] for step in payload["steps"]], [self.step_a.id])

    def test_status_keeps_global_worker_lock_but_scopes_run_metadata(self) -> None:
        running_a = create_workflow_run(
            self.conn,
            user_id=1,
            workflow_name="continuous-worker",
            triggered_by="api",
        )
        create_workflow_run_step(
            self.conn,
            workflow_run_id=running_a.id,
            step_name="source_expansion",
        )
        self.conn.commit()
        data_dir = self.app.state.runtime_config.paths.data_dir
        data_dir.mkdir(parents=True, exist_ok=True)
        (data_dir / "worker.lock").write_text(
            '{"pid": 4321, "started_at": "2026-06-03 11:00:00"}',
            encoding="utf-8",
        )

        status_a = self.client.get("/api/v1/workflow/status", headers=self.headers_a)
        self.assertEqual(status_a.status_code, 200)
        payload_a = status_a.json()["data"]
        self.assertTrue(payload_a["running"])
        self.assertEqual(payload_a["pid"], 4321)
        self.assertEqual(payload_a["current_cycle"], running_a.id)
        self.assertEqual(payload_a["current_step"], "source_expansion")

        status_b = self.client.get("/api/v1/workflow/status", headers=self.headers_b)
        self.assertEqual(status_b.status_code, 200)
        payload_b = status_b.json()["data"]
        self.assertTrue(payload_b["running"])
        self.assertEqual(payload_b["pid"], 4321)
        self.assertEqual(payload_b["current_cycle"], self.run_b.id)
        self.assertIsNone(payload_b["current_step"])
        self.assertEqual(payload_b["workflow_run_status"], "error")

    def test_start_resume_and_step_bind_worker_config_to_authenticated_user(self) -> None:
        controller = self.app.state.workflow_controller
        captured_user_ids: list[int] = []

        def fake_start(config):
            captured_user_ids.append(config.user_id)
            return {
                "status": "starting",
                "mode": config.mode,
                "dry_run": config.dry_run,
                "thread_name": "fastjobcrawler-workflow",
            }

        controller.start = fake_start
        controller.resume = fake_start
        original_run_step = controller.run_step

        def fake_run_step(connection, *, step_name, config):
            captured_user_ids.append(config.user_id)
            return original_run_step(connection, step_name=step_name, config=config)

        controller.run_step = fake_run_step

        start = self.client.post(
            "/api/v1/workflow/start",
            headers=self.headers_b,
            json={"once": True, "dry_run": True},
        )
        self.assertEqual(start.status_code, 200)

        resume = self.client.post(
            "/api/v1/workflow/resume",
            headers=self.headers_a,
            json={"once": True, "dry_run": True},
        )
        self.assertEqual(resume.status_code, 200)

        with patch("app.server.services.workflow_control._get_step_fn") as mock_get_step_fn:
            def fake_step(connection, budget, dry_run):
                return {"status": "ok"}

            mock_get_step_fn.return_value = fake_step
            step = self.client.post(
                "/api/v1/workflow/step",
                headers=self.headers_b,
                json={"step_name": "source_expansion", "dry_run": True},
            )

        self.assertEqual(step.status_code, 200)
        self.assertEqual(captured_user_ids, [self.user_b.id, 1, self.user_b.id])
        self.assertEqual(step.json()["data"]["status"], "ok")


if __name__ == "__main__":
    unittest.main()
