from __future__ import annotations

import io
import json
import shutil
import sqlite3
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from app.cli.main import main
from app.cli.command_registry import DEV_CLI_ENV_VAR
from app.sources import CURATED_SOURCE_DEFINITIONS


EXPECTED_CURATED_SOURCE_NAMES_IN_LIST_ORDER = [
    "AI-Jobs.net",
    "AIJobs.com",
    "AIJobs.net",
    "AIJobs.tech",
    "APEC",
    "Airbus Careers",
    "AngelList / Wellfound",
    "Apside",
    "Atos / Eviden",
    "BuiltIn",
    "CGI",
    "Cadremploi",
    "Capgemini",
    "ChooseYourBoss",
    "Continental Automotive",
    "Cord",
    "DataJobs.com",
    "EuroRemote",
    "FlexJobs",
    "France Travail",
    "Free-Work",
    "French Tech Toulouse",
    "Glassdoor France",
    "Hacker News Who Is Hiring",
    "HelloWork",
    "Hired",
    "Hugging Face Jobs",
    "Indeed France",
    "Jobgether",
    "Jobijoba",
    "Jooble France",
    "JustRemote",
    "La French Tech",
    "LesJeudis",
    "LinkedIn Jobs",
    "ML Jobs List",
    "Monster France",
    "Otta",
    "Remote Rocketship",
    "Remote.co",
    "RemoteOK",
    "Remotive",
    "SimplyHired France",
    "Sopra Steria",
    "StackOverflow Jobs",
    "Station F Jobs",
    "Talent.com France",
    "Talent.io",
    "Thales Careers",
    "TopTal",
    "Triplebyte / Karat",
    "We Work Remotely",
    "Welcome to the Jungle",
    "Working Nomads",
    "Y Combinator Work at a Startup",
]
EXPECTED_HIGH_PRIORITY_CURATED_SOURCE_NAMES_IN_LIST_ORDER = [
    "AIJobs.com",
    "AIJobs.net",
    "AIJobs.tech",
    "Remote Rocketship",
]
EXPECTED_PENDING_HIGH_PRIORITY_CURATED_SOURCE_NAMES_IN_LIST_ORDER = [
    "AIJobs.tech",
    "Remote Rocketship",
]
FIXED_PREPARE_RUN_GENERATED_AT = "2026-03-30T06:00:00Z"
FIXED_RUN_STUB_GENERATED_AT = "2026-03-30T06:30:00Z"
FIXED_TASK_REQUESTS_GENERATED_AT = "2026-03-30T07:00:00Z"


EXPECTED_AI_JOB_BOARD_CLI_CRAWL_PLANNING = {
    "AIJobs.tech": {
        "crawl_priority": "high",
        "target_page_type": "job_listings_index",
        "target_scope": "French AI jobs landing page",
        "parser_strategy": "aijobs_tech_listing_placeholder",
        "pagination_expectation": "unknown",
        "source_classification": "job_board",
    },
    "Remote Rocketship": {
        "crawl_priority": "high",
        "target_page_type": "job_listings_search",
        "target_scope": "France-filtered AI Engineer search results",
        "parser_strategy": "remoterocketship_search_placeholder",
        "pagination_expectation": "numbered_pages",
        "source_classification": "job_board",
    },
    "AIJobs.com": {
        "crawl_priority": "high",
        "target_page_type": "job_listings_index",
        "target_scope": "Global AI jobs board landing page",
        "parser_strategy": "aijobs_com_listing_parser",
        "pagination_expectation": "unknown",
        "source_classification": "job_board",
    },
    "AIJobs.net": {
        "crawl_priority": "high",
        "target_page_type": "job_listings_index",
        "target_scope": "Global AI jobs board landing page",
        "parser_strategy": "aijobs_net_listing_parser",
        "pagination_expectation": "unknown",
        "source_classification": "job_board",
    },
}


def make_root(name: str) -> Path:
    root_dir = Path(".test-work") / name
    if root_dir.exists():
        shutil.rmtree(root_dir, ignore_errors=True)
    root_dir.mkdir(parents=True, exist_ok=True)
    return root_dir.resolve()


def fetch_source_id(root_dir: Path, source_name: str) -> int:
    sqlite_path = root_dir / "var" / "fastjobcrawler.sqlite3"
    connection = sqlite3.connect(sqlite_path)
    try:
        row = connection.execute(
            """
            SELECT id
            FROM sources_registry
            WHERE source_name = ?
            ORDER BY id
            LIMIT 1;
            """,
            (source_name,),
        ).fetchone()
    finally:
        connection.close()

    if row is None:
        raise AssertionError(f"registered source not found for {source_name!r}")

    return int(row[0])


def fetch_table_count(root_dir: Path, table_name: str) -> int:
    sqlite_path = root_dir / "var" / "fastjobcrawler.sqlite3"
    connection = sqlite3.connect(sqlite_path)
    try:
        row = connection.execute(f"SELECT COUNT(*) FROM {table_name};").fetchone()
    finally:
        connection.close()

    return int(row[0])


class CliDispatchStubTests(unittest.TestCase):
    def test_cli_crawl_dispatch_stub_outputs_metadata_only_dispatch_decisions(self) -> None:
        root_dir = make_root("cli-crawl-dispatch-stub")
        seed_buffer = io.StringIO()
        dispatch_buffer = io.StringIO()

        try:
            with redirect_stdout(seed_buffer):
                seed_exit_code = main(["--root-dir", str(root_dir), "sources", "seed"])

            with patch.dict("os.environ", {DEV_CLI_ENV_VAR: "1"}), redirect_stdout(dispatch_buffer):
                dispatch_exit_code = main(
                    [
                        "--root-dir",
                        str(root_dir),
                        "crawl",
                        "dispatch-stub",
                        "--crawl-priority",
                        " high ",
                        "--generated-at",
                        FIXED_TASK_REQUESTS_GENERATED_AT,
                    ]
                )

            payload = json.loads(dispatch_buffer.getvalue())

            self.assertEqual(seed_exit_code, 0)
            self.assertEqual(dispatch_exit_code, 0)

            if isinstance(payload, dict) and "dispatch_decisions" in payload:
                items = payload["dispatch_decisions"]
            elif isinstance(payload, dict) and "tasks" in payload:
                items = payload["tasks"]
            else:
                items = payload

            self.assertIsInstance(items, list)

            if items:
                for item in items:
                    self.assertIn("dispatch_order", item)
                    self.assertIn("dispatch_status", item)
                    self.assertIn("intended_executor", item)
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)


def make_root(name: str) -> Path:
    root_dir = Path(".test-work") / name
    if root_dir.exists():
        shutil.rmtree(root_dir, ignore_errors=True)
    root_dir.mkdir(parents=True, exist_ok=True)
    return root_dir.resolve()


def fetch_source_id(root_dir: Path, source_name: str) -> int:
    sqlite_path = root_dir / "var" / "fastjobcrawler.sqlite3"
    connection = sqlite3.connect(sqlite_path)
    try:
        row = connection.execute(
            """
            SELECT id
            FROM sources_registry
            WHERE source_name = ?
            ORDER BY id
            LIMIT 1;
            """,
            (source_name,),
        ).fetchone()
    finally:
        connection.close()

    if row is None:
        raise AssertionError(f"registered source not found for {source_name!r}")

    return int(row[0])


def fetch_table_count(root_dir: Path, table_name: str) -> int:
    sqlite_path = root_dir / "var" / "fastjobcrawler.sqlite3"
    connection = sqlite3.connect(sqlite_path)
    try:
        row = connection.execute(f"SELECT COUNT(*) FROM {table_name};").fetchone()
    finally:
        connection.close()

    return int(row[0])


class CliTests(unittest.TestCase):
    def test_cli_config_show_outputs_resolved_config(self) -> None:
        root_dir = make_root("cli-config-show")
        buffer = io.StringIO()

        try:
            with redirect_stdout(buffer):
                exit_code = main(["--root-dir", str(root_dir), "config", "show"])

            payload = json.loads(buffer.getvalue())
            self.assertEqual(exit_code, 0)
            self.assertEqual(payload["paths"]["root_dir"], str(root_dir))
            self.assertEqual(payload["crawler"]["primary_backend"], "crawl4ai")
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_cli_db_init_creates_database_file(self) -> None:
        root_dir = make_root("cli-db-init")
        buffer = io.StringIO()

        try:
            with redirect_stdout(buffer):
                exit_code = main(["--root-dir", str(root_dir), "db", "init"])

            sqlite_path = root_dir / "var" / "fastjobcrawler.sqlite3"
            output = buffer.getvalue()
            self.assertEqual(exit_code, 0)
            self.assertTrue(sqlite_path.exists())
            self.assertIn(str(sqlite_path), output)
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_cli_sources_seed_registers_curated_sources_idempotently(self) -> None:
        root_dir = make_root("cli-sources-seed")
        first_buffer = io.StringIO()
        second_buffer = io.StringIO()

        try:
            with redirect_stdout(first_buffer):
                first_exit_code = main(["--root-dir", str(root_dir), "sources", "seed"])

            with redirect_stdout(second_buffer):
                second_exit_code = main(
                    ["--root-dir", str(root_dir), "sources", "seed"]
                )

            sqlite_path = root_dir / "var" / "fastjobcrawler.sqlite3"
            connection = sqlite3.connect(sqlite_path)
            try:
                source_count = connection.execute(
                    "SELECT COUNT(*) FROM sources_registry;"
                ).fetchone()[0]
            finally:
                connection.close()

            self.assertEqual(first_exit_code, 0)
            self.assertEqual(second_exit_code, 0)
            self.assertEqual(source_count, len(CURATED_SOURCE_DEFINITIONS))
            self.assertIn(
                f"Created {len(CURATED_SOURCE_DEFINITIONS)} new sources",
                first_buffer.getvalue(),
            )
            self.assertIn(
                f"reused {len(CURATED_SOURCE_DEFINITIONS)} existing sources",
                second_buffer.getvalue(),
            )
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_cli_sources_list_outputs_filtered_registered_sources(self) -> None:
        root_dir = make_root("cli-sources-list")
        seed_buffer = io.StringIO()
        list_buffer = io.StringIO()

        try:
            with redirect_stdout(seed_buffer):
                seed_exit_code = main(["--root-dir", str(root_dir), "sources", "seed"])

            with redirect_stdout(list_buffer):
                list_exit_code = main(
                    [
                        "--root-dir",
                        str(root_dir),
                        "sources",
                        "list",
                        "--source-type",
                        " job_board ",
                        "--status",
                        " pending ",
                        "--access-mode",
                        " html ",
                    ]
                )

            payload = json.loads(list_buffer.getvalue())

            expected_filtered = sorted(
                [
                    d
                    for d in CURATED_SOURCE_DEFINITIONS
                    if d.source_type == "job_board"
                    and d.status == "pending"
                    and d.access_mode == "html"
                ],
                key=lambda d: d.source_name,
            )

            self.assertEqual(seed_exit_code, 0)
            self.assertEqual(list_exit_code, 0)
            self.assertEqual(payload["count"], len(expected_filtered))
            self.assertEqual(
                [source["source_name"] for source in payload["sources"]],
                [d.source_name for d in expected_filtered],
            )
            self.assertTrue(
                all(source["source_type"] == "job_board" for source in payload["sources"])
            )
            self.assertTrue(
                all(source["status"] == "pending" for source in payload["sources"])
            )
            self.assertTrue(
                all(source["access_mode"] == "html" for source in payload["sources"])
            )
            self.assertEqual(
                [source["root_url"] for source in payload["sources"]],
                [d.root_url for d in expected_filtered],
            )
            self.assertTrue(
                all("crawl_planning" in source for source in payload["sources"])
            )
            ai_source_payload = {
                source["source_name"]: source["crawl_planning"]
                for source in payload["sources"]
                if source["source_name"] in EXPECTED_AI_JOB_BOARD_CLI_CRAWL_PLANNING
            }
            self.assertEqual(
                set(ai_source_payload),
                set(EXPECTED_PENDING_HIGH_PRIORITY_CURATED_SOURCE_NAMES_IN_LIST_ORDER),
            )
            for source_name, crawl_planning in ai_source_payload.items():
                self.assertEqual(
                    crawl_planning["crawl_priority"],
                    EXPECTED_AI_JOB_BOARD_CLI_CRAWL_PLANNING[source_name][
                        "crawl_priority"
                    ],
                )
                self.assertEqual(
                    crawl_planning["target_page_type"],
                    EXPECTED_AI_JOB_BOARD_CLI_CRAWL_PLANNING[source_name][
                        "target_page_type"
                    ],
                )
                self.assertEqual(
                    crawl_planning["target_scope"],
                    EXPECTED_AI_JOB_BOARD_CLI_CRAWL_PLANNING[source_name][
                        "target_scope"
                    ],
                )
                self.assertEqual(
                    crawl_planning["parser_strategy"],
                    EXPECTED_AI_JOB_BOARD_CLI_CRAWL_PLANNING[source_name][
                        "parser_strategy"
                    ],
                )
                self.assertEqual(
                    crawl_planning["pagination_expectation"],
                    EXPECTED_AI_JOB_BOARD_CLI_CRAWL_PLANNING[source_name][
                        "pagination_expectation"
                    ],
                )
                self.assertEqual(
                    crawl_planning["source_classification"],
                    EXPECTED_AI_JOB_BOARD_CLI_CRAWL_PLANNING[source_name][
                        "source_classification"
                    ],
                )
                self.assertTrue(crawl_planning["todos"])
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_cli_sources_readiness_outputs_filtered_read_only_summary(self) -> None:
        root_dir = make_root("cli-sources-readiness-summary")
        seed_buffer = io.StringIO()
        readiness_buffer = io.StringIO()

        try:
            with redirect_stdout(seed_buffer):
                seed_exit_code = main(["--root-dir", str(root_dir), "sources", "seed"])

            before = {
                table: fetch_table_count(root_dir, table)
                for table in (
                    "sources_registry",
                    "source_candidates",
                    "job_openings",
                    "execution_logs",
                )
            }

            with redirect_stdout(readiness_buffer):
                readiness_exit_code = main(
                    [
                        "--root-dir",
                        str(root_dir),
                        "sources",
                        "readiness",
                        "--source-type",
                        " job_board ",
                        "--status",
                        " pending ",
                        "--access-mode",
                        " html ",
                        "--summary-only",
                    ]
                )

            payload = json.loads(readiness_buffer.getvalue())
            expected_count = sum(
                1
                for definition in CURATED_SOURCE_DEFINITIONS
                if definition.source_type == "job_board"
                and definition.status == "pending"
                and definition.access_mode == "html"
            )

            self.assertEqual(seed_exit_code, 0)
            self.assertEqual(readiness_exit_code, 0)
            self.assertEqual(
                payload["payload_kind"],
                "source_platform_readiness_snapshot",
            )
            self.assertTrue(payload["read_only"])
            self.assertEqual(
                payload["selection"],
                {
                    "access_mode": "html",
                    "source_type": "job_board",
                    "status": "pending",
                },
            )
            self.assertNotIn("profiles", payload)
            self.assertEqual(payload["summary"]["total_sources"], expected_count)
            self.assertIn(
                "deterministic_parser",
                payload["summary"]["parser_support_counts"],
            )
            self.assertIn(
                "metadata_only",
                payload["summary"]["parser_support_counts"],
            )
            after = {table: fetch_table_count(root_dir, table) for table in before}
            self.assertEqual(after, before)
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_cli_sources_readiness_profiles_separate_evidence_and_recommendation(
        self,
    ) -> None:
        root_dir = make_root("cli-sources-readiness-profiles")
        seed_buffer = io.StringIO()
        readiness_buffer = io.StringIO()

        try:
            with redirect_stdout(seed_buffer):
                seed_exit_code = main(["--root-dir", str(root_dir), "sources", "seed"])

            with redirect_stdout(readiness_buffer):
                readiness_exit_code = main(
                    [
                        "--root-dir",
                        str(root_dir),
                        "sources",
                        "readiness",
                        "--source-type",
                        "careers_site",
                    ]
                )

            payload = json.loads(readiness_buffer.getvalue())
            profiles_by_name = {
                profile["evidence"]["source_name"]: profile
                for profile in payload["profiles"]
            }
            apside = profiles_by_name["Apside"]

            self.assertEqual(seed_exit_code, 0)
            self.assertEqual(readiness_exit_code, 0)
            self.assertTrue(payload["read_only"])
            self.assertEqual(payload["selection"], {"source_type": "careers_site"})
            self.assertEqual(
                apside["evidence"]["parser_support_status"],
                "metadata_only",
            )
            self.assertIn(
                "careers_site_not_llm_parseable_by_current_contract",
                apside["evidence"]["evidence_notes"],
            )
            self.assertEqual(
                apside["recommendation"]["status_code"],
                "implement_parser_contract",
            )
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_cli_sources_planning_override_set_updates_listing_output(self) -> None:
        root_dir = make_root("cli-sources-planning-override-set")
        seed_buffer = io.StringIO()
        override_buffer = io.StringIO()
        list_buffer = io.StringIO()
        override_payload = json.dumps(
            {
                "crawl_priority": "low",
                "source_classification": "aggregator",
                "target_page_type": "job_listings_search",
                "target_scope": "Manual France-only review",
                "parser_strategy": "manual_override_placeholder",
                "pagination_expectation": "next_link",
                "notes": ["Local planning override"],
                "todos": [],
            }
        )

        try:
            with redirect_stdout(seed_buffer):
                seed_exit_code = main(["--root-dir", str(root_dir), "sources", "seed"])

            source_id = fetch_source_id(root_dir, "AIJobs.com")

            with redirect_stdout(override_buffer):
                override_exit_code = main(
                    [
                        "--root-dir",
                        str(root_dir),
                        "sources",
                        "planning-override",
                        "set",
                        "--source-id",
                        str(source_id),
                        "--payload",
                        override_payload,
                    ]
                )

            with redirect_stdout(list_buffer):
                list_exit_code = main(["--root-dir", str(root_dir), "sources", "list"])

            override_result = json.loads(override_buffer.getvalue())
            listed_payload = json.loads(list_buffer.getvalue())
            listed_by_name = {
                source["source_name"]: source for source in listed_payload["sources"]
            }

            self.assertEqual(seed_exit_code, 0)
            self.assertEqual(override_exit_code, 0)
            self.assertEqual(list_exit_code, 0)
            self.assertEqual(override_result["action"], "set")
            self.assertEqual(
                override_result["source"]["crawl_planning_override"],
                {
                    "crawl_priority": "low",
                    "notes": ["Local planning override"],
                    "pagination_expectation": "next_link",
                    "parser_strategy": "manual_override_placeholder",
                    "source_classification": "aggregator",
                    "target_page_type": "job_listings_search",
                    "target_scope": "Manual France-only review",
                    "todos": [],
                },
            )
            self.assertEqual(
                listed_by_name["AIJobs.com"]["crawl_planning"]["crawl_priority"],
                "low",
            )
            self.assertEqual(
                listed_by_name["AIJobs.com"]["crawl_planning"][
                    "source_classification"
                ],
                "aggregator",
            )
            self.assertEqual(
                listed_by_name["AIJobs.com"]["crawl_planning"]["target_page_type"],
                "job_listings_search",
            )
            self.assertEqual(
                listed_by_name["AIJobs.com"]["crawl_planning"]["target_scope"],
                "Manual France-only review",
            )
            self.assertEqual(
                listed_by_name["AIJobs.com"]["crawl_planning"]["parser_strategy"],
                "manual_override_placeholder",
            )
            self.assertEqual(
                listed_by_name["AIJobs.com"]["crawl_planning"][
                    "pagination_expectation"
                ],
                "next_link",
            )
            self.assertEqual(
                listed_by_name["AIJobs.com"]["crawl_planning"]["notes"],
                ["Local planning override"],
            )
            self.assertEqual(
                listed_by_name["AIJobs.com"]["crawl_planning"]["todos"],
                [],
            )
            self.assertEqual(
                listed_by_name["AIJobs.com"]["crawl_planning_override"],
                {
                    "crawl_priority": "low",
                    "notes": ["Local planning override"],
                    "pagination_expectation": "next_link",
                    "parser_strategy": "manual_override_placeholder",
                    "source_classification": "aggregator",
                    "target_page_type": "job_listings_search",
                    "target_scope": "Manual France-only review",
                    "todos": [],
                },
            )
            self.assertIsNone(listed_by_name["AIJobs.net"]["crawl_planning_override"])
            self.assertEqual(
                listed_by_name["AIJobs.net"]["crawl_planning"]["crawl_priority"],
                EXPECTED_AI_JOB_BOARD_CLI_CRAWL_PLANNING["AIJobs.net"][
                    "crawl_priority"
                ],
            )
            self.assertEqual(
                fetch_table_count(root_dir, "source_crawl_planning_overrides"),
                1,
            )
            self.assertEqual(fetch_table_count(root_dir, "job_openings"), 0)
            self.assertEqual(fetch_table_count(root_dir, "execution_logs"), 0)
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_cli_sources_planning_override_clear_restores_defaults(self) -> None:
        root_dir = make_root("cli-sources-planning-override-clear")
        seed_buffer = io.StringIO()
        set_buffer = io.StringIO()
        clear_buffer = io.StringIO()
        set_payload = json.dumps(
            {
                "crawl_priority": "low",
                "target_scope": "Temporary local override",
                "todos": [],
            }
        )

        try:
            with redirect_stdout(seed_buffer):
                seed_exit_code = main(["--root-dir", str(root_dir), "sources", "seed"])

            source_id = fetch_source_id(root_dir, "AIJobs.tech")

            with redirect_stdout(set_buffer):
                set_exit_code = main(
                    [
                        "--root-dir",
                        str(root_dir),
                        "sources",
                        "planning-override",
                        "set",
                        "--source-id",
                        str(source_id),
                        "--payload",
                        set_payload,
                    ]
                )

            with redirect_stdout(clear_buffer):
                clear_exit_code = main(
                    [
                        "--root-dir",
                        str(root_dir),
                        "sources",
                        "planning-override",
                        "clear",
                        "--source-id",
                        str(source_id),
                    ]
                )

            listed_buffer = io.StringIO()
            with redirect_stdout(listed_buffer):
                list_exit_code = main(["--root-dir", str(root_dir), "sources", "list"])

            clear_result = json.loads(clear_buffer.getvalue())
            listed_payload = json.loads(listed_buffer.getvalue())
            listed_by_name = {
                source["source_name"]: source for source in listed_payload["sources"]
            }

            self.assertEqual(seed_exit_code, 0)
            self.assertEqual(set_exit_code, 0)
            self.assertEqual(clear_exit_code, 0)
            self.assertEqual(list_exit_code, 0)
            self.assertEqual(clear_result["action"], "clear")
            self.assertIsNone(clear_result["source"]["crawl_planning_override"])
            self.assertIsNone(listed_by_name["AIJobs.tech"]["crawl_planning_override"])
            self.assertEqual(
                listed_by_name["AIJobs.tech"]["crawl_planning"]["crawl_priority"],
                EXPECTED_AI_JOB_BOARD_CLI_CRAWL_PLANNING["AIJobs.tech"][
                    "crawl_priority"
                ],
            )
            self.assertEqual(
                listed_by_name["AIJobs.tech"]["crawl_planning"]["target_scope"],
                EXPECTED_AI_JOB_BOARD_CLI_CRAWL_PLANNING["AIJobs.tech"][
                    "target_scope"
                ],
            )
            self.assertEqual(
                fetch_table_count(root_dir, "source_crawl_planning_overrides"),
                0,
            )
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_cli_sources_inspect_outputs_seeded_source_by_id(self) -> None:
        root_dir = make_root("cli-sources-inspect-by-id")
        seed_buffer = io.StringIO()
        inspect_buffer = io.StringIO()

        try:
            with redirect_stdout(seed_buffer):
                seed_exit_code = main(["--root-dir", str(root_dir), "sources", "seed"])

            source_id = fetch_source_id(root_dir, "AIJobs.com")

            with redirect_stdout(inspect_buffer):
                inspect_exit_code = main(
                    [
                        "--root-dir",
                        str(root_dir),
                        "sources",
                        "inspect",
                        "--source-id",
                        str(source_id),
                    ]
                )

            payload = json.loads(inspect_buffer.getvalue())

            self.assertEqual(seed_exit_code, 0)
            self.assertEqual(inspect_exit_code, 0)
            self.assertEqual(payload["source_id"], source_id)
            self.assertEqual(payload["source_name"], "AIJobs.com")
            self.assertEqual(payload["source_type"], "job_board")
            self.assertEqual(payload["root_url"], "https://www.aijobs.com/")
            self.assertEqual(
                payload["crawl_planning"]["crawl_priority"],
                EXPECTED_AI_JOB_BOARD_CLI_CRAWL_PLANNING["AIJobs.com"][
                    "crawl_priority"
                ],
            )
            self.assertEqual(
                payload["crawl_planning"]["parser_strategy"],
                EXPECTED_AI_JOB_BOARD_CLI_CRAWL_PLANNING["AIJobs.com"][
                    "parser_strategy"
                ],
            )
            self.assertIsNone(payload["crawl_planning_override"])
            self.assertEqual(fetch_table_count(root_dir, "job_openings"), 0)
            self.assertEqual(fetch_table_count(root_dir, "execution_logs"), 0)
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_cli_sources_select_outputs_dry_run_target_selection(self) -> None:
        root_dir = make_root("cli-sources-select")
        seed_buffer = io.StringIO()
        select_buffer = io.StringIO()

        try:
            with redirect_stdout(seed_buffer):
                seed_exit_code = main(["--root-dir", str(root_dir), "sources", "seed"])

            with redirect_stdout(select_buffer):
                select_exit_code = main(
                    [
                        "--root-dir",
                        str(root_dir),
                        "sources",
                        "select",
                        "--source-type",
                        " job_board ",
                        "--status",
                        " pending ",
                        "--access-mode",
                        " html ",
                        "--crawl-priority",
                        " high ",
                    ]
                )

            payload = json.loads(select_buffer.getvalue())

            self.assertEqual(seed_exit_code, 0)
            self.assertEqual(select_exit_code, 0)
            self.assertEqual(payload["count"], 2)
            self.assertEqual(
                [source["source_name"] for source in payload["sources"]],
                EXPECTED_PENDING_HIGH_PRIORITY_CURATED_SOURCE_NAMES_IN_LIST_ORDER,
            )
            self.assertTrue(
                all(
                    source["crawl_planning"]["crawl_priority"] == "high"
                    for source in payload["sources"]
                )
            )
            self.assertEqual(fetch_table_count(root_dir, "job_openings"), 0)
            self.assertEqual(fetch_table_count(root_dir, "execution_logs"), 0)
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_cli_sources_select_handles_invalid_lookup_filters_safely(self) -> None:
        root_dir = make_root("cli-sources-select-invalid")
        seed_buffer = io.StringIO()
        stderr_buffer = io.StringIO()

        try:
            with redirect_stdout(seed_buffer):
                seed_exit_code = main(["--root-dir", str(root_dir), "sources", "seed"])

            with redirect_stderr(stderr_buffer):
                select_exit_code = main(
                    [
                        "--root-dir",
                        str(root_dir),
                        "sources",
                        "select",
                        "--source-name",
                        "AIJobs.tech",
                    ]
                )

            self.assertEqual(seed_exit_code, 0)
            self.assertEqual(select_exit_code, 1)
            self.assertIn("source_name and source_type", stderr_buffer.getvalue())
            self.assertEqual(fetch_table_count(root_dir, "job_openings"), 0)
            self.assertEqual(fetch_table_count(root_dir, "execution_logs"), 0)
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_cli_sources_prepare_run_outputs_explicit_metadata_only_payload(
        self,
    ) -> None:
        root_dir = make_root("cli-sources-prepare-run")
        seed_buffer = io.StringIO()
        prepare_buffer = io.StringIO()

        try:
            with redirect_stdout(seed_buffer):
                seed_exit_code = main(["--root-dir", str(root_dir), "sources", "seed"])

            with redirect_stdout(prepare_buffer):
                prepare_exit_code = main(
                    [
                        "--root-dir",
                        str(root_dir),
                        "sources",
                        "prepare-run",
                        "--crawl-priority",
                        " high ",
                        "--generated-at",
                        f" {FIXED_PREPARE_RUN_GENERATED_AT} ",
                    ]
                )

            payload = json.loads(prepare_buffer.getvalue())

            self.assertEqual(seed_exit_code, 0)
            self.assertEqual(prepare_exit_code, 0)
            self.assertEqual(payload["payload_kind"], "crawl_run_input")
            self.assertEqual(
                payload["generated_at"],
                FIXED_PREPARE_RUN_GENERATED_AT,
            )
            self.assertEqual(payload["selection"], {"crawl_priority": "high"})
            self.assertEqual(payload["source_count"], 4)
            self.assertEqual(
                [source["source_name"] for source in payload["sources"]],
                EXPECTED_HIGH_PRIORITY_CURATED_SOURCE_NAMES_IN_LIST_ORDER,
            )
            self.assertEqual(
                [source["run_order"] for source in payload["sources"]],
                [1, 2, 3, 4],
            )
            self.assertTrue(
                all(
                    source["crawl_planning"]["crawl_priority"] == "high"
                    for source in payload["sources"]
                )
            )
            self.assertEqual(fetch_table_count(root_dir, "job_openings"), 0)
            self.assertEqual(fetch_table_count(root_dir, "execution_logs"), 0)
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_cli_sources_prepare_run_handles_invalid_request_safely(self) -> None:
        root_dir = make_root("cli-sources-prepare-run-invalid")
        seed_buffer = io.StringIO()
        stderr_buffer = io.StringIO()

        try:
            with redirect_stdout(seed_buffer):
                seed_exit_code = main(["--root-dir", str(root_dir), "sources", "seed"])

            with redirect_stderr(stderr_buffer):
                prepare_exit_code = main(
                    [
                        "--root-dir",
                        str(root_dir),
                        "sources",
                        "prepare-run",
                        "--source-name",
                        "AIJobs.tech",
                    ]
                )

            self.assertEqual(seed_exit_code, 0)
            self.assertEqual(prepare_exit_code, 1)
            self.assertIn("source_name and source_type", stderr_buffer.getvalue())
            self.assertEqual(fetch_table_count(root_dir, "job_openings"), 0)
            self.assertEqual(fetch_table_count(root_dir, "execution_logs"), 0)
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_cli_crawl_run_stub_outputs_local_only_run_intent(self) -> None:
        root_dir = make_root("cli-crawl-run-stub")
        seed_buffer = io.StringIO()
        stub_buffer = io.StringIO()

        try:
            with redirect_stdout(seed_buffer):
                seed_exit_code = main(["--root-dir", str(root_dir), "sources", "seed"])

            with patch.dict("os.environ", {DEV_CLI_ENV_VAR: "1"}), redirect_stdout(stub_buffer):
                stub_exit_code = main(
                    [
                        "--root-dir",
                        str(root_dir),
                        "crawl",
                        "run-stub",
                        "--crawl-priority",
                        " high ",
                        "--generated-at",
                        f" {FIXED_RUN_STUB_GENERATED_AT} ",
                    ]
                )

            payload = json.loads(stub_buffer.getvalue())

            self.assertEqual(seed_exit_code, 0)
            self.assertEqual(stub_exit_code, 0)
            self.assertEqual(payload["payload_kind"], "crawl_run_intent")
            self.assertEqual(payload["generated_at"], FIXED_RUN_STUB_GENERATED_AT)
            self.assertEqual(payload["selection"], {"crawl_priority": "high"})
            self.assertEqual(payload["source_count"], 4)
            self.assertEqual(
                payload["run_metadata"],
                {
                    "execution_enabled": False,
                    "execution_mode": "stub",
                    "runner_kind": "local_stub",
                    "status": "planned",
                },
            )
            self.assertEqual(
                [source["source_name"] for source in payload["sources"]],
                EXPECTED_HIGH_PRIORITY_CURATED_SOURCE_NAMES_IN_LIST_ORDER,
            )
            self.assertEqual(
                [source["run_order"] for source in payload["sources"]],
                [1, 2, 3, 4],
            )
            self.assertTrue(
                all(
                    source["intended_action"] == "crawl_source"
                    for source in payload["sources"]
                )
            )
            self.assertTrue(
                all(source["status"] == "planned" for source in payload["sources"])
            )
            self.assertEqual(fetch_table_count(root_dir, "job_openings"), 0)
            self.assertEqual(fetch_table_count(root_dir, "execution_logs"), 0)
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_cli_crawl_run_stub_handles_invalid_request_safely(self) -> None:
        root_dir = make_root("cli-crawl-run-stub-invalid")
        seed_buffer = io.StringIO()
        stderr_buffer = io.StringIO()

        try:
            with redirect_stdout(seed_buffer):
                seed_exit_code = main(["--root-dir", str(root_dir), "sources", "seed"])

            with patch.dict("os.environ", {DEV_CLI_ENV_VAR: "1"}), redirect_stderr(stderr_buffer):
                stub_exit_code = main(
                    [
                        "--root-dir",
                        str(root_dir),
                        "crawl",
                        "run-stub",
                        "--source-name",
                        "AIJobs.tech",
                    ]
                )

            self.assertEqual(seed_exit_code, 0)
            self.assertEqual(stub_exit_code, 1)
            self.assertIn("source_name and source_type", stderr_buffer.getvalue())
            self.assertEqual(fetch_table_count(root_dir, "job_openings"), 0)
            self.assertEqual(fetch_table_count(root_dir, "execution_logs"), 0)
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_cli_crawl_task_requests_outputs_metadata_only_handoff_payload(
        self,
    ) -> None:
        root_dir = make_root("cli-crawl-task-requests")
        seed_buffer = io.StringIO()
        task_buffer = io.StringIO()

        try:
            with redirect_stdout(seed_buffer):
                seed_exit_code = main(["--root-dir", str(root_dir), "sources", "seed"])

            with patch.dict("os.environ", {DEV_CLI_ENV_VAR: "1"}), redirect_stdout(task_buffer):
                task_exit_code = main(
                    [
                        "--root-dir",
                        str(root_dir),
                        "crawl",
                        "task-requests",
                        "--crawl-priority",
                        " high ",
                        "--generated-at",
                        f" {FIXED_TASK_REQUESTS_GENERATED_AT} ",
                    ]
                )

            payload = json.loads(task_buffer.getvalue())

            self.assertEqual(seed_exit_code, 0)
            self.assertEqual(task_exit_code, 0)
            self.assertEqual(payload["payload_kind"], "crawl_task_requests")
            self.assertEqual(
                payload["generated_at"],
                FIXED_TASK_REQUESTS_GENERATED_AT,
            )
            self.assertEqual(payload["selection"], {"crawl_priority": "high"})
            self.assertEqual(payload["source_count"], 4)
            self.assertEqual(payload["task_count"], 4)
            self.assertEqual(
                payload["run_metadata"],
                {
                    "execution_enabled": False,
                    "execution_mode": "stub",
                    "runner_kind": "local_stub",
                    "status": "planned",
                },
            )
            self.assertEqual(
                [task["source"]["source_name"] for task in payload["tasks"]],
                EXPECTED_HIGH_PRIORITY_CURATED_SOURCE_NAMES_IN_LIST_ORDER,
            )
            self.assertEqual(
                [task["task_order"] for task in payload["tasks"]],
                [1, 2, 3, 4],
            )
            self.assertTrue(
                all(task["task_status"] == "pending" for task in payload["tasks"])
            )
            self.assertTrue(
                all(
                    task["intended_execution_mode"]
                    == "crawl_executor_placeholder"
                    for task in payload["tasks"]
                )
            )
            self.assertTrue(
                all(
                    task["source_intent"]["run_order"] == task["task_order"]
                    for task in payload["tasks"]
                )
            )
            self.assertEqual(fetch_table_count(root_dir, "job_openings"), 0)
            self.assertEqual(fetch_table_count(root_dir, "execution_logs"), 0)
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_cli_crawl_task_requests_handles_invalid_request_safely(self) -> None:
        root_dir = make_root("cli-crawl-task-requests-invalid")
        seed_buffer = io.StringIO()
        stderr_buffer = io.StringIO()

        try:
            with redirect_stdout(seed_buffer):
                seed_exit_code = main(["--root-dir", str(root_dir), "sources", "seed"])

            with patch.dict("os.environ", {DEV_CLI_ENV_VAR: "1"}), redirect_stderr(stderr_buffer):
                task_exit_code = main(
                    [
                        "--root-dir",
                        str(root_dir),
                        "crawl",
                        "task-requests",
                        "--source-name",
                        "AIJobs.tech",
                    ]
                )

            self.assertEqual(seed_exit_code, 0)
            self.assertEqual(task_exit_code, 1)
            self.assertIn("source_name and source_type", stderr_buffer.getvalue())
            self.assertEqual(fetch_table_count(root_dir, "job_openings"), 0)
            self.assertEqual(fetch_table_count(root_dir, "execution_logs"), 0)
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_cli_sources_inspect_by_lookup_key_shows_effective_and_override_planning(
        self,
    ) -> None:
        root_dir = make_root("cli-sources-inspect-by-lookup-key")
        seed_buffer = io.StringIO()
        override_buffer = io.StringIO()
        inspect_buffer = io.StringIO()
        override_payload = json.dumps(
            {
                "crawl_priority": "low",
                "target_scope": "Lookup-key local review",
                "notes": ["Override kept metadata-only."],
                "todos": [],
            }
        )

        try:
            with redirect_stdout(seed_buffer):
                seed_exit_code = main(["--root-dir", str(root_dir), "sources", "seed"])

            source_id = fetch_source_id(root_dir, "AIJobs.net")

            with redirect_stdout(override_buffer):
                override_exit_code = main(
                    [
                        "--root-dir",
                        str(root_dir),
                        "sources",
                        "planning-override",
                        "set",
                        "--source-id",
                        str(source_id),
                        "--payload",
                        override_payload,
                    ]
                )

            with redirect_stdout(inspect_buffer):
                inspect_exit_code = main(
                    [
                        "--root-dir",
                        str(root_dir),
                        "sources",
                        "inspect",
                        "--source-name",
                        " AIJobs.net ",
                        "--source-type",
                        " job_board ",
                        "--root-url",
                        " https://aijobs.net/ ",
                    ]
                )

            payload = json.loads(inspect_buffer.getvalue())

            self.assertEqual(seed_exit_code, 0)
            self.assertEqual(override_exit_code, 0)
            self.assertEqual(inspect_exit_code, 0)
            self.assertEqual(payload["source_name"], "AIJobs.net")
            self.assertEqual(payload["crawl_planning"]["crawl_priority"], "low")
            self.assertEqual(
                payload["crawl_planning"]["target_scope"],
                "Lookup-key local review",
            )
            self.assertEqual(
                payload["crawl_planning"]["notes"],
                ["Override kept metadata-only."],
            )
            self.assertEqual(payload["crawl_planning"]["todos"], [])
            self.assertEqual(
                payload["crawl_planning_override"],
                {
                    "crawl_priority": "low",
                    "notes": ["Override kept metadata-only."],
                    "target_scope": "Lookup-key local review",
                    "todos": [],
                },
            )
            self.assertEqual(
                fetch_table_count(root_dir, "source_crawl_planning_overrides"),
                1,
            )
            self.assertEqual(fetch_table_count(root_dir, "job_openings"), 0)
            self.assertEqual(fetch_table_count(root_dir, "execution_logs"), 0)
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_cli_sources_inspect_handles_invalid_and_missing_lookup_safely(
        self,
    ) -> None:
        root_dir = make_root("cli-sources-inspect-invalid")
        seed_buffer = io.StringIO()
        missing_stderr = io.StringIO()
        invalid_stderr = io.StringIO()

        try:
            with redirect_stdout(seed_buffer):
                seed_exit_code = main(["--root-dir", str(root_dir), "sources", "seed"])

            with redirect_stderr(missing_stderr):
                missing_exit_code = main(
                    [
                        "--root-dir",
                        str(root_dir),
                        "sources",
                        "inspect",
                        "--source-id",
                        "999999",
                    ]
                )

            with redirect_stderr(invalid_stderr):
                invalid_exit_code = main(
                    [
                        "--root-dir",
                        str(root_dir),
                        "sources",
                        "inspect",
                        "--source-name",
                        "AIJobs.net",
                    ]
                )

            self.assertEqual(seed_exit_code, 0)
            self.assertEqual(missing_exit_code, 1)
            self.assertEqual(invalid_exit_code, 1)
            self.assertIn("Registered source not found", missing_stderr.getvalue())
            self.assertIn("source_name and source_type", invalid_stderr.getvalue())
            self.assertEqual(
                fetch_table_count(root_dir, "source_crawl_planning_overrides"),
                0,
            )
            self.assertEqual(fetch_table_count(root_dir, "job_openings"), 0)
            self.assertEqual(fetch_table_count(root_dir, "execution_logs"), 0)
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_cli_sources_planning_override_rejects_invalid_payload_safely(
        self,
    ) -> None:
        root_dir = make_root("cli-sources-planning-override-invalid")
        seed_buffer = io.StringIO()
        stderr_buffer = io.StringIO()
        list_buffer = io.StringIO()

        try:
            with redirect_stdout(seed_buffer):
                seed_exit_code = main(["--root-dir", str(root_dir), "sources", "seed"])

            source_id = fetch_source_id(root_dir, "AIJobs.net")

            with redirect_stderr(stderr_buffer):
                override_exit_code = main(
                    [
                        "--root-dir",
                        str(root_dir),
                        "sources",
                        "planning-override",
                        "set",
                        "--source-id",
                        str(source_id),
                        "--payload",
                        json.dumps({"crawl_priority": "urgent"}),
                    ]
                )

            with redirect_stdout(list_buffer):
                list_exit_code = main(["--root-dir", str(root_dir), "sources", "list"])

            listed_payload = json.loads(list_buffer.getvalue())
            listed_by_name = {
                source["source_name"]: source for source in listed_payload["sources"]
            }

            self.assertEqual(seed_exit_code, 0)
            self.assertEqual(override_exit_code, 1)
            self.assertEqual(list_exit_code, 0)
            self.assertIn("crawl_priority", stderr_buffer.getvalue())
            self.assertIsNone(listed_by_name["AIJobs.net"]["crawl_planning_override"])
            self.assertEqual(
                listed_by_name["AIJobs.net"]["crawl_planning"]["crawl_priority"],
                EXPECTED_AI_JOB_BOARD_CLI_CRAWL_PLANNING["AIJobs.net"][
                    "crawl_priority"
                ],
            )
            self.assertEqual(
                fetch_table_count(root_dir, "source_crawl_planning_overrides"),
                0,
            )
            self.assertEqual(fetch_table_count(root_dir, "job_openings"), 0)
            self.assertEqual(fetch_table_count(root_dir, "execution_logs"), 0)
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
