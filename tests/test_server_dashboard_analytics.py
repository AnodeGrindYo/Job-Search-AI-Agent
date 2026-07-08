from __future__ import annotations

import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi.testclient import TestClient

from app.db import connect_database
from app.db.persistence import (
    create_application,
    create_company,
    create_job_opening,
    create_source,
    create_source_candidate,
    create_workflow_run,
    create_workflow_run_step,
    finish_workflow_run,
    finish_workflow_run_step,
    mark_candidate_promoted,
)
from app.db.persistence.sources_registry import update_source_yield
from app.db.persistence.users import create_session, create_user
from app.qualification.profile import upsert_profile
from app.server import create_app
from app.sources.discovery_audit import record_discovery_execution


class ServerDashboardAnalyticsTests(unittest.TestCase):
    def setUp(self) -> None:
        self._temp_dir = tempfile.TemporaryDirectory()
        self.root_dir = Path(self._temp_dir.name)
        self.app = create_app(root_dir=self.root_dir)
        self.connection = connect_database(self.app.state.sqlite_path)
        self.client = TestClient(self.app)
        token, _session = create_session(
            self.connection,
            1,
            label="dashboard-analytics-api-test",
        )
        self.connection.commit()
        self.client.headers.update({"Authorization": f"Bearer {token}"})

    def tearDown(self) -> None:
        self.client.close()
        self.connection.close()
        self._temp_dir.cleanup()

    def _write_worker_lock(self, *, pid: int = 1234, started_at: str = "2026-04-08 09:00:00") -> None:
        data_dir = self.app.state.runtime_config.paths.data_dir
        data_dir.mkdir(parents=True, exist_ok=True)
        (data_dir / "worker.lock").write_text(
            json.dumps({"pid": pid, "started_at": started_at}, sort_keys=True),
            encoding="utf-8",
        )

    def _set_row_values(self, table: str, row_id: int, **values: str) -> None:
        assignments = ", ".join(f"{column} = ?" for column in values)
        parameters = [*values.values(), row_id]
        self.connection.execute(
            f"UPDATE {table} SET {assignments} WHERE id = ?;",
            parameters,
        )

    def _create_auth_headers(self, email: str) -> tuple[dict[str, str], int]:
        user = create_user(
            self.connection,
            email=email,
            display_name=email.split("@", 1)[0],
        )
        token, _session = create_session(
            self.connection,
            user.id,
            label="dashboard-analytics-secondary-test",
        )
        self.connection.commit()
        return {"Authorization": f"Bearer {token}"}, user.id

    def test_dashboard_requires_authentication(self) -> None:
        with TestClient(self.app) as client:
            response = client.get("/api/v1/dashboard")

        self.assertEqual(response.status_code, 401)

    def test_analytics_requires_authentication(self) -> None:
        with TestClient(self.app) as client:
            response = client.get("/api/v1/analytics/machine")

        self.assertEqual(response.status_code, 401)

    def test_dashboard_empty_state_is_stable(self) -> None:
        response = self.client.get("/api/v1/dashboard")

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertEqual(
            payload["counts"],
            {
                "openings": 0,
                "qualified": 0,
                "applied": 0,
                "responses": 0,
                "companies": 0,
                "sources": 0,
                "candidates": 0,
            },
        )
        self.assertEqual(payload["worker_status"], "idle")
        self.assertEqual(payload["machine_status"]["state"], "idle")
        self.assertEqual(payload["discovery_monitoring"]["summary"]["recent_sessions"], 0)
        self.assertEqual(
            payload["deltas_since_last_cycle"],
            {"openings": 0, "qualified": 0, "applied": 0, "responses": 0},
        )
        self.assertIsNone(payload["last_cycle"])

    def test_dashboard_returns_counts_machine_status_and_last_cycle(self) -> None:
        upsert_profile(
            self.connection,
            skills_required=["Engineer"],
            remote_level="any",
        )
        company_a = create_company(self.connection, name="Acme", canonical_name="acme")
        company_b = create_company(self.connection, name="Beta", canonical_name="beta")
        source = create_source(
            self.connection,
            source_name="Acme Careers",
            source_type="company_site",
            root_url="https://acme.example/jobs",
            status="active",
        )
        candidate_a = create_source_candidate(
            self.connection,
            discovered_url="https://acme.example/jobs",
            source_name="Acme Careers",
            source_type_candidate="company_site",
            is_promotable=True,
            country_hint="France",
        )
        create_source_candidate(
            self.connection,
            discovered_url="https://beta.example/jobs",
            source_name="Beta Careers",
            source_type_candidate="company_site",
            is_promotable=False,
            country_hint="Spain",
        )
        mark_candidate_promoted(self.connection, candidate_a.id, source.id)

        qualified_opening = create_job_opening(
            self.connection,
            company_id=company_a.id,
            source_id=source.id,
            raw_title="Senior Python Engineer",
            posting_url="https://acme.example/jobs/1",
            canonical_url="https://acme.example/jobs/1",
            remote_type="full_remote",
            relevance_score=0.9,
            status="qualified",
        )
        create_job_opening(
            self.connection,
            company_id=company_b.id,
            raw_title="Onsite QA Engineer",
            posting_url="https://beta.example/jobs/1",
            canonical_url="https://beta.example/jobs/1",
            remote_type="onsite",
            relevance_score=0.4,
            status="discovered",
        )

        create_application(
            self.connection,
            company_id=company_a.id,
            job_opening_id=qualified_opening.id,
            application_type="email",
            applied_at="2026-04-08T09:30:00",
            status="interview",
            result="positive",
        )
        create_application(
            self.connection,
            company_id=company_b.id,
            application_type="email",
            status="draft",
        )

        workflow_run = create_workflow_run(
            self.connection,
            workflow_name="continuous-worker",
            triggered_by="continuous-worker",
            started_at="2026-04-08 09:00:00",
        )
        crawl_step = create_workflow_run_step(
            self.connection,
            workflow_run_id=workflow_run.id,
            step_name="crawl_openings",
            started_at="2026-04-08 09:00:05",
        )
        intelligence_step = create_workflow_run_step(
            self.connection,
            workflow_run_id=workflow_run.id,
            step_name="company_intelligence",
            started_at="2026-04-08 09:00:30",
        )
        finish_workflow_run_step(
            self.connection,
            crawl_step.id,
            status="ok",
            finished_at="2026-04-08 09:00:25",
            duration_seconds=20.0,
        )
        finish_workflow_run_step(
            self.connection,
            intelligence_step.id,
            status="ok",
            finished_at="2026-04-08 09:00:50",
            duration_seconds=20.0,
        )
        finish_workflow_run(
            self.connection,
            workflow_run.id,
            status="ok",
            finished_at="2026-04-08 09:01:00",
            duration_seconds=60.0,
            summary_json=json.dumps(
                {
                    "deltas_since_last_cycle": {
                        "openings": 2,
                        "qualified": 1,
                        "applied": 1,
                        "responses": 1,
                    }
                },
                sort_keys=True,
            ),
        )
        self.connection.commit()
        self._write_worker_lock()

        response = self.client.get("/api/v1/dashboard")

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertEqual(payload["counts"]["openings"], 2)
        self.assertEqual(payload["counts"]["qualified"], 1)
        self.assertEqual(payload["counts"]["applied"], 1)
        self.assertEqual(payload["counts"]["responses"], 1)
        self.assertEqual(payload["counts"]["companies"], 2)
        self.assertEqual(payload["counts"]["sources"], 1)
        self.assertEqual(payload["counts"]["candidates"], 2)
        self.assertEqual(payload["worker_status"], "running")
        self.assertEqual(payload["machine_status"]["state"], "running")
        self.assertEqual(payload["machine_status"]["coverage_remote"], 1)
        self.assertEqual(payload["machine_status"]["coverage_onsite"], 1)
        self.assertEqual(payload["machine_status"]["coverage_countries"], 2)
        self.assertEqual(payload["machine_status"]["auto_send_rate"], 1.0)
        self.assertEqual(payload["machine_status"]["response_rate"], 1.0)
        self.assertEqual(
            payload["deltas_since_last_cycle"],
            {"openings": 2, "qualified": 1, "applied": 1, "responses": 1},
        )
        self.assertEqual(payload["last_cycle"]["workflow_run_id"], workflow_run.id)
        self.assertEqual(payload["last_cycle"]["status"], "ok")
        self.assertEqual(len(payload["last_cycle"]["steps"]), 2)

    def test_dashboard_and_owner_backed_analytics_scope_user_counters(self) -> None:
        headers_b, user_b_id = self._create_auth_headers("dashboard-b@example.test")
        company = create_company(self.connection, name="TenantCo", canonical_name="tenantco")
        opening = create_job_opening(
            self.connection,
            company_id=company.id,
            raw_title="Tenant Engineer",
            posting_url="https://tenant.example/jobs/1",
            canonical_url="https://tenant.example/jobs/1",
            status="qualified",
        )
        create_application(
            self.connection,
            user_id=1,
            company_id=company.id,
            job_opening_id=opening.id,
            application_type="email",
            applied_at="2026-04-08T09:30:00",
            status="sent",
        )
        create_application(
            self.connection,
            user_id=user_b_id,
            company_id=company.id,
            job_opening_id=opening.id,
            application_type="email",
            applied_at="2026-04-08T10:30:00",
            status="interview",
            result="positive",
        )
        today_text = datetime.now(timezone.utc).date().isoformat()
        run_a = create_workflow_run(
            self.connection,
            user_id=1,
            workflow_name="continuous-worker",
            started_at=f"{today_text} 09:00:00",
        )
        step_a = create_workflow_run_step(
            self.connection,
            workflow_run_id=run_a.id,
            step_name="crawl_openings",
            started_at=f"{today_text} 09:00:05",
        )
        finish_workflow_run_step(
            self.connection,
            step_a.id,
            status="ok",
            finished_at=f"{today_text} 09:00:15",
            duration_seconds=10.0,
        )
        finish_workflow_run(
            self.connection,
            run_a.id,
            status="ok",
            finished_at=f"{today_text} 09:01:00",
            duration_seconds=60.0,
            summary_json=json.dumps(
                {"deltas_since_last_cycle": {"openings": 1, "qualified": 1, "applied": 1, "responses": 0}},
                sort_keys=True,
            ),
        )
        run_b = create_workflow_run(
            self.connection,
            user_id=user_b_id,
            workflow_name="continuous-worker",
            started_at=f"{today_text} 10:00:00",
        )
        step_b = create_workflow_run_step(
            self.connection,
            workflow_run_id=run_b.id,
            step_name="candidate_generation",
            started_at=f"{today_text} 10:00:05",
        )
        finish_workflow_run_step(
            self.connection,
            step_b.id,
            status="error",
            finished_at=f"{today_text} 10:00:25",
            duration_seconds=20.0,
        )
        finish_workflow_run(
            self.connection,
            run_b.id,
            status="error",
            finished_at=f"{today_text} 10:01:00",
            duration_seconds=60.0,
            summary_json=json.dumps(
                {"deltas_since_last_cycle": {"openings": 0, "qualified": 0, "applied": 1, "responses": 1}},
                sort_keys=True,
            ),
        )
        self.connection.commit()

        dashboard_a = self.client.get("/api/v1/dashboard").json()["data"]
        dashboard_b = self.client.get("/api/v1/dashboard", headers=headers_b).json()["data"]
        pipeline_a = self.client.get("/api/v1/analytics/pipeline", params={"days": 30}).json()["data"]
        pipeline_b = self.client.get(
            "/api/v1/analytics/pipeline",
            params={"days": 30},
            headers=headers_b,
        ).json()["data"]
        funnel_a = self.client.get("/api/v1/analytics/funnel").json()["data"]
        funnel_b = self.client.get("/api/v1/analytics/funnel", headers=headers_b).json()["data"]
        machine_a = self.client.get("/api/v1/analytics/machine").json()["data"]
        machine_b = self.client.get("/api/v1/analytics/machine", headers=headers_b).json()["data"]

        self.assertEqual(dashboard_a["counts"]["applied"], 1)
        self.assertEqual(dashboard_a["counts"]["responses"], 0)
        self.assertEqual(dashboard_a["last_cycle"]["workflow_run_id"], run_a.id)
        self.assertEqual(dashboard_a["deltas_since_last_cycle"]["responses"], 0)
        self.assertEqual(dashboard_b["counts"]["applied"], 1)
        self.assertEqual(dashboard_b["counts"]["responses"], 1)
        self.assertEqual(dashboard_b["last_cycle"]["workflow_run_id"], run_b.id)
        self.assertEqual(dashboard_b["deltas_since_last_cycle"]["responses"], 1)
        self.assertEqual(dashboard_a["counts"]["companies"], 1)
        self.assertEqual(dashboard_b["counts"]["companies"], 1)

        self.assertEqual(pipeline_a["workflow_runs"], 1)
        self.assertEqual(pipeline_a["steps"][0]["step_name"], "crawl_openings")
        self.assertEqual(pipeline_b["workflow_runs"], 1)
        self.assertEqual(pipeline_b["steps"][0]["step_name"], "candidate_generation")
        self.assertEqual(funnel_a["applications_total"], 1)
        self.assertEqual(funnel_a["responses_total"], 0)
        self.assertEqual(funnel_b["applications_total"], 1)
        self.assertEqual(funnel_b["responses_total"], 1)
        self.assertEqual(machine_a["applications_started"], 1)
        self.assertEqual(machine_a["responses_total"], 0)
        self.assertEqual(machine_b["applications_started"], 1)
        self.assertEqual(machine_b["responses_total"], 1)

    def test_discovery_analytics_returns_daily_series(self) -> None:
        today = datetime.now(timezone.utc).date()
        first_day = today - timedelta(days=1)
        first_day_text = first_day.isoformat()
        second_day_text = today.isoformat()
        company = create_company(self.connection, name="Gamma", canonical_name="gamma")
        source = create_source(
            self.connection,
            source_name="Gamma Careers",
            source_type="company_site",
            root_url="https://gamma.example/jobs",
            status="active",
        )
        candidate_a = create_source_candidate(
            self.connection,
            discovered_url="https://gamma.example/jobs",
            source_name="Gamma Careers",
            source_type_candidate="company_site",
            is_promotable=True,
        )
        candidate_b = create_source_candidate(
            self.connection,
            discovered_url="https://delta.example/jobs",
            source_name="Delta Careers",
            source_type_candidate="company_site",
            is_promotable=False,
        )
        mark_candidate_promoted(self.connection, candidate_a.id, source.id)
        opening = create_job_opening(
            self.connection,
            company_id=company.id,
            source_id=source.id,
            raw_title="Backend Engineer",
            posting_url="https://gamma.example/jobs/1",
            canonical_url="https://gamma.example/jobs/1",
        )

        self._set_row_values(
            "source_candidates",
            candidate_a.id,
            first_seen_at=f"{first_day_text} 09:00:00",
            created_at=f"{first_day_text} 09:00:00",
            updated_at=f"{second_day_text} 11:00:00",
        )
        self._set_row_values(
            "source_candidates",
            candidate_b.id,
            first_seen_at=f"{second_day_text} 09:00:00",
            created_at=f"{second_day_text} 09:00:00",
            updated_at=f"{second_day_text} 09:00:00",
        )
        self._set_row_values(
            "companies",
            company.id,
            created_at=f"{second_day_text} 10:00:00",
            updated_at=f"{second_day_text} 10:00:00",
        )
        self._set_row_values(
            "job_openings",
            opening.id,
            created_at=f"{second_day_text} 12:00:00",
            updated_at=f"{second_day_text} 12:00:00",
        )
        self.connection.commit()

        response = self.client.get("/api/v1/analytics/discovery", params={"days": 7})

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertEqual(payload["days"], 7)
        self.assertEqual(payload["totals"]["candidates_discovered"], 2)
        self.assertEqual(payload["totals"]["candidates_promoted"], 1)
        self.assertEqual(payload["totals"]["openings_discovered"], 1)
        self.assertEqual(payload["totals"]["companies_created"], 1)
        self.assertEqual(payload["series"][0]["date"], first_day_text)
        self.assertEqual(payload["series"][0]["candidates_discovered"], 1)
        second_day = next(item for item in payload["series"] if item["date"] == second_day_text)
        self.assertEqual(second_day["candidates_discovered"], 1)
        self.assertEqual(second_day["candidates_promoted"], 1)
        self.assertEqual(second_day["openings_discovered"], 1)
        self.assertEqual(second_day["companies_created"], 1)

    def test_discovery_monitoring_endpoint_returns_alerts_and_sessions(self) -> None:
        canonical = create_source_candidate(
            self.connection,
            discovered_url="https://monitor-alpha.example.com/jobs",
            source_name="Monitor Alpha",
            discovery_session_id="monitor-session",
            confidence_score=0.9,
            llm_score=0.9,
            is_promotable=True,
            review_status="accepted",
        )
        create_source_candidate(
            self.connection,
            discovered_url="https://jobs.monitor-alpha.example.com/openings",
            source_name="Monitor Alpha Duplicate",
            discovery_session_id="monitor-session",
            confidence_score=0.8,
            llm_score=0.8,
            is_promotable=True,
            duplicate_of_candidate_id=canonical.id,
            duplicate_match_method="domain_label_candidate_match",
            duplicate_match_score=0.9,
        )
        record_discovery_execution(
            self.connection,
            run_type="sources_discover_active",
            discovery_session_id="monitor-session",
            started_at="2026-04-11T08:00:00Z",
            finished_at="2026-04-11T08:05:00Z",
            sources_checked=3,
            errors_count=1,
            summary={"candidates_discovered": 2},
            status="partial",
        )
        self.connection.commit()

        response = self.client.get(
            "/api/v1/analytics/discovery-monitoring",
            params={"stale_after_hours": 24 * 30},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertEqual(payload["summary"]["recent_sessions"], 1)
        self.assertEqual(payload["sessions"][0]["discovery_session_id"], "monitor-session")
        alert_codes = {alert["alert_code"] for alert in payload["alerts"]}
        self.assertIn("discovery_run_partial", alert_codes)
        self.assertIn("duplicate_spike", alert_codes)

    def test_pipeline_analytics_returns_step_averages(self) -> None:
        day_a = (datetime.now(timezone.utc) - timedelta(days=2)).strftime("%Y-%m-%d")
        day_b = (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%d")
        run_a = create_workflow_run(
            self.connection,
            workflow_name="continuous-worker",
            started_at=f"{day_a} 09:00:00",
        )
        step_a1 = create_workflow_run_step(
            self.connection,
            workflow_run_id=run_a.id,
            step_name="crawl_openings",
            started_at=f"{day_a} 09:00:05",
        )
        step_a2 = create_workflow_run_step(
            self.connection,
            workflow_run_id=run_a.id,
            step_name="company_intelligence",
            started_at=f"{day_a} 09:00:30",
        )
        finish_workflow_run_step(
            self.connection,
            step_a1.id,
            status="ok",
            finished_at=f"{day_a} 09:00:15",
            duration_seconds=10.0,
        )
        finish_workflow_run_step(
            self.connection,
            step_a2.id,
            status="error",
            finished_at=f"{day_a} 09:00:50",
            duration_seconds=20.0,
        )
        finish_workflow_run(
            self.connection,
            run_a.id,
            status="error",
            finished_at=f"{day_a} 09:01:00",
            duration_seconds=60.0,
        )

        run_b = create_workflow_run(
            self.connection,
            workflow_name="continuous-worker",
            started_at=f"{day_b} 09:00:00",
        )
        step_b1 = create_workflow_run_step(
            self.connection,
            workflow_run_id=run_b.id,
            step_name="crawl_openings",
            started_at=f"{day_b} 09:00:05",
        )
        finish_workflow_run_step(
            self.connection,
            step_b1.id,
            status="ok",
            finished_at=f"{day_b} 09:00:25",
            duration_seconds=20.0,
        )
        finish_workflow_run(
            self.connection,
            run_b.id,
            status="ok",
            finished_at=f"{day_b} 09:01:00",
            duration_seconds=60.0,
        )
        self.connection.commit()

        response = self.client.get("/api/v1/analytics/pipeline", params={"days": 30})

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertEqual(payload["workflow_runs"], 2)
        by_step = {item["step_name"]: item for item in payload["steps"]}
        self.assertEqual(by_step["crawl_openings"]["total_count"], 2)
        self.assertEqual(by_step["crawl_openings"]["ok_count"], 2)
        self.assertEqual(by_step["crawl_openings"]["error_count"], 0)
        self.assertEqual(by_step["crawl_openings"]["avg_duration_seconds"], 15.0)
        self.assertEqual(by_step["company_intelligence"]["total_count"], 1)
        self.assertEqual(by_step["company_intelligence"]["error_count"], 1)

    def test_sources_analytics_returns_yield_summary(self) -> None:
        company = create_company(self.connection, name="YieldCo", canonical_name="yieldco")
        top_source = create_source(
            self.connection,
            source_name="Top Source",
            source_type="job_board",
            root_url="https://top.example/jobs",
            status="active",
            access_mode="html",
            success_rate=0.9,
        )
        low_source = create_source(
            self.connection,
            source_name="Low Source",
            source_type="aggregator",
            root_url="https://low.example/jobs",
            status="active",
            access_mode="html",
            success_rate=0.5,
        )
        update_source_yield(
            self.connection,
            top_source.id,
            openings_extracted_count=10,
            openings_relevant_count=8,
            yield_score=0.8,
            last_yield_computed_at="2026-04-08T09:00:00Z",
        )
        update_source_yield(
            self.connection,
            low_source.id,
            openings_extracted_count=5,
            openings_relevant_count=1,
            yield_score=0.2,
            last_yield_computed_at="2026-04-08T09:00:00Z",
        )
        create_job_opening(
            self.connection,
            company_id=company.id,
            source_id=top_source.id,
            raw_title="Data Engineer",
            posting_url="https://top.example/jobs/1",
            canonical_url="https://top.example/jobs/1",
        )
        self.connection.commit()

        response = self.client.get("/api/v1/analytics/sources", params={"limit": 10})

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertEqual(payload["summary"]["total_sources"], 2)
        self.assertEqual(payload["summary"]["active_sources"], 2)
        self.assertEqual(payload["summary"]["average_yield_score"], 0.5)
        self.assertEqual(payload["sources"][0]["source_name"], "Top Source")
        self.assertEqual(payload["sources"][0]["yield_score"], 0.8)
        self.assertEqual(payload["sources"][0]["current_openings_count"], 1)

    def test_funnel_and_machine_analytics_return_expected_metrics(self) -> None:
        upsert_profile(
            self.connection,
            skills_required=["Engineer"],
            remote_level="any",
        )
        company = create_company(self.connection, name="OpsCo", canonical_name="opsco")
        source = create_source(
            self.connection,
            source_name="Ops Board",
            source_type="job_board",
            root_url="https://ops.example/jobs",
            status="active",
        )
        create_source_candidate(
            self.connection,
            discovered_url="https://ops.example/jobs",
            source_name="Ops Board",
            source_type_candidate="job_board",
            country_hint="France",
        )
        create_source_candidate(
            self.connection,
            discovered_url="https://ops-us.example/jobs",
            source_name="Ops US",
            source_type_candidate="job_board",
            country_hint="USA",
        )

        qualified_remote = create_job_opening(
            self.connection,
            company_id=company.id,
            source_id=source.id,
            raw_title="Remote Engineer",
            posting_url="https://ops.example/jobs/1",
            canonical_url="https://ops.example/jobs/1",
            remote_type="full_remote",
            status="qualified",
        )
        create_job_opening(
            self.connection,
            company_id=company.id,
            source_id=source.id,
            raw_title="Onsite Engineer",
            posting_url="https://ops.example/jobs/2",
            canonical_url="https://ops.example/jobs/2",
            remote_type="onsite",
            status="qualified",
        )
        create_job_opening(
            self.connection,
            company_id=company.id,
            source_id=source.id,
            raw_title="Hybrid Engineer",
            posting_url="https://ops.example/jobs/3",
            canonical_url="https://ops.example/jobs/3",
            remote_type="hybrid",
            status="discovered",
        )

        create_application(
            self.connection,
            company_id=company.id,
            job_opening_id=qualified_remote.id,
            application_type="email",
            applied_at="2026-04-08T10:00:00",
            status="interview",
            result="positive",
        )
        create_application(
            self.connection,
            company_id=company.id,
            application_type="email",
            applied_at="2026-04-08T11:00:00",
            status="applied",
        )
        create_application(
            self.connection,
            company_id=company.id,
            application_type="email",
            status="draft",
        )
        self.connection.commit()

        funnel_response = self.client.get("/api/v1/analytics/funnel")
        machine_response = self.client.get("/api/v1/analytics/machine")

        self.assertEqual(funnel_response.status_code, 200)
        self.assertEqual(machine_response.status_code, 200)

        funnel = funnel_response.json()["data"]
        self.assertEqual(funnel["openings_total"], 3)
        self.assertEqual(funnel["qualified_openings"], 2)
        self.assertEqual(funnel["applications_total"], 2)
        self.assertEqual(funnel["responses_total"], 1)
        self.assertEqual(funnel["interviews_total"], 1)
        self.assertEqual(funnel["conversion_rates"]["qualification_rate"], 0.6667)
        self.assertEqual(funnel["conversion_rates"]["application_rate"], 1.0)
        self.assertEqual(funnel["conversion_rates"]["response_rate"], 0.5)
        self.assertEqual(funnel["conversion_rates"]["interview_rate"], 0.5)

        machine = machine_response.json()["data"]
        self.assertEqual(machine["state"], "idle")
        self.assertEqual(machine["worker_status"], "idle")
        self.assertEqual(machine["coverage_remote"], 2)
        self.assertEqual(machine["coverage_onsite"], 1)
        self.assertEqual(machine["coverage_countries"], 2)
        self.assertEqual(machine["qualified_openings"], 2)
        self.assertEqual(machine["applications_started"], 2)
        self.assertEqual(machine["responses_total"], 1)
        self.assertEqual(machine["sources_total"], 1)
        self.assertEqual(machine["candidates_total"], 2)
        self.assertEqual(machine["auto_send_rate"], 1.0)
        self.assertEqual(machine["response_rate"], 0.5)


if __name__ == "__main__":
    unittest.main()
