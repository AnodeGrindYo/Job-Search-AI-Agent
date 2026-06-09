"""INIT-0157 persistent multi-user workflow runner semantics."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.applier.queue import list_auto_apply_queue, run_auto_apply_queue
from app.db import connect_database
from app.db.persistence import create_workflow_run, finish_workflow_run
from app.db.persistence.applications import create_application
from app.db.persistence.users import create_session, create_user
from app.onboarding.wizard import save_profile_step
from app.server import create_app
from app.server.services.workflow_control import WorkflowController
from app.workers.continuous import WorkerConfig, run_single_cycle
from app.qualification.profile import upsert_profile


def _seed_target_profile(connection, user_id: int) -> None:
    save_profile_step(
        connection,
        user_id,
        {
            "display_name": f"Workflow User {user_id}",
            "target_roles": ["administrative assistant"],
            "target_locations": ["lyon"],
            "target_countries": ["fr"],
            "remote_policy": "no_remote",
        },
    )
    connection.commit()


def _seed_sender_profile(connection) -> None:
    upsert_profile(
        connection,
        first_name="Bulk",
        last_name="Tester",
        email="bulk.sender@example.test",
    )


def _seed_bulk_email_drafts(connection, *, count: int) -> list[int]:
    application_ids: list[int] = []
    for company_id in range(1, count + 1):
        connection.execute(
            """
            INSERT INTO companies (
                id, name, canonical_name, spontaneous_application_email
            )
            VALUES (?, ?, ?, ?);
            """,
            (
                company_id,
                f"Bulk Company {company_id}",
                f"bulk-company-{company_id}",
                f"jobs{company_id}@example.test",
            ),
        )
        application = create_application(
            connection,
            company_id=company_id,
            application_type="spontaneous",
            cover_letter_body=f"Bulk application {company_id}",
        )
        application_ids.append(application.id)
    connection.commit()
    return application_ids


class WorkflowPersistentRunnerApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.root_dir = Path(self.tmpdir.name)
        self.app = create_app(root_dir=self.root_dir)
        self.client = TestClient(self.app)
        self.conn = connect_database(self.app.state.sqlite_path)
        token_a, _session_a = create_session(self.conn, 1, label="init-0157-a")
        self.user_b = create_user(
            self.conn,
            "init-0157-b@example.test",
            "INIT 0157 B",
        )
        token_b, _session_b = create_session(
            self.conn,
            self.user_b.id,
            label="init-0157-b",
        )
        self.conn.commit()
        _seed_target_profile(self.conn, 1)
        _seed_target_profile(self.conn, self.user_b.id)
        self.headers_a = {"Authorization": f"Bearer {token_a}"}
        self.headers_b = {"Authorization": f"Bearer {token_b}"}

        def fake_runner(data_dir, sqlite_path, config):
            return {"status": "ok", "run_ids": [config.initial_run_id]}

        self.app.state.workflow_controller._worker_runner = fake_runner

    def tearDown(self) -> None:
        self.conn.close()
        self.client.close()
        self.tmpdir.cleanup()

    def test_start_persists_queued_run_with_limits_and_consent_snapshot(self) -> None:
        response = self.client.post(
            "/api/v1/workflow/start",
            headers=self.headers_a,
            json={
                "once": True,
                "dry_run": True,
                "max_cycles": 1,
                "max_sources_crawl": 3,
            },
        )

        self.assertEqual(response.status_code, 200)
        run_id = response.json()["data"]["run_id"]
        detail = self.client.get(
            f"/api/v1/workflow/runs/{run_id}",
            headers=self.headers_a,
        )
        self.assertEqual(detail.status_code, 200)
        run = detail.json()["data"]
        self.assertEqual(run["status"], "queued")
        self.assertEqual(run["user_id"], 1)
        self.assertEqual(run["workspace_id"], "default")
        self.assertEqual(run["mode"], "once")
        self.assertEqual(run["limits"]["max_sources_crawl"], 3)
        self.assertEqual(run["consent_snapshot"]["automation_permission"], False)

    def test_default_workflow_limits_do_not_cap_bulk_applications(self) -> None:
        response = self.client.post(
            "/api/v1/workflow/start",
            headers=self.headers_a,
            json={"once": True, "dry_run": True},
        )

        self.assertEqual(response.status_code, 200)
        run_id = response.json()["data"]["run_id"]
        detail = self.client.get(
            f"/api/v1/workflow/runs/{run_id}",
            headers=self.headers_a,
        )

        self.assertEqual(detail.status_code, 200)
        limits = detail.json()["data"]["limits"]
        self.assertIsNone(limits["max_auto_applications"])
        self.assertIsNone(limits["max_cv_generations"])
        self.assertIsNone(limits["max_motivation_letters"])

    def test_auto_application_limit_is_explicit_and_high_values_are_persisted(self) -> None:
        response = self.client.post(
            "/api/v1/workflow/start",
            headers=self.headers_a,
            json={
                "once": True,
                "dry_run": True,
                "max_auto_applications": 500,
                "max_cv_generations": 500,
                "max_motivation_letters": 500,
            },
        )

        self.assertEqual(response.status_code, 200)
        run_id = response.json()["data"]["run_id"]
        detail = self.client.get(
            f"/api/v1/workflow/runs/{run_id}",
            headers=self.headers_a,
        )

        self.assertEqual(detail.status_code, 200)
        limits = detail.json()["data"]["limits"]
        self.assertEqual(limits["max_auto_applications"], 500)
        self.assertEqual(limits["max_cv_generations"], 500)
        self.assertEqual(limits["max_motivation_letters"], 500)

    def test_active_run_limit_is_per_user_not_global(self) -> None:
        first_a = self.client.post(
            "/api/v1/workflow/start",
            headers=self.headers_a,
            json={"once": True, "dry_run": True},
        )
        self.assertEqual(first_a.status_code, 200)

        second_a = self.client.post(
            "/api/v1/workflow/start",
            headers=self.headers_a,
            json={"once": True, "dry_run": True},
        )
        self.assertEqual(second_a.status_code, 409)
        self.assertEqual(second_a.json()["error"]["code"], "WORKFLOW_ALREADY_RUNNING")

        first_b = self.client.post(
            "/api/v1/workflow/start",
            headers=self.headers_b,
            json={"once": True, "dry_run": True},
        )
        self.assertEqual(first_b.status_code, 200)
        self.assertNotEqual(first_b.json()["data"]["run_id"], first_a.json()["data"]["run_id"])

    def test_active_run_limit_is_configurable_operational_backpressure(self) -> None:
        create_workflow_run(
            self.conn,
            user_id=1,
            workflow_name="continuous-worker",
            status="queued",
        )
        create_workflow_run(
            self.conn,
            user_id=1,
            workflow_name="continuous-worker",
            status="running",
        )
        self.conn.commit()

        strict_controller = WorkflowController(
            data_dir=self.app.state.runtime_config.paths.data_dir,
            sqlite_path=self.app.state.sqlite_path,
            max_active_runs_per_user=2,
        )
        relaxed_controller = WorkflowController(
            data_dir=self.app.state.runtime_config.paths.data_dir,
            sqlite_path=self.app.state.sqlite_path,
            max_active_runs_per_user=3,
        )

        def fake_runner(data_dir, sqlite_path, config):
            return {"status": "ok", "run_ids": [config.initial_run_id]}

        strict_controller._worker_runner = fake_runner
        relaxed_controller._worker_runner = fake_runner

        strict_result = strict_controller.start(
            WorkerConfig(mode="once", dry_run=True, user_id=1),
            connection=self.conn,
        )
        relaxed_result = relaxed_controller.start(
            WorkerConfig(mode="once", dry_run=True, user_id=1),
            connection=self.conn,
        )

        self.assertEqual(strict_result["status"], "rejected")
        self.assertEqual(strict_result["reason"], "user_active_run_limit_reached")
        self.assertEqual(strict_result["max_active_runs"], 2)
        self.assertEqual(relaxed_result["status"], "starting")

    def test_stop_is_scoped_to_authenticated_user_lock(self) -> None:
        data_dir = self.app.state.runtime_config.paths.data_dir
        data_dir.mkdir(parents=True, exist_ok=True)
        (data_dir / "worker.lock").write_text(
            json.dumps(
                {"pid": 111, "started_at": "2026-06-09 10:00:00", "user_id": 1, "run_id": 99},
                sort_keys=True,
            ),
            encoding="utf-8",
        )

        blocked = self.client.post("/api/v1/workflow/stop", headers=self.headers_b)
        self.assertEqual(blocked.status_code, 409)

        allowed = self.client.post("/api/v1/workflow/stop", headers=self.headers_a)
        self.assertEqual(allowed.status_code, 200)
        self.assertEqual(allowed.json()["data"]["status"], "stop_requested")

    def test_retry_is_owner_scoped_and_links_new_run_to_source_run(self) -> None:
        run_a = create_workflow_run(
            self.conn,
            user_id=1,
            workflow_name="continuous-worker",
            status="running",
        )
        finish_workflow_run(self.conn, run_a.id, status="error", error_message="boom")
        self.conn.commit()

        cross_user = self.client.post(
            f"/api/v1/workflow/runs/{run_a.id}/retry",
            headers=self.headers_b,
            json={"once": True, "dry_run": True},
        )
        self.assertEqual(cross_user.status_code, 404)

        retry = self.client.post(
            f"/api/v1/workflow/runs/{run_a.id}/retry",
            headers=self.headers_a,
            json={"once": True, "dry_run": True},
        )
        self.assertEqual(retry.status_code, 200)
        retry_run_id = retry.json()["data"]["run_id"]
        detail = self.client.get(
            f"/api/v1/workflow/runs/{retry_run_id}",
            headers=self.headers_a,
        )
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.json()["data"]["retry_of_run_id"], run_a.id)


class WorkflowPersistentRunnerWorkerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.root_dir = Path(self.tmpdir.name)
        self.app = create_app(root_dir=self.root_dir)
        self.conn = connect_database(self.app.state.sqlite_path)

    def tearDown(self) -> None:
        self.conn.close()
        self.tmpdir.cleanup()

    def test_worker_claims_initial_queued_run_instead_of_creating_duplicate(self) -> None:
        queued = create_workflow_run(
            self.conn,
            user_id=1,
            workflow_name="continuous-worker",
            status="queued",
            mode="once",
            dry_run=True,
        )
        self.conn.commit()

        import app.workers.continuous as continuous

        original_steps = continuous._CYCLE_STEP_NAMES
        try:
            continuous._CYCLE_STEP_NAMES = []
            result = run_single_cycle(
                self.conn,
                WorkerConfig(
                    mode="once",
                    dry_run=True,
                    user_id=1,
                    initial_run_id=queued.id,
                ),
                0,
                self.app.state.runtime_config.paths.data_dir,
            )
        finally:
            continuous._CYCLE_STEP_NAMES = original_steps

        self.assertEqual(result["run_id"], queued.id)
        row = self.conn.execute(
            """
            SELECT status, claimed_at, COUNT(*) OVER ()
            FROM workflow_runs
            WHERE workflow_name = 'continuous-worker';
            """
        ).fetchone()
        self.assertEqual(row[0], "ok")
        self.assertIsNotNone(row[1])
        self.assertEqual(row[2], 1)

    def test_bulk_application_queue_is_not_capped_by_default_workflow_budget(self) -> None:
        _seed_sender_profile(self.conn)
        application_ids = _seed_bulk_email_drafts(self.conn, count=250)

        queued = list_auto_apply_queue(self.conn)
        default_result = run_auto_apply_queue(
            self.conn,
            limit=None,
            dry_run=True,
            email_transport=None,
            webform_transport=None,
            api_transport=None,
        )
        cycle_limited_result = run_auto_apply_queue(
            self.conn,
            limit=25,
            dry_run=True,
            email_transport=None,
            webform_transport=None,
            api_transport=None,
        )
        still_queued = list_auto_apply_queue(self.conn)

        self.assertEqual(len(application_ids), 250)
        self.assertEqual(len(queued), 250)
        self.assertEqual(default_result["selected"], 250)
        self.assertEqual(cycle_limited_result["selected"], 25)
        self.assertEqual(len(still_queued), 250)


if __name__ == "__main__":
    unittest.main()
