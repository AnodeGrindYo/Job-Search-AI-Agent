"""Tests for durable workflow run ledger persistence (INIT-0055).

Covers: schema bootstrap, create/finish run helpers, create/finish step helpers,
list-runs filters, inspect-run shape, idempotent bootstrap, deterministic column ordering.
"""

from __future__ import annotations

import json
import os
import sqlite3
import tempfile
import unittest
from dataclasses import asdict
from pathlib import Path

from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.db.bootstrap import REQUIRED_TABLE_COLUMNS, SCHEMA_VERSION
from app.db.persistence.workflow_runs import (
    WorkflowRunRecord,
    WorkflowRunStepRecord,
    create_workflow_run,
    create_workflow_run_step,
    finish_workflow_run,
    finish_workflow_run_step,
    get_workflow_run_by_id,
    list_workflow_run_steps,
    list_workflow_runs,
)


class TestSchemaBootstrap(unittest.TestCase):
    def setUp(self):
        self._saved_db_path = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_wfr_schema_")).resolve()
        config = load_config(self.root_dir)
        self.sqlite_path = config.database.sqlite_path
        bootstrap_from_config(config)

    def tearDown(self):
        if self._saved_db_path is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db_path
        elif "FASTJOBCRAWLER_DB_PATH" in os.environ:
            del os.environ["FASTJOBCRAWLER_DB_PATH"]

    def test_workflow_runs_table_exists(self):
        conn = connect_database(self.sqlite_path)
        try:
            rows = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='workflow_runs';"
            ).fetchall()
            self.assertEqual(len(rows), 1)
        finally:
            conn.close()

    def test_workflow_run_steps_table_exists(self):
        conn = connect_database(self.sqlite_path)
        try:
            rows = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='workflow_run_steps';"
            ).fetchall()
            self.assertEqual(len(rows), 1)
        finally:
            conn.close()

    def test_workflow_runs_columns_match_required(self):
        conn = connect_database(self.sqlite_path)
        try:
            column_rows = conn.execute("PRAGMA table_info(workflow_runs);").fetchall()
            columns = [r[1] for r in column_rows]
            for col in REQUIRED_TABLE_COLUMNS["workflow_runs"]:
                self.assertIn(col, columns)
        finally:
            conn.close()

    def test_workflow_run_steps_columns_match_required(self):
        conn = connect_database(self.sqlite_path)
        try:
            column_rows = conn.execute("PRAGMA table_info(workflow_run_steps);").fetchall()
            columns = [r[1] for r in column_rows]
            for col in REQUIRED_TABLE_COLUMNS["workflow_run_steps"]:
                self.assertIn(col, columns)
        finally:
            conn.close()

    def test_cv_profile_table_exists(self):
        conn = connect_database(self.sqlite_path)
        try:
            rows = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='cv_profile';"
            ).fetchall()
            self.assertEqual(len(rows), 1)
        finally:
            conn.close()

    def test_cv_profile_columns_match_required(self):
        conn = connect_database(self.sqlite_path)
        try:
            column_rows = conn.execute("PRAGMA table_info(cv_profile);").fetchall()
            columns = [r[1] for r in column_rows]
            for col in REQUIRED_TABLE_COLUMNS["cv_profile"]:
                self.assertIn(col, columns)
        finally:
            conn.close()

    def test_cv_documents_table_exists(self):
        conn = connect_database(self.sqlite_path)
        try:
            rows = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='cv_documents';"
            ).fetchall()
            self.assertEqual(len(rows), 1)
        finally:
            conn.close()

    def test_cv_documents_columns_match_required(self):
        conn = connect_database(self.sqlite_path)
        try:
            column_rows = conn.execute("PRAGMA table_info(cv_documents);").fetchall()
            columns = [r[1] for r in column_rows]
            for col in REQUIRED_TABLE_COLUMNS["cv_documents"]:
                self.assertIn(col, columns)
        finally:
            conn.close()

    def test_form_templates_table_exists(self):
        conn = connect_database(self.sqlite_path)
        try:
            rows = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='form_templates';"
            ).fetchall()
            self.assertEqual(len(rows), 1)
        finally:
            conn.close()

    def test_form_templates_columns_match_required(self):
        conn = connect_database(self.sqlite_path)
        try:
            column_rows = conn.execute("PRAGMA table_info(form_templates);").fetchall()
            columns = [r[1] for r in column_rows]
            for col in REQUIRED_TABLE_COLUMNS["form_templates"]:
                self.assertIn(col, columns)
        finally:
            conn.close()

    def test_schema_version_matches_current_foundation(self):
        # SCHEMA_VERSION is updated as new tables are added (INIT-0131 v29, INIT-0133 v30)
        self.assertEqual(SCHEMA_VERSION, 30)
        conn = connect_database(self.sqlite_path)
        try:
            row = conn.execute("PRAGMA user_version;").fetchone()
            self.assertEqual(row[0], 30)
        finally:
            conn.close()

    def test_idempotent_bootstrap(self):
        config = load_config(self.root_dir)
        bootstrap_from_config(config)
        bootstrap_from_config(config)
        conn = connect_database(self.sqlite_path)
        try:
            rows = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='workflow_runs';"
            ).fetchall()
            self.assertEqual(len(rows), 1)
        finally:
            conn.close()


class TestCreateWorkflowRun(unittest.TestCase):
    def setUp(self):
        self._saved_db_path = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_wfr_create_")).resolve()
        config = load_config(self.root_dir)
        self.sqlite_path = config.database.sqlite_path
        bootstrap_from_config(config)
        self.conn = connect_database(self.sqlite_path)

    def tearDown(self):
        self.conn.close()
        if self._saved_db_path is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db_path
        elif "FASTJOBCRAWLER_DB_PATH" in os.environ:
            del os.environ["FASTJOBCRAWLER_DB_PATH"]

    def test_create_returns_record(self):
        rec = create_workflow_run(self.conn, workflow_name="test-wf")
        self.assertIsInstance(rec, WorkflowRunRecord)
        self.assertEqual(rec.workflow_name, "test-wf")
        self.assertEqual(rec.status, "running")
        self.assertEqual(rec.triggered_by, "cli")
        self.assertEqual(rec.dry_run, 0)
        self.assertIsNotNone(rec.started_at)
        self.assertIsNone(rec.finished_at)
        self.assertIsNone(rec.duration_seconds)
        self.assertIsNone(rec.summary_json)
        self.assertIsNone(rec.error_message)

    def test_create_with_explicit_started_at(self):
        rec = create_workflow_run(
            self.conn,
            workflow_name="test-wf",
            started_at="2025-01-01 12:00:00",
        )
        self.assertEqual(rec.started_at, "2025-01-01 12:00:00")

    def test_create_with_dry_run(self):
        rec = create_workflow_run(self.conn, workflow_name="test-wf", dry_run=True)
        self.assertEqual(rec.dry_run, 1)

    def test_create_with_custom_triggered_by(self):
        rec = create_workflow_run(
            self.conn,
            workflow_name="test-wf",
            triggered_by="recurring-proof-run",
        )
        self.assertEqual(rec.triggered_by, "recurring-proof-run")

    def test_ids_are_unique(self):
        r1 = create_workflow_run(self.conn, workflow_name="a")
        r2 = create_workflow_run(self.conn, workflow_name="b")
        self.assertNotEqual(r1.id, r2.id)


class TestFinishWorkflowRun(unittest.TestCase):
    def setUp(self):
        self._saved_db_path = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_wfr_finish_")).resolve()
        config = load_config(self.root_dir)
        self.sqlite_path = config.database.sqlite_path
        bootstrap_from_config(config)
        self.conn = connect_database(self.sqlite_path)

    def tearDown(self):
        self.conn.close()
        if self._saved_db_path is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db_path
        elif "FASTJOBCRAWLER_DB_PATH" in os.environ:
            del os.environ["FASTJOBCRAWLER_DB_PATH"]

    def test_finish_ok(self):
        rec = create_workflow_run(self.conn, workflow_name="wf")
        finished = finish_workflow_run(
            self.conn,
            rec.id,
            status="ok",
            finished_at="2025-01-01 12:05:00",
            duration_seconds=300.0,
            summary_json='{"status": "ok"}',
        )
        self.assertEqual(finished.status, "ok")
        self.assertEqual(finished.finished_at, "2025-01-01 12:05:00")
        self.assertEqual(finished.duration_seconds, 300.0)
        self.assertEqual(finished.summary_json, '{"status": "ok"}')
        self.assertIsNone(finished.error_message)

    def test_finish_error(self):
        rec = create_workflow_run(self.conn, workflow_name="wf")
        finished = finish_workflow_run(
            self.conn,
            rec.id,
            status="error",
            finished_at="2025-01-01 12:05:00",
            duration_seconds=10.0,
            error_message="step X failed",
        )
        self.assertEqual(finished.status, "error")
        self.assertEqual(finished.error_message, "step X failed")

    def test_finish_auto_timestamp(self):
        rec = create_workflow_run(self.conn, workflow_name="wf")
        finished = finish_workflow_run(self.conn, rec.id, status="ok")
        self.assertIsNotNone(finished.finished_at)

    def test_finish_nonexistent_raises(self):
        with self.assertRaises(RuntimeError):
            finish_workflow_run(self.conn, 99999, status="ok")


class TestCreateWorkflowRunStep(unittest.TestCase):
    def setUp(self):
        self._saved_db_path = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_wfrs_create_")).resolve()
        config = load_config(self.root_dir)
        self.sqlite_path = config.database.sqlite_path
        bootstrap_from_config(config)
        self.conn = connect_database(self.sqlite_path)
        self.run_rec = create_workflow_run(self.conn, workflow_name="wf")
        self.conn.commit()

    def tearDown(self):
        self.conn.close()
        if self._saved_db_path is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db_path
        elif "FASTJOBCRAWLER_DB_PATH" in os.environ:
            del os.environ["FASTJOBCRAWLER_DB_PATH"]

    def test_create_returns_record(self):
        step = create_workflow_run_step(
            self.conn,
            workflow_run_id=self.run_rec.id,
            step_name="expansion",
        )
        self.assertIsInstance(step, WorkflowRunStepRecord)
        self.assertEqual(step.workflow_run_id, self.run_rec.id)
        self.assertEqual(step.step_name, "expansion")
        self.assertEqual(step.status, "running")
        self.assertIsNone(step.finished_at)

    def test_create_with_explicit_started_at(self):
        step = create_workflow_run_step(
            self.conn,
            workflow_run_id=self.run_rec.id,
            step_name="promotion",
            started_at="2025-06-01 08:00:00",
        )
        self.assertEqual(step.started_at, "2025-06-01 08:00:00")


class TestFinishWorkflowRunStep(unittest.TestCase):
    def setUp(self):
        self._saved_db_path = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_wfrs_finish_")).resolve()
        config = load_config(self.root_dir)
        self.sqlite_path = config.database.sqlite_path
        bootstrap_from_config(config)
        self.conn = connect_database(self.sqlite_path)
        self.run_rec = create_workflow_run(self.conn, workflow_name="wf")
        self.step_rec = create_workflow_run_step(
            self.conn,
            workflow_run_id=self.run_rec.id,
            step_name="expansion",
        )
        self.conn.commit()

    def tearDown(self):
        self.conn.close()
        if self._saved_db_path is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db_path
        elif "FASTJOBCRAWLER_DB_PATH" in os.environ:
            del os.environ["FASTJOBCRAWLER_DB_PATH"]

    def test_finish_ok(self):
        finished = finish_workflow_run_step(
            self.conn,
            self.step_rec.id,
            status="ok",
            finished_at="2025-01-01 12:05:00",
            duration_seconds=5.0,
            summary_json='{"count": 3}',
        )
        self.assertEqual(finished.status, "ok")
        self.assertEqual(finished.finished_at, "2025-01-01 12:05:00")
        self.assertEqual(finished.duration_seconds, 5.0)
        self.assertEqual(finished.summary_json, '{"count": 3}')

    def test_finish_error(self):
        finished = finish_workflow_run_step(
            self.conn,
            self.step_rec.id,
            status="error",
            error_message="boom",
        )
        self.assertEqual(finished.status, "error")
        self.assertEqual(finished.error_message, "boom")

    def test_finish_nonexistent_raises(self):
        with self.assertRaises(RuntimeError):
            finish_workflow_run_step(self.conn, 99999, status="ok")


class TestListWorkflowRuns(unittest.TestCase):
    def setUp(self):
        self._saved_db_path = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_wfr_list_")).resolve()
        config = load_config(self.root_dir)
        self.sqlite_path = config.database.sqlite_path
        bootstrap_from_config(config)
        self.conn = connect_database(self.sqlite_path)

    def tearDown(self):
        self.conn.close()
        if self._saved_db_path is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db_path
        elif "FASTJOBCRAWLER_DB_PATH" in os.environ:
            del os.environ["FASTJOBCRAWLER_DB_PATH"]

    def test_empty_returns_empty(self):
        runs = list_workflow_runs(self.conn)
        self.assertEqual(runs, [])

    def test_returns_all_runs(self):
        create_workflow_run(self.conn, workflow_name="a")
        create_workflow_run(self.conn, workflow_name="b")
        runs = list_workflow_runs(self.conn)
        self.assertEqual(len(runs), 2)

    def test_filter_by_workflow_name(self):
        create_workflow_run(self.conn, workflow_name="alpha")
        create_workflow_run(self.conn, workflow_name="beta")
        runs = list_workflow_runs(self.conn, workflow_name="alpha")
        self.assertEqual(len(runs), 1)
        self.assertEqual(runs[0].workflow_name, "alpha")

    def test_filter_by_status(self):
        r1 = create_workflow_run(self.conn, workflow_name="wf")
        finish_workflow_run(self.conn, r1.id, status="ok")
        r2 = create_workflow_run(self.conn, workflow_name="wf")
        finish_workflow_run(self.conn, r2.id, status="error")
        runs = list_workflow_runs(self.conn, status="ok")
        self.assertEqual(len(runs), 1)
        self.assertEqual(runs[0].status, "ok")

    def test_limit(self):
        for i in range(5):
            create_workflow_run(self.conn, workflow_name="wf")
        runs = list_workflow_runs(self.conn, limit=2)
        self.assertEqual(len(runs), 2)

    def test_order_desc_by_id(self):
        r1 = create_workflow_run(self.conn, workflow_name="wf")
        r2 = create_workflow_run(self.conn, workflow_name="wf")
        runs = list_workflow_runs(self.conn)
        self.assertGreater(runs[0].id, runs[1].id)


class TestGetWorkflowRunById(unittest.TestCase):
    def setUp(self):
        self._saved_db_path = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_wfr_get_")).resolve()
        config = load_config(self.root_dir)
        self.sqlite_path = config.database.sqlite_path
        bootstrap_from_config(config)
        self.conn = connect_database(self.sqlite_path)

    def tearDown(self):
        self.conn.close()
        if self._saved_db_path is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db_path
        elif "FASTJOBCRAWLER_DB_PATH" in os.environ:
            del os.environ["FASTJOBCRAWLER_DB_PATH"]

    def test_found(self):
        rec = create_workflow_run(self.conn, workflow_name="test")
        found = get_workflow_run_by_id(self.conn, rec.id)
        self.assertIsNotNone(found)
        self.assertEqual(found.id, rec.id)

    def test_not_found(self):
        found = get_workflow_run_by_id(self.conn, 99999)
        self.assertIsNone(found)


class TestListWorkflowRunSteps(unittest.TestCase):
    def setUp(self):
        self._saved_db_path = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_wfrs_list_")).resolve()
        config = load_config(self.root_dir)
        self.sqlite_path = config.database.sqlite_path
        bootstrap_from_config(config)
        self.conn = connect_database(self.sqlite_path)
        self.run_rec = create_workflow_run(self.conn, workflow_name="wf")
        self.conn.commit()

    def tearDown(self):
        self.conn.close()
        if self._saved_db_path is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db_path
        elif "FASTJOBCRAWLER_DB_PATH" in os.environ:
            del os.environ["FASTJOBCRAWLER_DB_PATH"]

    def test_empty(self):
        steps = list_workflow_run_steps(self.conn, self.run_rec.id)
        self.assertEqual(steps, [])

    def test_returns_ordered_steps(self):
        create_workflow_run_step(self.conn, workflow_run_id=self.run_rec.id, step_name="a")
        create_workflow_run_step(self.conn, workflow_run_id=self.run_rec.id, step_name="b")
        steps = list_workflow_run_steps(self.conn, self.run_rec.id)
        self.assertEqual(len(steps), 2)
        self.assertEqual(steps[0].step_name, "a")
        self.assertEqual(steps[1].step_name, "b")

    def test_does_not_return_steps_from_other_run(self):
        other = create_workflow_run(self.conn, workflow_name="other")
        create_workflow_run_step(self.conn, workflow_run_id=other.id, step_name="x")
        create_workflow_run_step(self.conn, workflow_run_id=self.run_rec.id, step_name="y")
        steps = list_workflow_run_steps(self.conn, self.run_rec.id)
        self.assertEqual(len(steps), 1)
        self.assertEqual(steps[0].step_name, "y")


class TestCascadeDelete(unittest.TestCase):
    def setUp(self):
        self._saved_db_path = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_wfr_cascade_")).resolve()
        config = load_config(self.root_dir)
        self.sqlite_path = config.database.sqlite_path
        bootstrap_from_config(config)
        self.conn = connect_database(self.sqlite_path)

    def tearDown(self):
        self.conn.close()
        if self._saved_db_path is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db_path
        elif "FASTJOBCRAWLER_DB_PATH" in os.environ:
            del os.environ["FASTJOBCRAWLER_DB_PATH"]

    def test_deleting_run_cascades_to_steps(self):
        run = create_workflow_run(self.conn, workflow_name="wf")
        create_workflow_run_step(self.conn, workflow_run_id=run.id, step_name="s1")
        create_workflow_run_step(self.conn, workflow_run_id=run.id, step_name="s2")
        self.conn.commit()
        self.conn.execute("DELETE FROM workflow_runs WHERE id = ?;", (run.id,))
        self.conn.commit()
        steps = list_workflow_run_steps(self.conn, run.id)
        self.assertEqual(steps, [])


if __name__ == "__main__":
    unittest.main()
