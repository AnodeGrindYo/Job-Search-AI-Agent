"""Tests for the sources coverage-report CLI."""
from __future__ import annotations

import io
import json
import shutil
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

from app.cli.main import build_parser, handle_sources_coverage_report
from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.db.persistence.sources_registry import create_source


def make_root(name: str) -> Path:
    root_dir = Path(".test-work") / name
    if root_dir.exists():
        shutil.rmtree(root_dir, ignore_errors=True)
    root_dir.mkdir(parents=True, exist_ok=True)
    return root_dir.resolve()


class SourcesCoverageReportTests(unittest.TestCase):
    def test_cli_subcommand_registered(self) -> None:
        parser = build_parser()
        args = parser.parse_args(["sources", "coverage-report", "--format", "table"])
        self.assertEqual(args.format, "table")
        self.assertIsNotNone(getattr(args, "handler", None))

    def test_json_report_contains_coverage_metrics(self) -> None:
        root_dir = make_root("sources-coverage-report")
        try:
            config = load_config(root_dir)
            sqlite_path = bootstrap_from_config(config)
            connection = connect_database(sqlite_path)
            try:
                now = datetime.now(timezone.utc)
                crawled_recently = (now - timedelta(days=1)).isoformat()
                auto_inactivated_recently = (now - timedelta(days=2)).isoformat()
                active = create_source(
                    connection,
                    source_name="Active",
                    source_type="job_board",
                    root_url="https://active.example.test/jobs",
                    status="active",
                )
                inactive = create_source(
                    connection,
                    source_name="Inactive Empty",
                    source_type="job_board",
                    root_url="https://inactive.example.test/jobs",
                    status="inactive",
                )
                connection.execute(
                    """
                    UPDATE sources_registry
                    SET last_checked_at = ?,
                        yield_score = 0.8,
                        openings_extracted_count = 10,
                        openings_relevant_count = 8
                    WHERE id = ?;
                    """,
                    (crawled_recently, active.id),
                )
                connection.execute(
                    """
                    UPDATE sources_registry
                    SET consecutive_empty_crawls = 3,
                        last_checked_at = ?
                    WHERE id = ?;
                    """,
                    (auto_inactivated_recently, inactive.id),
                )
                connection.commit()
            finally:
                connection.close()

            args = SimpleNamespace(root_dir=root_dir, format="json")
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                rc = handle_sources_coverage_report(args)

            self.assertEqual(rc, 0)
            payload = json.loads(stdout.getvalue())
            self.assertEqual(payload["active_sources"], 1)
            self.assertEqual(payload["never_crawled_sources"], 0)
            self.assertEqual(payload["crawled_last_7_days_sources"], 2)
            self.assertEqual(payload["top_10_sources_by_yield_score"][0]["source_name"], "Active")
            self.assertEqual(payload["auto_inactivated_sources"][0]["source_name"], "Inactive Empty")
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
