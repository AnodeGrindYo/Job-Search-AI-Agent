"""Tests for GET /api/v1/game/state — EVO-0091."""

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.db.persistence import create_job_opening
from app.db.persistence.applications import create_application
from app.db.persistence.followup_attempts import create_followup_attempt
from app.db.persistence.sources_registry import create_source
from app.db.persistence.users import create_session
from app.qualification.profile import upsert_profile
from app.server.app import create_app


def _make_env() -> tuple[Path, object, object, TestClient]:
    root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_game_")).resolve()
    config = load_config(root_dir)
    bootstrap_from_config(config)
    connection = connect_database(config.database.sqlite_path)
    app = create_app(root_dir=root_dir)
    client = TestClient(app, raise_server_exceptions=True)
    client.headers.update(_auth_headers(app))
    return root_dir, config, connection, client


def _auth_headers(app: Any) -> dict[str, str]:
    connection = connect_database(app.state.sqlite_path)
    try:
        token, _session = create_session(connection, 1, label="game-state-test")
        connection.commit()
        return {"Authorization": f"Bearer {token}"}
    finally:
        connection.close()


_REQUIRED_TOP_KEYS = {
    "player",
    "building",
    "workflow",
    "opportunities",
    "applications",
    "sources",
    "notifications",
    "degraded",
}


class GameStateEmptyDBTests(unittest.TestCase):
    """Empty database → stable 200 with all sections present, degraded=True."""

    def setUp(self) -> None:
        self.root_dir, self.config, self.connection, self.client = _make_env()

    def tearDown(self) -> None:
        self.client.close()
        self.connection.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)

    def test_returns_200(self) -> None:
        resp = self.client.get("/api/v1/game/state")
        self.assertEqual(resp.status_code, 200)

    def test_game_state_requires_authentication(self) -> None:
        with TestClient(self.client.app, raise_server_exceptions=True) as client:
            resp = client.get("/api/v1/game/state")
        self.assertEqual(resp.status_code, 401)
        self.assertEqual(
            resp.json(),
            {"detail": "Authentication required. Provide a Bearer token."},
        )

    def test_all_top_level_keys_present(self) -> None:
        resp = self.client.get("/api/v1/game/state")
        data = resp.json()
        self.assertEqual(set(data.keys()), _REQUIRED_TOP_KEYS)

    def test_degraded_true_when_empty(self) -> None:
        resp = self.client.get("/api/v1/game/state")
        data = resp.json()
        self.assertTrue(data["degraded"])

    def test_player_empty_status(self) -> None:
        resp = self.client.get("/api/v1/game/state")
        data = resp.json()
        self.assertEqual(data["player"]["status"], "empty")
        self.assertFalse(data["player"]["has_name"])
        self.assertFalse(data["player"]["has_email"])
        self.assertFalse(data["player"]["has_skills"])

    def test_building_idle(self) -> None:
        resp = self.client.get("/api/v1/game/state")
        data = resp.json()
        self.assertEqual(data["building"]["machine_state"], "idle")
        self.assertFalse(data["building"]["worker_running"])
        self.assertFalse(data["building"]["stop_requested"])

    def test_workflow_no_runs(self) -> None:
        resp = self.client.get("/api/v1/game/state")
        data = resp.json()
        wf = data["workflow"]
        self.assertIsNone(wf["last_run_id"])
        self.assertEqual(wf["total_runs"], 0)

    def test_opportunities_zero(self) -> None:
        resp = self.client.get("/api/v1/game/state")
        data = resp.json()
        opp = data["opportunities"]
        self.assertEqual(opp["quest_board_count"], 0)
        self.assertEqual(opp["total_openings"], 0)

    def test_applications_zero(self) -> None:
        resp = self.client.get("/api/v1/game/state")
        data = resp.json()
        apps = data["applications"]
        self.assertEqual(apps["total"], 0)

    def test_sources_zero(self) -> None:
        resp = self.client.get("/api/v1/game/state")
        data = resp.json()
        src = data["sources"]
        self.assertEqual(src["radar_sources_total"], 0)
        self.assertEqual(src["radar_sources_active"], 0)


class GameStatePopulatedDBTests(unittest.TestCase):
    """Populated DB → correct field values in the snapshot."""

    def setUp(self) -> None:
        self.root_dir, self.config, self.connection, self.client = _make_env()

        upsert_profile(
            self.connection,
            first_name="Alice",
            last_name="Dupont",
            email="alice@example.com",
            phone="+33600000000",
            skills_required=["Python", "ML"],
            onsite_zones=["Toulouse"],
            remote_level="full_remote",
        )

        # Insert a company to satisfy the FK constraint on applications
        self.connection.execute(
            "INSERT INTO companies (name, canonical_name) VALUES ('Acme Corp', 'acme-corp');"
        )
        company_id = self.connection.execute(
            "SELECT last_insert_rowid();"
        ).fetchone()[0]
        self.connection.commit()

        # Create a draft application
        app_record = create_application(
            self.connection,
            company_id=company_id,
            application_type="email",
            status="draft",
        )
        # Create a sent application
        sent_record = create_application(
            self.connection,
            company_id=company_id,
            application_type="email",
            status="sent",
        )
        # Trigger a followup (sent)
        create_followup_attempt(
            self.connection,
            application_id=sent_record.id,
            followup_number=1,
            status="sent",
        )
        # Add a source
        create_source(
            self.connection,
            source_name="TestJobBoard",
            source_type="job_board",
            status="active",
        )
        self.connection.commit()

    def tearDown(self) -> None:
        self.client.close()
        self.connection.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)

    def test_player_ready(self) -> None:
        resp = self.client.get("/api/v1/game/state")
        data = resp.json()
        self.assertEqual(data["player"]["status"], "ready")
        self.assertTrue(data["player"]["has_name"])
        self.assertTrue(data["player"]["has_email"])
        self.assertTrue(data["player"]["has_skills"])

    def test_player_completeness_non_zero(self) -> None:
        resp = self.client.get("/api/v1/game/state")
        data = resp.json()
        self.assertGreater(data["player"]["completeness"], 0.0)

    def test_applications_totals(self) -> None:
        resp = self.client.get("/api/v1/game/state")
        data = resp.json()
        apps = data["applications"]
        self.assertEqual(apps["total"], 2)
        self.assertEqual(apps["forge_drafts"], 1)
        self.assertEqual(apps["campaigns_sent"], 1)

    def test_sources_active(self) -> None:
        resp = self.client.get("/api/v1/game/state")
        data = resp.json()
        src = data["sources"]
        self.assertEqual(src["radar_sources_total"], 1)
        self.assertEqual(src["radar_sources_active"], 1)

    def test_opportunities_are_profile_scoped(self) -> None:
        company_id = self.connection.execute(
            "SELECT id FROM companies WHERE canonical_name = 'acme-corp';"
        ).fetchone()[0]
        create_job_opening(
            self.connection,
            company_id=company_id,
            raw_title="Python Engineer",
            normalized_title="Python Engineer",
            raw_location="Toulouse",
            normalized_location="Toulouse",
            remote_type="full_remote",
            posting_url="https://acme.example/jobs/python",
            canonical_url="https://acme.example/jobs/python",
            relevance_score=0.9,
            status="qualified",
        )
        create_job_opening(
            self.connection,
            company_id=company_id,
            raw_title="Data Scientist",
            normalized_title="Data Scientist",
            raw_location="Paris",
            normalized_location="Paris",
            remote_type="onsite",
            posting_url="https://acme.example/jobs/data",
            canonical_url="https://acme.example/jobs/data",
            relevance_score=0.95,
            status="qualified",
        )
        self.connection.commit()

        resp = self.client.get("/api/v1/game/state")
        data = resp.json()

        self.assertEqual(data["opportunities"]["quest_board_count"], 1)
        self.assertEqual(data["opportunities"]["total_openings"], 1)

    def test_notifications_sent_followups(self) -> None:
        resp = self.client.get("/api/v1/game/state")
        data = resp.json()
        notif = data["notifications"]
        self.assertEqual(notif["sent_followups"], 1)

    def test_degraded_false_when_profile_and_source_exist(self) -> None:
        resp = self.client.get("/api/v1/game/state")
        data = resp.json()
        self.assertFalse(data["degraded"])


class GameStateMissingProfileTests(unittest.TestCase):
    """No profile configured → stable, no crash, player status empty."""

    def setUp(self) -> None:
        self.root_dir, self.config, self.connection, self.client = _make_env()

    def tearDown(self) -> None:
        self.client.close()
        self.connection.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)

    def test_returns_200_without_profile(self) -> None:
        resp = self.client.get("/api/v1/game/state")
        self.assertEqual(resp.status_code, 200)

    def test_player_status_empty_without_profile(self) -> None:
        resp = self.client.get("/api/v1/game/state")
        data = resp.json()
        self.assertEqual(data["player"]["status"], "empty")


class GameStateRunningWorkerTests(unittest.TestCase):
    """Simulated running worker → building.machine_state == 'running'."""

    def setUp(self) -> None:
        self.root_dir, self.config, self.connection, self.client = _make_env()

    def tearDown(self) -> None:
        self.client.close()
        self.connection.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)

    def _write_lock(self) -> None:
        """Acquire the worker lock to simulate a running worker."""
        from app.workers.continuous import acquire_lock
        acquire_lock(self.config.paths.data_dir)

    def test_building_running_when_lock_present(self) -> None:
        self._write_lock()
        resp = self.client.get("/api/v1/game/state")
        data = resp.json()
        self.assertEqual(data["building"]["machine_state"], "running")
        self.assertTrue(data["building"]["worker_running"])

    def _write_stop_flag(self) -> None:
        """Write a stop flag to simulate stop-requested state."""
        from app.workers.continuous import request_stop
        request_stop(self.config.paths.data_dir)

    def test_building_stopping_when_stop_requested(self) -> None:
        self._write_stop_flag()
        resp = self.client.get("/api/v1/game/state")
        data = resp.json()
        self.assertEqual(data["building"]["machine_state"], "stopping")
        self.assertTrue(data["building"]["stop_requested"])
