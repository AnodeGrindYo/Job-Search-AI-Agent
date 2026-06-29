from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from app.cli.command_registry import CONFIRMATION_FLAGS, enforce_command_guard, handle_commands
from app.crawlers import (
    materialize_crawl_run_intent,
    serialize_crawl_run_intent,
    serialize_crawl_task_requests,
)
from app.config import load_config, serialize_config
from app.db import bootstrap_from_config, connect_database
from app.security.artifact_hygiene import should_exclude_from_distribution
from app.security.secrets import get_user_secret_metadata, load_or_create_local_secret_key
from app.sources import (
    CrawlTargetSelection,
    CrawlRunInput,
    RegisteredSource,
    SourceCrawlPlanningOverride,
    SourceRegistryRepository,
    SourceSelection,
    build_platform_readiness_snapshot,
    inspect_source,
    prepare_crawl_run_input,
    select_crawl_targets,
    seed_curated_sources,
    serialize_crawl_run_input,
    serialize_registered_source,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fastjobcrawler",
        description="Repository bootstrap CLI for the local-first job prospecting system.",
        allow_abbrev=False,
    )
    parser.add_argument(
        "--root-dir",
        type=Path,
        default=None,
        help="Override the project root used for config and runtime paths.",
    )
    parser.add_argument(
        CONFIRMATION_FLAGS["live_action"],
        action="store_true",
        default=False,
        help="Confirm intentional execution of a high-risk live-action CLI command.",
    )
    parser.add_argument(
        CONFIRMATION_FLAGS["external_write"],
        action="store_true",
        default=False,
        help="Confirm intentional execution of a CLI command that writes to an external system.",
    )
    parser.add_argument(
        CONFIRMATION_FLAGS["migration_destructive"],
        action="store_true",
        default=False,
        help="Confirm intentional execution of a destructive migration CLI command.",
    )
    parser.add_argument(
        CONFIRMATION_FLAGS["secret_sensitive"],
        action="store_true",
        default=False,
        help="Confirm intentional execution of a secret-sensitive CLI command.",
    )
    parser.add_argument(
        CONFIRMATION_FLAGS["legacy"],
        action="store_true",
        default=False,
        help="Confirm intentional execution of a legacy/deprecated high-risk CLI command.",
    )
    subparsers = parser.add_subparsers(dest="command")

    commands_parser = subparsers.add_parser(
        "commands",
        help="List CLI commands grouped by product/admin/operator/dev/legacy role.",
    )
    commands_parser.add_argument(
        "--product",
        action="store_true",
        default=False,
        help="Only show product-visible user commands.",
    )
    commands_parser.set_defaults(handler=handle_commands)

    serve_parser = subparsers.add_parser(
        "serve",
        help="Run the FastAPI server for the local web API.",
    )
    serve_parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="Host interface to bind the server to.",
    )
    serve_parser.add_argument(
        "--port",
        type=int,
        default=8420,
        help="Port to bind the server to.",
    )
    from app.cli.serve import handle_serve
    serve_parser.set_defaults(handler=handle_serve)

    # Applications CLI
    applications_parser = subparsers.add_parser(
        "applications",
        help="Application tracking commands.",
    )
    applications_subparsers = applications_parser.add_subparsers(dest="applications_command")


    # applications upsert
    applications_upsert = applications_subparsers.add_parser(
        "upsert",
        help="Create or update an application record tied to an opening or company.",
    )
    applications_upsert.add_argument("--opening-id", type=int, default=None, help="Opening id to apply to.")
    applications_upsert.add_argument("--company-id", type=int, default=None, help="Company id for speculative application.")
    applications_upsert.add_argument("--status", default=None, help="Application status.")
    applications_upsert.add_argument("--application-date", default=None, help="Application date (YYYY-MM-DD).")
    applications_upsert.add_argument("--channel", default=None, help="Application channel.")
    applications_upsert.add_argument("--notes", default=None, help="Notes.")
    from app.cli.applications.upsert import handle_applications_upsert
    applications_upsert.set_defaults(handler=handle_applications_upsert)

    # applications list
    applications_list = applications_subparsers.add_parser(
        "list",
        help="List applications as JSON, deterministic order, with filters.",
    )
    applications_list.add_argument("--status", default=None, help="Filter by application status")
    applications_list.add_argument("--company-id", default=None, type=int, help="Filter by company id")
    applications_list.add_argument("--opening-id", default=None, type=int, help="Filter by job opening id")
    applications_list.add_argument("--limit", default=None, type=int, help="Limit number of results")
    from app.cli.applications.list import list_applications
    applications_list.set_defaults(handler=list_applications)

    # applications inspect
    applications_inspect = applications_subparsers.add_parser(
        "inspect",
        help="Inspect a single application by id, output JSON.",
    )
    applications_inspect.add_argument("--application-id", required=True, type=int, help="Application id to inspect")
    from app.cli.applications.inspect import inspect_application
    applications_inspect.set_defaults(handler=inspect_application)

    # applications update
    applications_update = applications_subparsers.add_parser(
        "update",
        help="Update an application by id, partial update, output JSON.",
    )
    applications_update.add_argument("--application-id", required=True, type=int, help="Application id to update")
    applications_update.add_argument("--status", default=None, help="New status")
    applications_update.add_argument("--application-date", default=None, help="New application date (YYYY-MM-DD)")
    applications_update.add_argument("--channel", default=None, help="New channel")
    applications_update.add_argument("--notes", default=None, help="New notes")
    from app.cli.applications.update import update_application
    applications_update.set_defaults(handler=update_application)

    # applications export
    applications_export = applications_subparsers.add_parser(
        "export",
        help="Export applications to CSV or JSON.",
    )
    applications_export.add_argument("--format", required=True, help="Output format: csv or json.")
    applications_export.add_argument("--output", required=True, help="Target file path.")
    applications_export.add_argument("--status", default=None, help="Filter by application status.")
    applications_export.add_argument("--company-id", type=int, default=None, help="Filter by company id.")
    applications_export.add_argument("--opening-id", type=int, default=None, help="Filter by opening id.")
    applications_export.add_argument("--limit", type=int, default=None, help="Limit number of exported records.")
    from app.cli.applications.export import handle_applications_export
    applications_export.set_defaults(handler=handle_applications_export)

    # applications export-sheets
    applications_export_sheets = applications_subparsers.add_parser(
        "export-sheets",
        help="Export applications to a Google Sheets worksheet.",
    )
    applications_export_sheets.add_argument("--spreadsheet-id", required=True, help="Google Sheets spreadsheet id.")
    applications_export_sheets.add_argument("--worksheet-name", default=None, help="Worksheet name (default: Applications).")
    applications_export_sheets.add_argument("--status", default=None, help="Filter by application status.")
    applications_export_sheets.add_argument("--company-id", type=int, default=None, help="Filter by company id.")
    applications_export_sheets.add_argument("--opening-id", type=int, default=None, help="Filter by opening id.")
    applications_export_sheets.add_argument("--limit", type=int, default=None, help="Limit number of exported records.")
    from app.cli.applications.export_sheets import handle_applications_export_sheets
    applications_export_sheets.set_defaults(handler=handle_applications_export_sheets)

    # applications sync-sheet
    applications_sync_sheet = applications_subparsers.add_parser(
        "sync-sheet",
        help="Synchronize applications to a Google Sheets worksheet (full refresh).",
    )
    applications_sync_sheet.add_argument("--spreadsheet-id", required=True, help="Google Sheets spreadsheet id.")
    applications_sync_sheet.add_argument("--worksheet-name", default=None, help="Worksheet name (default: Applications).")
    applications_sync_sheet.add_argument("--status", default=None, help="Filter by application status.")
    applications_sync_sheet.add_argument("--company-id", type=int, default=None, help="Filter by company id.")
    applications_sync_sheet.add_argument("--opening-id", type=int, default=None, help="Filter by opening id.")
    applications_sync_sheet.add_argument("--limit", type=int, default=None, help="Limit number of synced records.")
    from app.cli.applications.sync_sheet import handle_applications_sync_sheet
    applications_sync_sheet.set_defaults(handler=handle_applications_sync_sheet)

    applications_create_from_opening = applications_subparsers.add_parser(
        "create-from-opening",
        help="Create an application from an existing opening (idempotent).",
    )
    applications_create_from_opening.add_argument("--opening-id", type=int, required=True, help="Opening id to create an application from.")
    applications_create_from_opening.add_argument("--status", required=True, help="Application status (draft, sent, interview, etc.).")
    applications_create_from_opening.add_argument("--notes", default=None, help="Optional notes.")
    applications_create_from_opening.add_argument("--channel", default=None, help="Optional application channel.")
    applications_create_from_opening.add_argument("--application-date", default=None, help="Optional application date (ISO format).")
    from app.cli.applications.create_from_opening import handle_applications_create_from_opening
    applications_create_from_opening.set_defaults(handler=handle_applications_create_from_opening)

    applications_create_from_company = applications_subparsers.add_parser(
        "create-from-company",
        help="Create a spontaneous application from an existing company (idempotent).",
    )
    applications_create_from_company.add_argument("--company-id", type=int, required=True, help="Company id to create an application from.")
    applications_create_from_company.add_argument("--status", required=True, help="Application status (draft, sent, interview, etc.).")
    applications_create_from_company.add_argument("--notes", default=None, help="Optional notes.")
    applications_create_from_company.add_argument("--channel", default=None, help="Optional application channel.")
    applications_create_from_company.add_argument("--application-date", default=None, help="Optional application date (ISO format).")
    from app.cli.applications.create_from_company import handle_applications_create_from_company
    applications_create_from_company.set_defaults(handler=handle_applications_create_from_company)

    # applications mark-status-and-sync
    applications_mark_status_and_sync = applications_subparsers.add_parser(
        "mark-status-and-sync",
        help="Update application status and sync to Google Sheets in one step.",
    )
    applications_mark_status_and_sync.add_argument("--application-id", required=True, type=int, help="Application id to update.")
    applications_mark_status_and_sync.add_argument("--status", required=True, help="New application status.")
    applications_mark_status_and_sync.add_argument("--spreadsheet-id", required=True, help="Google Sheets spreadsheet id.")
    applications_mark_status_and_sync.add_argument("--worksheet-name", default=None, help="Worksheet name (default: Applications).")
    applications_mark_status_and_sync.add_argument("--notes", default=None, help="Optional notes to attach.")
    applications_mark_status_and_sync.add_argument("--channel", default=None, help="Optional application channel.")
    from app.cli.applications.mark_status_and_sync import handle_applications_mark_status_and_sync
    applications_mark_status_and_sync.set_defaults(handler=handle_applications_mark_status_and_sync)

    # applications shortlist-export
    applications_shortlist_export = applications_subparsers.add_parser(
        "shortlist-export",
        help="Export an actionable shortlist of applications to CSV or JSON.",
    )
    applications_shortlist_export.add_argument("--format", required=True, help="Output format: csv or json.")
    applications_shortlist_export.add_argument("--output", required=True, help="Target file path.")
    applications_shortlist_export.add_argument("--status", action="append", default=None, help="Filter by status (repeatable). Defaults to actionable statuses.")
    applications_shortlist_export.add_argument("--company-id", type=int, default=None, help="Filter by company id.")
    applications_shortlist_export.add_argument("--opening-id", type=int, default=None, help="Filter by opening id.")
    applications_shortlist_export.add_argument("--channel", default=None, help="Filter by application channel.")
    applications_shortlist_export.add_argument("--limit", type=int, default=None, help="Limit number of exported records.")
    applications_shortlist_export.add_argument("--include-notes", default="yes", help="Include notes column: yes or no (default: yes).")
    from app.cli.applications.shortlist_export import handle_applications_shortlist_export
    applications_shortlist_export.set_defaults(handler=handle_applications_shortlist_export)

    config_parser = subparsers.add_parser("config", help="Inspect resolved configuration.")
    config_subparsers = config_parser.add_subparsers(dest="config_command")
    config_show = config_subparsers.add_parser("show", help="Print the resolved configuration.")
    config_show.set_defaults(handler=handle_config_show)
    config_doctor = config_subparsers.add_parser(
        "doctor",
        help="Check local secret/configuration hygiene.",
    )
    config_doctor.set_defaults(handler=handle_config_doctor)

    cost_audit_parser = subparsers.add_parser(
        "cost-audit",
        help="Run synthetic LLM cost audit scenarios.",
    )
    cost_audit_subparsers = cost_audit_parser.add_subparsers(dest="cost_audit_command")
    cost_audit_run = cost_audit_subparsers.add_parser(
        "run",
        help="Execute the scenario-file LLM cost audit harness.",
    )
    cost_audit_run.add_argument(
        "--scenario-file",
        default="docs/audit_scenario/fastjob_llm_cost_audit_scenarios.json",
        help="Scenario JSON file to execute.",
    )
    cost_audit_run.add_argument(
        "--output-dir",
        default=".tmp/cost-audit",
        help="Directory for JSONL, CSV and report artifacts.",
    )
    cost_audit_run.add_argument(
        "--mode",
        choices=("fake", "real"),
        default="fake",
        help="fake estimates tokens without LLM calls; real calls the configured model.",
    )
    cost_audit_run.add_argument("--model", default="qwen3:8b", help="Model name for audit calls.")
    cost_audit_run.add_argument(
        "--cost-profile-id",
        default=None,
        help="Optional verified cost profile id from app.usage.pricing.",
    )
    from app.cli.cost_audit import handle_cost_audit_run
    cost_audit_run.set_defaults(handler=handle_cost_audit_run)

    db_parser = subparsers.add_parser("db", help="Database maintenance commands.")
    db_subparsers = db_parser.add_subparsers(dest="db_command")
    db_init = db_subparsers.add_parser("init", help="Create the local SQLite database if needed.")
    db_init.set_defaults(handler=handle_db_init)

    crawl_parser = subparsers.add_parser(
        "crawl",
        help="Crawl runner commands (metadata-only and real execution).",
    )
    crawl_subparsers = crawl_parser.add_subparsers(dest="crawl_command")

    # Real execution entrypoint
    crawl_execute_crawl4ai = crawl_subparsers.add_parser(
        "execute-crawl4ai",
        help="Execute a real Crawl4AI-backed crawl and persist job openings.",
    )
    add_crawl_target_selection_arguments(crawl_execute_crawl4ai)
    crawl_execute_crawl4ai.add_argument(
        "--generated-at",
        default=None,
        help="Optional explicit run generation timestamp for deterministic exports.",
    )
    from app.cli.execute_crawl4ai import handle_crawl_execute_crawl4ai
    crawl_execute_crawl4ai.set_defaults(handler=handle_crawl_execute_crawl4ai)

    # Multi-source crawl run entrypoint
    crawl_run_parser = crawl_subparsers.add_parser(
        "run",
        help="Execute multi-source crawl and persist job openings.",
    )
    add_crawl_target_selection_arguments(crawl_run_parser)
    crawl_run_parser.add_argument(
        "--page-limit",
        type=int,
        default=None,
        help="Max pages per source for supported pagination shapes.",
    )
    crawl_run_parser.add_argument(
        "--links-per-page-limit",
        type=int,
        default=None,
        help="Max parsed listings retained per fetched page.",
    )
    from app.cli.crawl_run import handle_crawl_run
    crawl_run_parser.set_defaults(handler=handle_crawl_run)

    crawl_run_stub = crawl_subparsers.add_parser(
        "run-stub",
        help="Materialize a local-only crawl runner stub from selected sources.",
    )
    add_crawl_target_selection_arguments(crawl_run_stub)
    crawl_run_stub.add_argument(
        "--generated-at",
        default=None,
        help="Optional explicit run generation timestamp for deterministic stub exports.",
    )
    crawl_run_stub.set_defaults(handler=handle_crawl_run_stub)

    crawl_task_requests = crawl_subparsers.add_parser(
        "task-requests",
        help="Derive deterministic metadata-only per-source crawl task requests.",
    )
    add_crawl_target_selection_arguments(crawl_task_requests)
    crawl_task_requests.add_argument(
        "--generated-at",
        default=None,
        help="Optional explicit run generation timestamp for deterministic task exports.",
    )
    crawl_task_requests.set_defaults(handler=handle_crawl_task_requests)

    crawl_dispatch_stub = crawl_subparsers.add_parser(
        "dispatch-stub",
        help="Produce explicit per-task dispatch decisions for crawl task requests (metadata-only).",
    )
    add_crawl_target_selection_arguments(crawl_dispatch_stub)
    crawl_dispatch_stub.add_argument(
        "--generated-at",
        default=None,
        help="Optional explicit run generation timestamp for deterministic dispatch exports.",
    )
    crawl_dispatch_stub.set_defaults(handler=handle_crawl_dispatch_stub)

    sources_parser = subparsers.add_parser("sources", help="Source registry commands.")
    sources_subparsers = sources_parser.add_subparsers(dest="sources_command")

    sources_seed = sources_subparsers.add_parser(
        "seed",
        help="Register the curated local source definitions.",
    )
    sources_seed.set_defaults(handler=handle_sources_seed)

    sources_list = sources_subparsers.add_parser(
        "list",
        help="List registered sources from the local source registry.",
    )
    sources_list.add_argument(
        "--source-type",
        default=None,
        help="Filter registered sources by source type.",
    )
    sources_list.add_argument(
        "--status",
        default=None,
        help="Filter registered sources by source status.",
    )
    sources_list.add_argument(
        "--access-mode",
        default=None,
        help="Filter registered sources by source access mode.",
    )
    sources_list.add_argument(
        "--brief",
        action="store_true",
        default=False,
        help="Print one line per source: id, name, url. No JSON.",
    )
    sources_list.add_argument(
        "--sites",
        action="store_true",
        default=False,
        help="Print unique site names with URL count per site.",
    )
    sources_list.set_defaults(handler=handle_sources_list)

    sources_select = sources_subparsers.add_parser(
        "select",
        help="Dry-run crawl-target selection from registered sources and planning metadata.",
    )
    add_crawl_target_selection_arguments(sources_select)
    sources_select.set_defaults(handler=handle_sources_select)

    sources_prepare_run = sources_subparsers.add_parser(
        "prepare-run",
        help="Prepare an explicit metadata-only crawl-run payload from selected sources.",
    )
    add_crawl_target_selection_arguments(sources_prepare_run)
    sources_prepare_run.add_argument(
        "--generated-at",
        default=None,
        help="Optional explicit run generation timestamp for deterministic exports.",
    )
    sources_prepare_run.set_defaults(handler=handle_sources_prepare_run)

    sources_inspect = sources_subparsers.add_parser(
        "inspect",
        help="Inspect one registered source and its resolved crawl-planning metadata.",
    )
    sources_inspect_lookup_group = sources_inspect.add_mutually_exclusive_group(
        required=True
    )
    sources_inspect_lookup_group.add_argument(
        "--source-id",
        type=int,
        help="Registered source identifier from `sources list`.",
    )
    sources_inspect_lookup_group.add_argument(
        "--source-name",
        default=None,
        help="Registered source name for lookup-key inspection.",
    )
    sources_inspect.add_argument(
        "--source-type",
        default=None,
        help="Registered source type required with `--source-name`.",
    )
    sources_inspect.add_argument(
        "--root-url",
        default=None,
        help="Optional root URL for lookup-key inspection when needed.",
    )
    sources_inspect.set_defaults(handler=handle_sources_inspect)

    sources_readiness = sources_subparsers.add_parser(
        "readiness",
        help="Show read-only parser support and platform readiness signals.",
    )
    sources_readiness.add_argument(
        "--source-type",
        default=None,
        help="Filter readiness profiles by source type.",
    )
    sources_readiness.add_argument(
        "--status",
        default=None,
        help="Filter readiness profiles by source status.",
    )
    sources_readiness.add_argument(
        "--access-mode",
        default=None,
        help="Filter readiness profiles by source access mode.",
    )
    sources_readiness.add_argument(
        "--summary-only",
        action="store_true",
        default=False,
        help="Only print aggregate readiness counts, without per-source profiles.",
    )
    sources_readiness.set_defaults(handler=handle_sources_readiness)

    sources_planning_override = sources_subparsers.add_parser(
        "planning-override",
        help="Set or clear local crawl-planning overrides for a registered source.",
    )
    sources_planning_override_subparsers = sources_planning_override.add_subparsers(
        dest="sources_planning_override_command"
    )

    sources_planning_override_set = sources_planning_override_subparsers.add_parser(
        "set",
        help="Set a local crawl-planning override for a registered source.",
    )
    sources_planning_override_set.add_argument(
        "--source-id",
        type=int,
        required=True,
        help="Registered source identifier from `sources list`.",
    )
    sources_planning_override_set.add_argument(
        "--payload",
        required=True,
        help="JSON object containing one or more crawl-planning override fields.",
    )
    sources_planning_override_set.set_defaults(
        handler=handle_sources_planning_override_set
    )

    sources_planning_override_clear = sources_planning_override_subparsers.add_parser(
        "clear",
        help="Clear the local crawl-planning override for a registered source.",
    )
    sources_planning_override_clear.add_argument(
        "--source-id",
        type=int,
        required=True,
        help="Registered source identifier from `sources list`.",
    )
    sources_planning_override_clear.set_defaults(
        handler=handle_sources_planning_override_clear
    )

    # Source candidate discovery commands
    sources_discover_candidates = sources_subparsers.add_parser(
        "discover-candidates",
        help="Run bounded discovery from configured seeds and persist candidates.",
    )
    sources_discover_candidates.set_defaults(handler=handle_sources_discover_candidates)

    sources_list_candidates = sources_subparsers.add_parser(
        "list-candidates",
        help="List source discovery candidates as deterministic JSON.",
    )
    sources_list_candidates.add_argument(
        "--source-type-candidate",
        default=None,
        help="Filter by candidate source type.",
    )
    sources_list_candidates.add_argument(
        "--promotable-only",
        action="store_true",
        default=False,
        help="Show only promotable candidates.",
    )
    sources_list_candidates.add_argument(
        "--domain",
        default=None,
        help="Filter by domain.",
    )
    sources_list_candidates.add_argument(
        "--min-confidence",
        type=float,
        default=None,
        help="Minimum confidence score threshold.",
    )
    sources_list_candidates.add_argument(
        "--review-status",
        default=None,
        help="Filter by review status: pending, accepted, rejected.",
    )
    sources_list_candidates.add_argument(
        "--discovery-session-id",
        default=None,
        help="Filter by discovery session identifier.",
    )
    sources_list_candidates.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Limit number of results.",
    )
    sources_list_candidates.set_defaults(handler=handle_sources_list_candidates)

    sources_inspect_candidate = sources_subparsers.add_parser(
        "inspect-candidate",
        help="Inspect a single source discovery candidate by id.",
    )
    sources_inspect_candidate.add_argument(
        "--candidate-id",
        type=int,
        required=True,
        help="Source candidate id to inspect.",
    )
    sources_inspect_candidate.set_defaults(handler=handle_sources_inspect_candidate)

    sources_promote_candidate = sources_subparsers.add_parser(
        "promote-candidate",
        help="Promote a source candidate into the real source registry.",
    )
    sources_promote_candidate.add_argument(
        "--candidate-id",
        type=int,
        required=True,
        help="Source candidate id to promote.",
    )
    sources_promote_candidate.set_defaults(handler=handle_sources_promote_candidate)

    sources_promote_candidates = sources_subparsers.add_parser(
        "promote-candidates",
        help="Bulk promote eligible source candidates into the real source registry.",
    )
    sources_promote_candidates.add_argument(
        "--promotable-only",
        action="store_true",
        default=True,
        help="Only promote candidates flagged as promotable (default: true).",
    )
    sources_promote_candidates.add_argument(
        "--min-confidence",
        type=float,
        default=None,
        help="Minimum confidence score threshold.",
    )
    sources_promote_candidates.add_argument(
        "--min-llm-score",
        type=float,
        default=None,
        help="Minimum LLM score threshold (only candidates with llm_score >= value).",
    )
    sources_promote_candidates.add_argument(
        "--source-type-candidate",
        default=None,
        help="Filter by candidate source type.",
    )
    sources_promote_candidates.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Maximum number of candidates to process.",
    )
    sources_promote_candidates.add_argument(
        "--dry-run",
        action="store_true",
        default=False,
        help="Preview promotions without committing changes.",
    )
    sources_promote_candidates.set_defaults(handler=handle_sources_promote_candidates)

    sources_catalog_summary = sources_subparsers.add_parser(
        "catalog-summary",
        help="Show a summary of the current source catalog.",
    )
    sources_catalog_summary.set_defaults(handler=handle_sources_catalog_summary)

    sources_coverage_report = sources_subparsers.add_parser(
        "coverage-report",
        help="Show source crawl coverage and lifecycle metrics.",
    )
    sources_coverage_report.add_argument(
        "--format",
        choices=("json", "table"),
        default="json",
        help="Output format.",
    )
    sources_coverage_report.set_defaults(handler=handle_sources_coverage_report)

    sources_discover_active = sources_subparsers.add_parser(
        "discover-active",
        help="Run LLM-driven active discovery: generate search queries, web-search, classify, persist.",
    )
    sources_discover_active.add_argument(
        "--limit-queries",
        type=int,
        default=None,
        help="Maximum number of search queries to generate and execute.",
    )
    sources_discover_active.add_argument(
        "--min-relevance",
        type=float,
        default=0.0,
        help="Minimum LLM relevance score to persist a candidate (0.0–1.0).",
    )
    sources_discover_active.add_argument(
        "--delay",
        type=float,
        default=2.0,
        help="Delay in seconds between web search requests.",
    )
    sources_discover_active.add_argument(
        "--dry-run",
        action="store_true",
        default=False,
        help="Run discovery without persisting candidates.",
    )
    sources_discover_active.add_argument(
        "--verbose", "-v",
        action="store_true",
        default=False,
        help="Print step-by-step progress to stderr.",
    )
    sources_discover_active.set_defaults(handler=handle_sources_discover_active)

    sources_harvest_discovery = sources_subparsers.add_parser(
        "harvest-discovery",
        help="Harvest new source candidates from registered sources and seed URLs.",
    )
    sources_harvest_discovery.add_argument(
        "--seed-url",
        action="append",
        default=None,
        dest="seed_urls",
        help="Explicit seed URL to harvest (repeatable).",
    )
    sources_harvest_discovery.add_argument(
        "--source-id",
        action="append",
        type=int,
        default=None,
        dest="source_ids",
        help="Registered source id to use as seed (repeatable).",
    )
    sources_harvest_discovery.add_argument(
        "--source-name",
        action="append",
        default=None,
        dest="source_names",
        help="Registered source name to use as seed (repeatable).",
    )
    sources_harvest_discovery.add_argument(
        "--limit-sources",
        type=int,
        default=None,
        help="Maximum number of registry sources to use as seeds.",
    )
    sources_harvest_discovery.add_argument(
        "--limit-pages",
        type=int,
        default=None,
        help="Maximum total pages to fetch.",
    )
    sources_harvest_discovery.add_argument(
        "--limit-links-per-page",
        type=int,
        default=None,
        help="Maximum links to extract per page.",
    )
    sources_harvest_discovery.add_argument(
        "--min-confidence",
        type=float,
        default=0.0,
        help="Skip candidates below this confidence threshold.",
    )
    sources_harvest_discovery.add_argument(
        "--include-external-domains",
        action="store_true",
        default=True,
        help="Include links to external domains (default: true).",
    )
    sources_harvest_discovery.add_argument(
        "--no-external-domains",
        action="store_true",
        default=False,
        help="Restrict to same-domain links only.",
    )
    sources_harvest_discovery.add_argument(
        "--dry-run",
        action="store_true",
        default=False,
        help="Discover candidates without persisting them.",
    )
    sources_harvest_discovery.add_argument(
        "--source-timeout-seconds",
        type=int,
        default=120,
        help="Per-fetch timeout in seconds before skipping a source (default: 120).",
    )
    sources_harvest_discovery.set_defaults(handler=handle_sources_harvest_discovery)

    # --- expand-registry ---
    sources_expand_registry = sources_subparsers.add_parser(
        "expand-registry",
        help="Run registry-wide source expansion: harvest discovery candidates across many registered sources.",
    )
    sources_expand_registry.add_argument(
        "--source-id",
        type=int,
        default=None,
        help="Select a single registered source by id.",
    )
    sources_expand_registry.add_argument(
        "--source-name",
        default=None,
        help="Select registered sources matching this name.",
    )
    sources_expand_registry.add_argument(
        "--source-type",
        default=None,
        help="Filter seed sources by source type.",
    )
    sources_expand_registry.add_argument(
        "--root-url",
        default=None,
        help="Filter seed sources by root URL.",
    )
    sources_expand_registry.add_argument(
        "--status",
        default=None,
        help="Filter seed sources by status.",
    )
    sources_expand_registry.add_argument(
        "--access-mode",
        default=None,
        help="Filter seed sources by access mode.",
    )
    sources_expand_registry.add_argument(
        "--crawl-priority",
        default=None,
        help="Filter seed sources by crawl priority (requires planning override).",
    )
    sources_expand_registry.add_argument(
        "--target-scope",
        default=None,
        help="Filter seed sources by target scope (requires planning override).",
    )
    sources_expand_registry.add_argument(
        "--limit-sources",
        type=int,
        default=None,
        help="Maximum number of registry sources to process.",
    )
    sources_expand_registry.add_argument(
        "--limit-pages-per-source",
        type=int,
        default=None,
        help="Maximum pages to fetch per source.",
    )
    sources_expand_registry.add_argument(
        "--limit-links-per-page",
        type=int,
        default=None,
        help="Maximum links to extract per page.",
    )
    sources_expand_registry.add_argument(
        "--min-confidence",
        type=float,
        default=0.0,
        help="Skip candidates below this confidence threshold (0.0 to 1.0).",
    )
    sources_expand_registry.add_argument(
        "--include-external-domains",
        action="store_true",
        default=True,
        help="Include links to external domains (default: true).",
    )
    sources_expand_registry.add_argument(
        "--no-external-domains",
        action="store_true",
        default=False,
        help="Restrict to same-domain links only.",
    )
    sources_expand_registry.add_argument(
        "--dry-run",
        action="store_true",
        default=False,
        help="Discover candidates without persisting them.",
    )
    sources_expand_registry.add_argument(
        "--only-job-board",
        action="store_true",
        default=False,
        help="Only include job_board and remote_board candidates.",
    )
    sources_expand_registry.add_argument(
        "--only-company-careers",
        action="store_true",
        default=False,
        help="Only include company_careers and ats_endpoint candidates.",
    )
    sources_expand_registry.add_argument(
        "--only-aggregator",
        action="store_true",
        default=False,
        help="Only include aggregator candidates.",
    )
    sources_expand_registry.add_argument(
        "--skip-existing-root-urls",
        action="store_true",
        default=False,
        help="Skip candidates whose normalized root_url already exists in sources_registry.",
    )
    from app.cli.sources_expand_registry import handle_sources_expand_registry
    sources_expand_registry.set_defaults(handler=handle_sources_expand_registry)

    # Openings CLI
    openings_parser = subparsers.add_parser(
        "openings",
        help="Inspect persisted job openings with normalization and scoring.",
    )
    openings_subparsers = openings_parser.add_subparsers(dest="openings_command")


    openings_list = openings_subparsers.add_parser(
        "list",
        help="List persisted job openings, optionally filtered and sorted by score.",
    )
    openings_list.add_argument("--company", type=int, default=None, help="Filter by company_id.")
    openings_list.add_argument("--source-id", type=int, default=None, help="Filter by source_id.")
    openings_list.add_argument("--source-name", default=None, help="Filter by source name.")
    openings_list.add_argument("--normalized-title", default=None, help="Filter by normalized title.")
    openings_list.add_argument("--remote-type", default=None, help="Filter by remote type.")
    openings_list.add_argument("--location", default=None, help="Filter by normalized location.")
    openings_list.add_argument("--min-score", default=None, help="Only show openings with relevance_score >= this value (0.0 to 1.0).")
    openings_list.add_argument("--status", default=None, help="Filter by status.")
    openings_list.add_argument("--limit", type=int, default=50, help="Maximum number of openings to return (default: 50).")
    openings_list.add_argument("--order", choices=["score_desc", "score_asc", "recent"], default="score_desc", help="Sort order: score_desc (default), score_asc, or recent.")
    from app.cli.openings import handle_openings_list, handle_openings_inspect
    openings_list.set_defaults(handler=handle_openings_list)

    openings_inspect = openings_subparsers.add_parser(
        "inspect",
        help="Inspect a single persisted job opening by id and return a machine-readable JSON object.",
    )
    openings_inspect.add_argument("--opening-id", required=True, help="Job opening id to inspect.")
    openings_inspect.set_defaults(handler=handle_openings_inspect)

    # openings export
    openings_export = openings_subparsers.add_parser(
        "export",
        help="Export filtered job openings to a CSV or JSON file.",
    )
    openings_export.add_argument("--format", required=True, choices=["csv", "json"], help="Output format: csv or json.")
    openings_export.add_argument("--output", required=True, help="Target file path for export.")
    openings_export.add_argument("--company", type=int, default=None, help="Filter by company_id.")
    openings_export.add_argument("--source-name", default=None, help="Filter by source name.")
    openings_export.add_argument("--remote-type", default=None, help="Filter by remote type.")
    openings_export.add_argument("--min-score", type=float, default=None, help="Only export openings with relevance_score >= this value.")
    openings_export.add_argument("--limit", type=int, default=None, help="Maximum number of openings to export.")
    from app.cli.openings_export import handle_openings_export
    openings_export.set_defaults(handler=handle_openings_export)

    # openings export-sheets
    openings_export_sheets = openings_subparsers.add_parser(
        "export-sheets",
        help="Export filtered job openings to a Google Sheets worksheet.",
    )
    openings_export_sheets.add_argument("--spreadsheet-id", required=True, help="Google Sheets spreadsheet id.")
    openings_export_sheets.add_argument("--worksheet-name", default=None, help="Worksheet name (default: Openings).")
    openings_export_sheets.add_argument("--company", type=int, default=None, help="Filter by company_id.")
    openings_export_sheets.add_argument("--source-name", default=None, help="Filter by source name.")
    openings_export_sheets.add_argument("--remote-type", default=None, help="Filter by remote type.")
    openings_export_sheets.add_argument("--min-score", type=float, default=None, help="Only export openings with relevance_score >= this value.")
    openings_export_sheets.add_argument("--limit", type=int, default=None, help="Maximum number of openings to export.")
    from app.cli.openings_export_sheets import handle_openings_export_sheets
    openings_export_sheets.set_defaults(handler=handle_openings_export_sheets)

    # openings sync-sheet
    openings_sync_sheet = openings_subparsers.add_parser(
        "sync-sheet",
        help="Synchronize job openings to a Google Sheets worksheet (full refresh).",
    )
    openings_sync_sheet.add_argument("--spreadsheet-id", required=True, help="Google Sheets spreadsheet id.")
    openings_sync_sheet.add_argument("--worksheet-name", default=None, help="Worksheet name (default: Openings).")
    openings_sync_sheet.add_argument("--company", type=int, default=None, help="Filter by company_id.")
    openings_sync_sheet.add_argument("--source-name", default=None, help="Filter by source name.")
    openings_sync_sheet.add_argument("--remote-type", default=None, help="Filter by remote type.")
    openings_sync_sheet.add_argument("--min-score", type=float, default=None, help="Only sync openings with relevance_score >= this value.")
    openings_sync_sheet.add_argument("--limit", type=int, default=None, help="Maximum number of openings to sync.")
    from app.cli.openings_sync_sheet import handle_openings_sync_sheet
    openings_sync_sheet.set_defaults(handler=handle_openings_sync_sheet)

    # Companies CLI
    companies_parser = subparsers.add_parser(
        "companies",
        help="Company management commands.",
    )
    companies_subparsers = companies_parser.add_subparsers(dest="companies_command")

    # companies list
    companies_list = companies_subparsers.add_parser(
        "list",
        help="List companies as JSON, deterministic order, with filters.",
    )
    companies_list.add_argument("--canonical-name", default=None, help="Filter by canonical name")
    companies_list.add_argument("--limit", default=None, type=int, help="Limit number of results")
    from app.cli.companies.list import handle_companies_list
    companies_list.set_defaults(handler=handle_companies_list)

    # companies inspect
    companies_inspect = companies_subparsers.add_parser(
        "inspect",
        help="Inspect a single company by id, output JSON.",
    )
    companies_inspect.add_argument("--company-id", required=True, type=int, help="Company id to inspect")
    from app.cli.companies.inspect import handle_companies_inspect
    companies_inspect.set_defaults(handler=handle_companies_inspect)

    # companies update
    companies_update = companies_subparsers.add_parser(
        "update",
        help="Update a company by id, partial update, output JSON.",
    )
    companies_update.add_argument("--company-id", required=True, type=int, help="Company id to update")
    from app.db.persistence.companies import COMPANY_COLUMNS
    for col in COMPANY_COLUMNS:
        if col == "id":
            continue
        companies_update.add_argument(f"--{col.replace('_', '-')}", default=None, help=f"Update field: {col}")
    from app.cli.companies.update import handle_companies_update
    companies_update.set_defaults(handler=handle_companies_update)

    # companies upsert
    companies_upsert = companies_subparsers.add_parser(
        "upsert",
        help="Create or update a company by canonical name, output JSON.",
    )
    companies_upsert.add_argument("--name", required=True, help="Company display name")
    companies_upsert.add_argument("--canonical-name", required=True, help="Stable business key for upsert")
    companies_upsert.add_argument("--domain", default=None, help="Company domain")
    companies_upsert.add_argument("--headquarters-city", default=None, help="Headquarters city")
    companies_upsert.add_argument("--has-toulouse-presence", default=None, help="Boolean: true/false/1/0/yes/no")
    companies_upsert.add_argument("--careers-url", default=None, help="Careers page URL")
    companies_upsert.add_argument("--notes", default=None, help="Notes")
    companies_upsert.add_argument("--company-type", default=None, help="Company type")
    companies_upsert.add_argument("--sector", default=None, help="Sector")
    companies_upsert.add_argument("--size-band", default=None, help="Size band")
    from app.cli.companies.upsert import handle_companies_upsert
    companies_upsert.set_defaults(handler=handle_companies_upsert)

    # companies import-csv
    companies_import_csv = companies_subparsers.add_parser(
        "import-csv",
        help="Bulk-import companies from a CSV file and register career sources.",
    )
    companies_import_csv.add_argument("--csv-file", required=True, help="Path to the CSV file to import.")
    companies_import_csv.add_argument("--name-column", default="Entreprise", help="CSV column for company name (default: Entreprise).")
    companies_import_csv.add_argument("--city-column", default="Commune (à préciser)", help="CSV column for city.")
    companies_import_csv.add_argument("--type-column", default="Type", help="CSV column for company type.")
    companies_import_csv.add_argument("--url-column", default="Lien candidature / carrière", help="CSV column for careers URL.")
    companies_import_csv.add_argument("--default-city", default=None, help="Default city when CSV column is empty (leave blank to import with no assumed city).")
    companies_import_csv.add_argument("--default-type", default="ESN", help="Default company type.")
    companies_import_csv.add_argument("--skip-sources", action="store_true", default=False, help="Skip creating source_registry entries.")
    from app.cli.companies.import_csv import handle_companies_import_csv
    companies_import_csv.set_defaults(handler=handle_companies_import_csv)

    # companies sync-from-openings
    companies_sync_from_openings = companies_subparsers.add_parser(
        "sync-from-openings",
        help="Backfill company records from existing job openings.",
    )
    from app.cli.companies.sync_from_openings import handle_companies_sync_from_openings
    companies_sync_from_openings.set_defaults(handler=handle_companies_sync_from_openings)

    # companies build-intelligence
    companies_build_intelligence = companies_subparsers.add_parser(
        "build-intelligence",
        help="Compute and persist structured company intelligence from local evidence.",
    )
    companies_build_intelligence.add_argument("--company-id", type=int, default=None, help="Build for a single company by id.")
    companies_build_intelligence.add_argument("--canonical-name", default=None, help="Build for a single company by canonical name.")
    companies_build_intelligence.add_argument("--only-missing", action="store_true", default=False, help="Skip companies that already have intelligence.")
    companies_build_intelligence.add_argument("--limit", type=int, default=None, help="Limit number of companies to process.")
    from app.cli.companies.build_intelligence import handle_companies_build_intelligence
    companies_build_intelligence.set_defaults(handler=handle_companies_build_intelligence)

    # companies harvest-intelligence
    companies_harvest_intelligence = companies_subparsers.add_parser(
        "harvest-intelligence",
        help="Harvest company evidence from known URLs (domain, careers, openings).",
    )
    companies_harvest_intelligence.add_argument("--company-id", type=int, default=None, help="Harvest for a single company by id.")
    companies_harvest_intelligence.add_argument("--canonical-name", default=None, help="Harvest for a single company by canonical name.")
    companies_harvest_intelligence.add_argument("--only-missing", action="store_true", default=False, help="Skip companies already harvested.")
    companies_harvest_intelligence.add_argument("--limit", type=int, default=None, help="Limit number of companies to process.")
    companies_harvest_intelligence.add_argument("--max-pages-per-company", type=int, default=10, help="Max pages to fetch per company (default: 10).")
    companies_harvest_intelligence.add_argument("--include-opening-urls", action="store_true", default=False, help="Include URLs from linked job openings.")
    companies_harvest_intelligence.add_argument("--include-source-urls", action="store_true", default=False, help="Include root URLs from linked sources.")
    companies_harvest_intelligence.add_argument("--dry-run", action="store_true", default=False, help="Skip persistence, only report findings.")
    from app.cli.companies.harvest_intelligence import handle_companies_harvest_intelligence
    companies_harvest_intelligence.set_defaults(handler=handle_companies_harvest_intelligence)

    # companies sync-sheet
    companies_sync_sheet = companies_subparsers.add_parser(
        "sync-sheet",
        help="Synchronize companies to a Google Sheets worksheet.",
    )
    companies_sync_sheet.add_argument("--spreadsheet-id", required=True, help="Google Sheets spreadsheet id.")
    companies_sync_sheet.add_argument("--worksheet-name", default=None, help="Worksheet name (default: companies).")
    companies_sync_sheet.add_argument("--company-type", default=None, help="Filter by company type.")
    companies_sync_sheet.add_argument("--has-toulouse-presence", default=None, help="Filter by Toulouse presence: yes or no.")
    companies_sync_sheet.add_argument("--limit", type=int, default=None, help="Limit number of synced records.")
    from app.cli.companies.sync_sheet import handle_companies_sync_sheet
    companies_sync_sheet.set_defaults(handler=handle_companies_sync_sheet)

    # companies shortlist-export
    companies_shortlist_export = companies_subparsers.add_parser(
        "shortlist-export",
        help="Export an actionable shortlist of companies to CSV or JSON.",
    )
    companies_shortlist_export.add_argument("--format", required=True, help="Output format: csv or json.")
    companies_shortlist_export.add_argument("--output", required=True, help="Target file path.")
    companies_shortlist_export.add_argument("--canonical-name", default=None, help="Filter by canonical name.")
    companies_shortlist_export.add_argument("--company-type", default=None, help="Filter by company type.")
    companies_shortlist_export.add_argument("--sector", default=None, help="Filter by sector.")
    companies_shortlist_export.add_argument("--headquarters-city", default=None, help="Filter by headquarters city.")
    companies_shortlist_export.add_argument("--has-toulouse-presence", default=None, help="Filter by Toulouse presence: yes or no.")
    companies_shortlist_export.add_argument("--min-fit-score", type=float, default=None, help="Minimum fit score threshold (default: 0.70).")
    companies_shortlist_export.add_argument("--min-priority-score", type=float, default=None, help="Minimum priority score threshold (default: 0.70).")
    companies_shortlist_export.add_argument("--only-without-application", default=None, help="Only include companies with no applications: yes or no (default: no).")
    companies_shortlist_export.add_argument("--only-with-openings", default=None, help="Only include companies with openings: yes or no (default: no).")
    companies_shortlist_export.add_argument("--limit", type=int, default=None, help="Limit number of exported records.")
    companies_shortlist_export.add_argument("--include-notes", default="yes", help="Include notes column: yes or no (default: yes).")
    from app.cli.companies.shortlist_export import handle_companies_shortlist_export
    companies_shortlist_export.set_defaults(handler=handle_companies_shortlist_export)

    # Workflow CLI
    workflow_parser = subparsers.add_parser(
        "workflow",
        help="Orchestration workflow commands.",
    )
    workflow_subparsers = workflow_parser.add_subparsers(dest="workflow_command")

    workflow_refresh = workflow_subparsers.add_parser(
        "refresh-to-sheets",
        help="Run crawl, then sync openings and applications to Google Sheets.",
    )
    workflow_refresh.add_argument("--spreadsheet-id", required=True, help="Google Sheets spreadsheet id.")
    workflow_refresh.add_argument("--openings-worksheet", default=None, help="Openings worksheet name (default: Openings).")
    workflow_refresh.add_argument("--applications-worksheet", default=None, help="Applications worksheet name (default: Applications).")
    # Crawl target selection arguments
    add_crawl_target_selection_arguments(workflow_refresh)
    # Openings sync filter arguments
    workflow_refresh.add_argument("--company", type=int, default=None, help="Filter openings sync by company_id.")
    workflow_refresh.add_argument("--remote-type", default=None, help="Filter openings sync by remote type.")
    workflow_refresh.add_argument("--min-score", type=float, default=None, help="Filter openings sync by minimum relevance score.")
    workflow_refresh.add_argument("--limit", type=int, default=None, help="Limit records for downstream sync steps.")
    from app.cli.workflow_refresh_to_sheets import handle_workflow_refresh_to_sheets
    workflow_refresh.set_defaults(handler=handle_workflow_refresh_to_sheets)

    workflow_company = workflow_subparsers.add_parser(
        "company-to-sheet",
        help="Create/update a company application, then sync applications (and optionally openings) to Google Sheets.",
    )
    workflow_company.add_argument("--company-id", type=int, required=True, help="Company id to create application from.")
    workflow_company.add_argument("--spreadsheet-id", required=True, help="Google Sheets spreadsheet id.")
    workflow_company.add_argument("--status", required=True, help="Application status (draft, sent, interview, etc.).")
    workflow_company.add_argument("--applications-worksheet", default=None, help="Applications worksheet name (default: Applications).")
    workflow_company.add_argument("--openings-worksheet", default=None, help="Openings worksheet name (default: Openings).")
    workflow_company.add_argument("--notes", default=None, help="Optional notes for the application.")
    workflow_company.add_argument("--channel", default=None, help="Optional application channel.")
    workflow_company.add_argument("--application-date", default=None, help="Optional application date (ISO format).")
    workflow_company.add_argument("--sync-openings", action="store_true", default=False, help="Also sync openings sheet after application sync.")
    from app.cli.workflow_company_to_sheet import handle_workflow_company_to_sheet
    workflow_company.set_defaults(handler=handle_workflow_company_to_sheet)

    workflow_opening = workflow_subparsers.add_parser(
        "opening-to-sheet",
        help="Create/update an application from an opening, then sync applications (and optionally openings) to Google Sheets.",
    )
    workflow_opening.add_argument("--opening-id", type=int, required=True, help="Opening id to create application from.")
    workflow_opening.add_argument("--spreadsheet-id", required=True, help="Google Sheets spreadsheet id.")
    workflow_opening.add_argument("--status", required=True, help="Application status (draft, sent, interview, etc.).")
    workflow_opening.add_argument("--applications-worksheet", default=None, help="Applications worksheet name (default: Applications).")
    workflow_opening.add_argument("--openings-worksheet", default=None, help="Openings worksheet name (default: Openings).")
    workflow_opening.add_argument("--notes", default=None, help="Optional notes for the application.")
    workflow_opening.add_argument("--channel", default=None, help="Optional application channel.")
    workflow_opening.add_argument("--application-date", default=None, help="Optional application date (ISO format).")
    workflow_opening.add_argument("--sync-openings", action="store_true", default=False, help="Also sync openings sheet after application sync.")
    from app.cli.workflow_opening_to_sheet import handle_workflow_opening_to_sheet
    workflow_opening.set_defaults(handler=handle_workflow_opening_to_sheet)

    workflow_proof = workflow_subparsers.add_parser(
        "build-proof-tracker",
        help="Full proof-oriented tracker pipeline: expand sources, promote candidates, harvest evidence, build intelligence, sync master tracker.",
    )
    workflow_proof.add_argument("--spreadsheet-id", required=True, help="Google Sheets spreadsheet id for master tracker sync.")
    workflow_proof.add_argument("--worksheet-name", default=None, help="Master tracker worksheet name (default: master_tracker).")
    workflow_proof.add_argument("--source-limit", type=int, default=None, help="Max sources to process in expansion step.")
    workflow_proof.add_argument("--candidate-limit", type=int, default=None, help="Max candidates to promote.")
    workflow_proof.add_argument("--company-limit", type=int, default=None, help="Max companies for evidence harvest and intelligence build.")
    workflow_proof.add_argument("--page-limit", type=int, default=None, help="Max pages per source in expansion step.")
    workflow_proof.add_argument("--links-per-page-limit", type=int, default=None, help="Max links per page in expansion step.")
    workflow_proof.add_argument("--min-confidence", type=float, default=0.0, help="Minimum confidence threshold for expansion and promotion (default: 0.0).")
    workflow_proof.add_argument("--only-missing-company-intelligence", action="store_true", default=False, help="Only build intelligence for companies missing it.")
    workflow_proof.add_argument("--only-missing-company-evidence", action="store_true", default=False, help="Only harvest evidence for companies missing it.")
    workflow_proof.add_argument("--dry-run", action="store_true", default=False, help="Preview pipeline without persisting changes.")
    workflow_proof.add_argument("--include-external-domains", action="store_true", default=True, help="Include external domains in source expansion (default).")
    workflow_proof.add_argument("--no-external-domains", dest="include_external_domains", action="store_false", help="Restrict expansion to same-domain links only.")
    from app.cli.workflow_build_proof_tracker import handle_workflow_build_proof_tracker
    workflow_proof.set_defaults(handler=handle_workflow_build_proof_tracker)

    workflow_recurring = workflow_subparsers.add_parser(
        "recurring-proof-run",
        help="Run the proof-tracker pipeline in a bounded recurring loop with durable run ledger.",
    )
    workflow_recurring.add_argument("--spreadsheet-id", required=True, help="Google Sheets spreadsheet id for master tracker sync.")
    workflow_recurring.add_argument("--worksheet-name", default=None, help="Master tracker worksheet name (default: master_tracker).")
    workflow_recurring.add_argument("--iterations", type=int, default=1, help="Number of proof-run iterations (default: 1).")
    workflow_recurring.add_argument("--interval-seconds", type=int, default=0, help="Seconds to wait between iterations (default: 0).")
    workflow_recurring.add_argument("--source-limit", type=int, default=None, help="Max sources to process in expansion step.")
    workflow_recurring.add_argument("--candidate-limit", type=int, default=None, help="Max candidates to promote.")
    workflow_recurring.add_argument("--company-limit", type=int, default=None, help="Max companies for evidence harvest and intelligence build.")
    workflow_recurring.add_argument("--page-limit", type=int, default=None, help="Max pages per source in expansion step.")
    workflow_recurring.add_argument("--links-per-page-limit", type=int, default=None, help="Max links per page in expansion step.")
    workflow_recurring.add_argument("--min-confidence", type=float, default=0.0, help="Minimum confidence threshold for expansion and promotion.")
    workflow_recurring.add_argument("--only-missing-company-intelligence", action="store_true", default=False, help="Only build intelligence for companies missing it.")
    workflow_recurring.add_argument("--only-missing-company-evidence", action="store_true", default=False, help="Only harvest evidence for companies missing it.")
    workflow_recurring.add_argument("--dry-run", action="store_true", default=False, help="Preview pipeline without persisting changes.")
    workflow_recurring.add_argument("--continue-on-error", action="store_true", default=False, help="Continue to next iteration if one fails (default: stop).")
    workflow_recurring.add_argument("--include-external-domains", action="store_true", default=True, help="Include external domains in source expansion (default).")
    workflow_recurring.add_argument("--no-external-domains", dest="include_external_domains", action="store_false", help="Restrict expansion to same-domain links only.")
    from app.cli.workflow_recurring_proof_run import handle_workflow_recurring_proof_run
    workflow_recurring.set_defaults(handler=handle_workflow_recurring_proof_run)

    workflow_list_runs = workflow_subparsers.add_parser(
        "list-runs",
        help="List workflow runs from the durable run ledger.",
    )
    workflow_list_runs.add_argument("--workflow-name", default=None, help="Filter by workflow name.")
    workflow_list_runs.add_argument("--status", default=None, help="Filter by run status (ok, error, running).")
    workflow_list_runs.add_argument("--limit", type=int, default=None, help="Limit number of returned runs.")
    from app.cli.workflow_run_ledger import handle_workflow_list_runs
    workflow_list_runs.set_defaults(handler=handle_workflow_list_runs)

    workflow_inspect_run = workflow_subparsers.add_parser(
        "inspect-run",
        help="Inspect a single workflow run by id, including step details.",
    )
    workflow_inspect_run.add_argument("--run-id", type=int, required=True, help="Workflow run id to inspect.")
    from app.cli.workflow_run_ledger import handle_workflow_inspect_run
    workflow_inspect_run.set_defaults(handler=handle_workflow_inspect_run)

    workflow_run_cont = workflow_subparsers.add_parser(
        "run-continuously",
        help="Run the proof-oriented pipeline in a continuous loop until stopped.",
    )
    workflow_run_cont.add_argument("--once", action="store_true", default=False, help="Run a single cycle then exit.")
    workflow_run_cont.add_argument("--max-cycles", type=int, default=None, help="Maximum number of cycles (default: unlimited in loop mode).")
    workflow_run_cont.add_argument("--sleep-seconds", type=int, default=300, help="Seconds to wait between cycles (default: 300).")
    workflow_run_cont.add_argument("--continue-on-error", action="store_true", default=False, help="Continue to next cycle if one fails (default: stop).")
    workflow_run_cont.add_argument("--dry-run", action="store_true", default=False, help="Preview pipeline without persisting changes.")
    workflow_run_cont.add_argument("--spreadsheet-id", default=None, help="Google Sheets spreadsheet ID for sync step (optional).")
    workflow_run_cont.add_argument("--worksheet-name", default=None, help="Master tracker worksheet name (default: master_tracker).")
    workflow_run_cont.add_argument("--max-sources-expand", type=int, default=None, help="Max sources to expand per cycle.")
    workflow_run_cont.add_argument("--max-candidate-promotions", type=int, default=None, help="Max candidate promotions per cycle.")
    workflow_run_cont.add_argument("--max-sources-crawl", type=int, default=None, help="Max sources to crawl per cycle.")
    workflow_run_cont.add_argument("--max-cv-generations", type=int, default=None, help="Max CV documents to generate per cycle.")
    workflow_run_cont.add_argument("--max-companies-harvest", type=int, default=None, help="Max companies to harvest evidence for per cycle.")
    workflow_run_cont.add_argument("--max-companies-intelligence", type=int, default=None, help="Max companies to build intelligence for per cycle.")
    workflow_run_cont.add_argument("--page-limit", type=int, default=None, help="Max pages per source in expansion step.")
    workflow_run_cont.add_argument("--links-per-page-limit", type=int, default=None, help="Max links per page in expansion step.")
    workflow_run_cont.add_argument("--min-confidence", type=float, default=0.0, help="Minimum confidence threshold (default: 0.0).")
    workflow_run_cont.add_argument("--max-motivation-letters", type=int, default=None, help="Max motivation letters to generate per cycle.")
    workflow_run_cont.add_argument("--max-letters-per-cycle", type=int, default=None, help="Max letters to generate per cycle (budget cap with cooldown skip).")
    workflow_run_cont.add_argument("--max-auto-applications", type=int, default=None, help="Max email applications to auto-send per cycle.")
    from app.cli.workflow_run_continuously import handle_workflow_run_continuously
    workflow_run_cont.set_defaults(handler=handle_workflow_run_continuously)

    workflow_stop = workflow_subparsers.add_parser(
        "stop-worker",
        help="Request the running continuous worker to stop gracefully.",
    )
    from app.cli.workflow_run_continuously import handle_workflow_stop_worker
    workflow_stop.set_defaults(handler=handle_workflow_stop_worker)

    workflow_autopilot = workflow_subparsers.add_parser(
        "autopilot",
        help="Run the full accumulation pipeline: seed discovery, source expansion, candidate promotion, crawl openings, evidence harvest, intelligence, master tracker, Sheets sync.",
    )
    workflow_autopilot.add_argument("--once", action="store_true", default=False, help="Run a single cycle then exit.")
    workflow_autopilot.add_argument("--max-cycles", type=int, default=None, help="Maximum number of cycles (default: unlimited in loop mode).")
    workflow_autopilot.add_argument("--sleep-seconds", type=int, default=300, help="Seconds to wait between cycles (default: 300).")
    workflow_autopilot.add_argument("--continue-on-error", action="store_true", default=False, help="Continue to next cycle if one fails (default: stop).")
    workflow_autopilot.add_argument("--dry-run", action="store_true", default=False, help="Preview pipeline without persisting changes.")
    workflow_autopilot.add_argument("--spreadsheet-id", default=None, help="Google Sheets spreadsheet ID for sync step (optional).")
    workflow_autopilot.add_argument("--worksheet-name", default=None, help="Master tracker worksheet name (default: master_tracker).")
    workflow_autopilot.add_argument("--max-sources-expand", type=int, default=None, help="Max sources to expand per cycle.")
    workflow_autopilot.add_argument("--max-candidate-promotions", type=int, default=None, help="Max candidate promotions per cycle.")
    workflow_autopilot.add_argument("--max-sources-crawl", type=int, default=None, help="Max sources to crawl per cycle.")
    workflow_autopilot.add_argument("--max-cv-generations", type=int, default=None, help="Max CV documents to generate per cycle.")
    workflow_autopilot.add_argument("--max-companies-harvest", type=int, default=None, help="Max companies to harvest evidence for per cycle.")
    workflow_autopilot.add_argument("--max-companies-intelligence", type=int, default=None, help="Max companies to build intelligence for per cycle.")
    workflow_autopilot.add_argument("--page-limit", type=int, default=None, help="Max pages per source in expansion step.")
    workflow_autopilot.add_argument("--links-per-page-limit", type=int, default=None, help="Max links per page in expansion step.")
    workflow_autopilot.add_argument("--min-confidence", type=float, default=0.0, help="Minimum confidence threshold (default: 0.0).")
    workflow_autopilot.add_argument("--max-motivation-letters", type=int, default=None, help="Max motivation letters to generate per cycle.")
    workflow_autopilot.add_argument("--max-letters-per-cycle", type=int, default=None, help="Max letters to generate per cycle (budget cap with cooldown skip).")
    workflow_autopilot.add_argument("--max-auto-applications", type=int, default=None, help="Max email applications to auto-send per cycle.")
    workflow_autopilot.add_argument("--verbose", "-v", action="store_true", default=False, help="Print step-by-step progress to stderr.")
    from app.cli.workflow_autopilot import handle_workflow_autopilot
    workflow_autopilot.set_defaults(handler=handle_workflow_autopilot)

    workflow_generate_letters = workflow_subparsers.add_parser(
        "generate-letters",
        help="Generate motivation letters and application emails for all pending targets. "
             "Output: var/letters/{company}/{opening}.md (letter + email per target).",
    )
    workflow_generate_letters.add_argument("--limit", type=int, default=None, help="Max number of letters to generate.")
    workflow_generate_letters.add_argument("--dry-run", action="store_true", default=False, help="Preview targets without generating.")
    workflow_generate_letters.add_argument("--model", default=None, help="Ollama model name (default: from config).")
    workflow_generate_letters.add_argument("--user-id", type=int, default=1, help="Owner user id for profile/CV/GitHub evidence.")
    from app.cli.workflow_generate_letters import handle_workflow_generate_letters
    workflow_generate_letters.set_defaults(handler=handle_workflow_generate_letters)

    workflow_convert_pdf = workflow_subparsers.add_parser(
        "convert-letters-pdf",
        help="Convert existing Markdown letters to professionally formatted PDFs. "
             "Skips files that already have a .pdf sibling.",
    )
    from app.cli.workflow_convert_letters_pdf import handle_workflow_convert_letters_pdf
    workflow_convert_pdf.set_defaults(handler=handle_workflow_convert_letters_pdf)

    workflow_stop_autopilot = workflow_subparsers.add_parser(
        "stop-autopilot",
        help="Request the running autopilot worker to stop gracefully.",
    )
    from app.cli.workflow_autopilot import handle_workflow_stop_autopilot
    workflow_stop_autopilot.set_defaults(handler=handle_workflow_stop_autopilot)

    workflow_screenshot_emails = workflow_subparsers.add_parser(
        "screenshot-emails",
        help="Generate Gmail-style email screenshots for each motivation letter. "
             "Produces PNG screenshots in var/email_screenshots/{company}/{letter}.png.",
    )
    workflow_screenshot_emails.add_argument("--csv", required=True, help="Path to the credible-export CSV with application_date column.")
    workflow_screenshot_emails.add_argument("--output-dir", default=None, dest="output_dir", help="Output directory (default: var/email_screenshots/).")
    workflow_screenshot_emails.add_argument("--sender-name", default=None, dest="sender_name", help="Sender display name (default: from user_data).")
    workflow_screenshot_emails.add_argument("--sender-email", default=None, dest="sender_email", help="Sender email address (default: from user_data).")
    workflow_screenshot_emails.add_argument("--sender-title", default=None, dest="sender_title", help="Sender job title (default: Ingénieur IA).")
    workflow_screenshot_emails.add_argument("--sender-city", default=None, dest="sender_city", help="Sender city (default: Toulouse).")
    workflow_screenshot_emails.add_argument("--cv-filename", default=None, dest="cv_filename", help="CV filename shown on attachment chip.")
    workflow_screenshot_emails.add_argument("--limit", type=int, default=None, help="Max number of screenshots to generate.")
    from app.cli.workflow_screenshot_emails import handle_workflow_screenshot_emails
    workflow_screenshot_emails.set_defaults(handler=handle_workflow_screenshot_emails)

    workflow_sendability_audit = workflow_subparsers.add_parser(
        "sendability-audit",
        help="Audit draft application sendability blockers.",
    )
    workflow_sendability_audit.add_argument("--browser-proof-batch", default=None, help="Optional browser proof batch JSON to include in combined readiness metrics.")
    workflow_sendability_audit.add_argument("--output", default=None, help="Optional JSON output file.")
    from app.cli.workflow_sendability import handle_workflow_sendability_audit
    workflow_sendability_audit.set_defaults(handler=handle_workflow_sendability_audit)

    workflow_prepare_sendability = workflow_subparsers.add_parser(
        "prepare-sendability-targets",
        help="Harvest evidence-backed targets and form templates for draft applications.",
    )
    workflow_prepare_sendability.add_argument("--limit", type=int, default=None, help="Max draft applications to scan.")
    workflow_prepare_sendability.add_argument("--dry-run", action="store_true", default=False, help="Preview without persisting targets or templates.")
    workflow_prepare_sendability.add_argument("--fetcher", choices=("urllib", "crawl4ai", "auto"), default="urllib", help="HTML fetch backend for target preparation.")
    workflow_prepare_sendability.add_argument("--output", default=None, help="Optional JSON output file.")
    from app.cli.workflow_sendability import handle_workflow_prepare_sendability_targets
    workflow_prepare_sendability.set_defaults(handler=handle_workflow_prepare_sendability_targets)

    workflow_prepare_browser_targets = workflow_subparsers.add_parser(
        "prepare-browser-proof-targets",
        help="Attach evidence-backed apply URLs as browser-agent proof targets without requiring static form templates.",
    )
    workflow_prepare_browser_targets.add_argument("--limit", type=int, default=None, help="Max draft applications to scan.")
    workflow_prepare_browser_targets.add_argument("--dry-run", action="store_true", default=False, help="Preview without creating browser targets.")
    workflow_prepare_browser_targets.add_argument("--output", default=None, help="Optional JSON output file.")
    from app.cli.workflow_sendability import handle_workflow_prepare_browser_proof_targets
    workflow_prepare_browser_targets.set_defaults(handler=handle_workflow_prepare_browser_proof_targets)

    workflow_convert_qualified = workflow_subparsers.add_parser(
        "convert-qualified-openings",
        help="Create draft applications for qualified openings without applications.",
    )
    workflow_convert_qualified.add_argument("--limit", type=int, default=None, help="Max qualified openings to convert.")
    workflow_convert_qualified.add_argument("--dry-run", action="store_true", default=False, help="Preview without creating applications.")
    workflow_convert_qualified.add_argument("--output", default=None, help="Optional JSON output file.")
    from app.cli.workflow_sendability import handle_workflow_convert_qualified_openings
    workflow_convert_qualified.set_defaults(handler=handle_workflow_convert_qualified_openings)

    workflow_harvest_direct_links = workflow_subparsers.add_parser(
        "harvest-direct-company-links",
        help="Harvest direct company/careers links from aggregator job pages.",
    )
    workflow_harvest_direct_links.add_argument("--limit", type=int, default=None, help="Max draft applications to scan.")
    workflow_harvest_direct_links.add_argument("--dry-run", action="store_true", default=False, help="Preview without updating company records.")
    workflow_harvest_direct_links.add_argument("--fetcher", choices=("urllib", "crawl4ai", "auto"), default="auto", help="HTML fetch backend for link harvesting.")
    workflow_harvest_direct_links.add_argument("--output", default=None, help="Optional JSON output file.")
    from app.cli.workflow_sendability import handle_workflow_harvest_direct_company_links
    workflow_harvest_direct_links.set_defaults(handler=handle_workflow_harvest_direct_company_links)

    workflow_recover_apply_urls = workflow_subparsers.add_parser(
        "recover-apply-urls",
        help="Recover strict evidence-backed apply URLs from persisted source candidates.",
    )
    workflow_recover_apply_urls.add_argument("--limit", type=int, default=None, help="Max draft applications to scan.")
    workflow_recover_apply_urls.add_argument("--dry-run", action="store_true", default=False, help="Preview without updating company records.")
    workflow_recover_apply_urls.add_argument("--output", default=None, help="Optional JSON output file.")
    from app.cli.workflow_sendability import handle_workflow_recover_apply_urls
    workflow_recover_apply_urls.set_defaults(handler=handle_workflow_recover_apply_urls)

    workflow_acquire_company_apply_evidence = workflow_subparsers.add_parser(
        "acquire-company-apply-evidence",
        help="Acquire official company/ATS apply evidence for draft applications missing targets.",
    )
    workflow_acquire_company_apply_evidence.add_argument("--limit", type=int, default=None, help="Max draft applications to scan.")
    workflow_acquire_company_apply_evidence.add_argument("--dry-run", action="store_true", default=False, help="Preview without creating application targets.")
    workflow_acquire_company_apply_evidence.add_argument("--fetcher", choices=("urllib", "crawl4ai", "auto"), default="auto", help="HTML fetch backend for company evidence acquisition.")
    workflow_acquire_company_apply_evidence.add_argument("--output", default=None, help="Optional JSON output file.")
    from app.cli.workflow_sendability import handle_workflow_acquire_company_apply_evidence
    workflow_acquire_company_apply_evidence.set_defaults(handler=handle_workflow_acquire_company_apply_evidence)

    workflow_acquire_official_domains = workflow_subparsers.add_parser(
        "acquire-official-domains",
        help="Acquire strict official domains for missing-target draft application companies.",
    )
    workflow_acquire_official_domains.add_argument("--limit", type=int, default=None, help="Max companies to scan.")
    workflow_acquire_official_domains.add_argument("--dry-run", action="store_true", default=False, help="Preview without updating company domains.")
    workflow_acquire_official_domains.add_argument("--output", default=None, help="Optional JSON output file.")
    from app.cli.workflow_sendability import handle_workflow_acquire_official_domains
    workflow_acquire_official_domains.set_defaults(handler=handle_workflow_acquire_official_domains)

    workflow_browser_application_proof = workflow_subparsers.add_parser(
        "browser-application-proof",
        help="Run a pre-submit browser-agent proof for one application.",
    )
    workflow_browser_application_proof.add_argument("--application-id", type=int, required=True, help="Draft application id to prove.")
    workflow_browser_application_proof.add_argument("--output-dir", required=True, help="Directory for screenshots, DOM snapshots, and action log.")
    workflow_browser_application_proof.add_argument("--cv-file", default=None, help="Optional CV file path to upload when a visible CV field is found.")
    workflow_browser_application_proof.add_argument("--cover-letter-file", default=None, help="Optional cover-letter file path to upload when a visible cover-letter file field is found.")
    workflow_browser_application_proof.add_argument("--visible", action="store_true", default=False, help="Run browser visibly instead of headless.")
    workflow_browser_application_proof.add_argument("--allow-submit", action="store_true", default=False, help="Record submit consent; proof harness still withholds final submit.")
    workflow_browser_application_proof.add_argument("--output", default=None, help="Optional JSON summary output file.")
    from app.cli.workflow_sendability import handle_workflow_browser_application_proof
    workflow_browser_application_proof.set_defaults(handler=handle_workflow_browser_application_proof)

    workflow_browser_application_proof_batch = workflow_subparsers.add_parser(
        "browser-application-proof-batch",
        help="Run pre-submit browser-agent proofs for draft applications with apply URLs.",
    )
    workflow_browser_application_proof_batch.add_argument("--limit", type=int, default=None, help="Max draft applications to prove.")
    workflow_browser_application_proof_batch.add_argument("--output-dir", required=True, help="Directory for per-application proof artifacts.")
    workflow_browser_application_proof_batch.add_argument("--cv-file", default=None, help="Optional CV file path to upload when visible CV fields are found.")
    workflow_browser_application_proof_batch.add_argument("--letter-dir", default=None, help="Optional directory containing application-XXXX-*.txt cover-letter files.")
    workflow_browser_application_proof_batch.add_argument("--visible", action="store_true", default=False, help="Run browsers visibly instead of headless.")
    workflow_browser_application_proof_batch.add_argument("--output", default=None, help="Optional JSON summary output file.")
    from app.cli.workflow_sendability import handle_workflow_browser_application_proof_batch
    workflow_browser_application_proof_batch.set_defaults(handler=handle_workflow_browser_application_proof_batch)

    workflow_browser_agent_model_plan = workflow_subparsers.add_parser(
        "browser-agent-model-plan",
        help="Recommend browser-agent models and build reusable user clarification questions from a proof batch.",
    )
    workflow_browser_agent_model_plan.add_argument("--proof-batch", required=True, help="Browser proof batch JSON to analyze.")
    workflow_browser_agent_model_plan.add_argument("--model", default=None, help="Model to use for generated planner prompts; defaults to the best detected local planner.")
    workflow_browser_agent_model_plan.add_argument("--prompt-limit", type=int, default=10, help="Max blocked proof rows to turn into model prompts.")
    workflow_browser_agent_model_plan.add_argument("--confirm-llm-usage", action="store_true", default=False, help="Actually call the configured local LLM.")
    workflow_browser_agent_model_plan.add_argument("--timeout", type=int, default=300, help="LLM timeout in seconds when --confirm-llm-usage is set.")
    workflow_browser_agent_model_plan.add_argument("--output", default=None, help="Optional JSON output file.")
    from app.cli.workflow_sendability import handle_workflow_browser_agent_model_plan
    workflow_browser_agent_model_plan.set_defaults(handler=handle_workflow_browser_agent_model_plan)

    workflow_import_clarification_tasks = workflow_subparsers.add_parser(
        "import-clarification-tasks",
        help="Persist reusable user clarification questions from a browser-agent model plan.",
    )
    workflow_import_clarification_tasks.add_argument("--plan", required=True, help="browser-agent-model-plan JSON file.")
    workflow_import_clarification_tasks.add_argument("--output", default=None, help="Optional JSON output file.")
    from app.cli.workflow_sendability import handle_workflow_import_clarification_tasks
    workflow_import_clarification_tasks.set_defaults(handler=handle_workflow_import_clarification_tasks)

    workflow_list_clarification_tasks = workflow_subparsers.add_parser(
        "list-clarification-tasks",
        help="List persisted user clarification questions.",
    )
    workflow_list_clarification_tasks.add_argument("--status", default="open", choices=("open", "answered", "dismissed"), help="Task status to list.")
    workflow_list_clarification_tasks.add_argument("--output", default=None, help="Optional JSON output file.")
    from app.cli.workflow_sendability import handle_workflow_list_clarification_tasks
    workflow_list_clarification_tasks.set_defaults(handler=handle_workflow_list_clarification_tasks)

    workflow_answer_clarification_task = workflow_subparsers.add_parser(
        "answer-clarification-task",
        help="Answer a persisted clarification task and optionally update reusable profile data.",
    )
    workflow_answer_clarification_task.add_argument("--key", required=True, help="Stable clarification task key.")
    workflow_answer_clarification_task.add_argument("--value", required=True, help="Answer value supplied by the user.")
    workflow_answer_clarification_task.add_argument("--source", default="user", help="Answer source label.")
    workflow_answer_clarification_task.add_argument(
        "--no-profile-update",
        action="store_false",
        dest="apply_to_profile",
        help="Record the answer without applying reusable profile updates.",
    )
    workflow_answer_clarification_task.add_argument("--output", default=None, help="Optional JSON output file.")
    from app.cli.workflow_sendability import handle_workflow_answer_clarification_task
    workflow_answer_clarification_task.set_defaults(
        handler=handle_workflow_answer_clarification_task,
        apply_to_profile=True,
    )

    # Reporting CLI
    reporting_parser = subparsers.add_parser(
        "reporting",
        help="Reporting and projection commands.",
    )
    reporting_subparsers = reporting_parser.add_subparsers(dest="reporting_command")

    reporting_master_tracker = reporting_subparsers.add_parser(
        "master-tracker-export",
        help="Export a consolidated master tracker projection to CSV or JSON.",
    )
    reporting_master_tracker.add_argument("--format", required=True, choices=["csv", "json"], help="Output format: csv or json.")
    reporting_master_tracker.add_argument("--output", required=True, help="Target file path.")
    reporting_master_tracker.add_argument("--company-id", type=int, default=None, help="Filter by company id.")
    reporting_master_tracker.add_argument("--canonical-name", default=None, help="Filter by company canonical name.")
    reporting_master_tracker.add_argument("--status", default=None, help="Filter by application status.")
    reporting_master_tracker.add_argument("--row-type", default=None, choices=["application_opening", "opening_only", "company_only"], help="Filter by row type.")
    reporting_master_tracker.add_argument("--only-actionable", action="store_true", default=False, help="Only include actionable rows.")
    reporting_master_tracker.add_argument("--only-needs-review", action="store_true", default=False, help="Only include rows needing manual review.")
    reporting_master_tracker.add_argument("--limit", type=int, default=None, help="Limit number of exported records.")
    from app.cli.master_tracker_export import handle_master_tracker_export
    reporting_master_tracker.set_defaults(handler=handle_master_tracker_export)

    reporting_sync_sheet = reporting_subparsers.add_parser(
        "master-tracker-sync-sheet",
        help="Synchronize the master tracker projection to a Google Sheets worksheet.",
    )
    reporting_sync_sheet.add_argument("--spreadsheet-id", required=True, dest="spreadsheet_id", help="Google Sheets spreadsheet ID.")
    reporting_sync_sheet.add_argument("--worksheet-name", default=None, dest="worksheet_name", help="Worksheet name (default: master_tracker).")
    reporting_sync_sheet.add_argument("--company-id", type=int, default=None, help="Filter by company id.")
    reporting_sync_sheet.add_argument("--canonical-name", default=None, help="Filter by company canonical name.")
    reporting_sync_sheet.add_argument("--status", default=None, help="Filter by application status.")
    reporting_sync_sheet.add_argument("--row-type", default=None, choices=["application_opening", "opening_only", "company_only"], help="Filter by row type.")
    reporting_sync_sheet.add_argument("--only-actionable", action="store_true", default=False, help="Only include actionable rows.")
    reporting_sync_sheet.add_argument("--only-needs-review", action="store_true", default=False, help="Only include rows needing manual review.")
    reporting_sync_sheet.add_argument("--limit", type=int, default=None, help="Limit number of synced records.")
    from app.cli.master_tracker_sync_sheet import handle_master_tracker_sync_sheet
    reporting_sync_sheet.set_defaults(handler=handle_master_tracker_sync_sheet)

    reporting_proof_pack = reporting_subparsers.add_parser(
        "build-proof-pack",
        help="Build a proof-oriented export package from existing DB data.",
    )
    reporting_proof_pack.add_argument("--output-dir", required=True, dest="output_dir", help="Directory to write proof-pack files into.")
    reporting_proof_pack.add_argument("--company-id", type=int, default=None, help="Filter by company id.")
    reporting_proof_pack.add_argument("--canonical-name", default=None, help="Filter by company canonical name.")
    reporting_proof_pack.add_argument("--status", default=None, help="Filter by application status.")
    reporting_proof_pack.add_argument("--row-type", default=None, choices=["application_opening", "opening_only", "company_only"], help="Filter by row type.")
    reporting_proof_pack.add_argument("--only-actionable", action="store_true", default=False, help="Only include actionable rows.")
    reporting_proof_pack.add_argument("--only-needs-review", action="store_true", default=False, help="Only include rows needing manual review.")
    reporting_proof_pack.add_argument("--limit", type=int, default=None, help="Limit number of exported records.")
    reporting_proof_pack.add_argument("--include-json", action="store_true", default=True, dest="include_json", help="Include JSON outputs (default: true).")
    reporting_proof_pack.add_argument("--no-json", action="store_false", dest="include_json", help="Disable JSON outputs.")
    reporting_proof_pack.add_argument("--include-csv", action="store_true", default=True, dest="include_csv", help="Include CSV outputs (default: true).")
    reporting_proof_pack.add_argument("--no-csv", action="store_false", dest="include_csv", help="Disable CSV outputs.")
    from app.cli.proof_pack_export import handle_proof_pack_export
    reporting_proof_pack.set_defaults(handler=handle_proof_pack_export)

    reporting_init_sheet = reporting_subparsers.add_parser(
        "init-sheet",
        help="Create or open a Google Sheets spreadsheet and sync the master tracker.",
    )
    reporting_init_sheet.add_argument("--spreadsheet-id", default=None, dest="spreadsheet_id", help="Existing spreadsheet ID (creates new if omitted).")
    reporting_init_sheet.add_argument("--title", default=None, help="Title for new spreadsheet (default: FastJobCrawler Master Tracker).")
    reporting_init_sheet.add_argument("--worksheet-name", default=None, dest="worksheet_name", help="Worksheet name (default: master_tracker).")
    from app.cli.init_sheet import handle_init_sheet
    reporting_init_sheet.set_defaults(handler=handle_init_sheet)

    # github-skills CLI
    github_skills_parser = subparsers.add_parser(
        "github-skills",
        help="GitHub portfolio skills extraction commands.",
    )
    github_skills_subparsers = github_skills_parser.add_subparsers(dest="github_skills_command")

    # github-skills extract
    from app.github_skills.config import DEFAULT_MAX_REPOS

    gs_extract = github_skills_subparsers.add_parser(
        "extract",
        help="Extract skills from a GitHub portfolio and persist to the local DB.",
    )
    gs_extract.add_argument(
        "--username",
        default=None,
        help="GitHub username to extract skills for (defaults to profile github_username).",
    )
    gs_extract.add_argument(
        "--max-repos",
        type=int,
        default=DEFAULT_MAX_REPOS,
        help=f"Maximum number of repositories to analyse (default: {DEFAULT_MAX_REPOS}).",
    )
    from app.cli.github_skills import handle_github_skills_extract
    gs_extract.set_defaults(handler=handle_github_skills_extract)

    # github-skills show
    gs_show = github_skills_subparsers.add_parser(
        "show",
        help="Display extracted GitHub skills from the local DB.",
    )
    gs_show.add_argument(
        "--format",
        choices=["table", "json"],
        default="table",
        help="Output format: table (default) or json.",
    )
    from app.cli.github_skills import handle_github_skills_show
    gs_show.set_defaults(handler=handle_github_skills_show)

    # github-skills sync-profile
    gs_sync_profile = github_skills_subparsers.add_parser(
        "sync-profile",
        help="Sync a GitHub username into user_profile.",
    )
    gs_sync_profile.add_argument(
        "--username",
        default=None,
        help="GitHub username to write into user_profile (overrides env var and existing profile).",
    )
    from app.cli.github_skills import handle_github_skills_sync_profile
    gs_sync_profile.set_defaults(handler=handle_github_skills_sync_profile)

    # profile CLI
    profile_parser = subparsers.add_parser(
        "profile",
        help="Local user profile commands.",
    )
    profile_subparsers = profile_parser.add_subparsers(dest="profile_command")

    profile_import_cv = profile_subparsers.add_parser(
        "import-cv",
        help="Import a local CV document into the local profile.",
    )
    profile_import_cv.add_argument("file", type=Path, help="CV file to import.")
    profile_import_cv.add_argument(
        "--force",
        action="store_true",
        default=False,
        help="Persist without confirmation and overwrite existing profile values.",
    )
    profile_import_cv.add_argument(
        "--model",
        default=None,
        help="Ollama model name for extraction (default: from config).",
    )
    from app.cli.profile_import import handle_profile_import_cv
    profile_import_cv.set_defaults(handler=handle_profile_import_cv)

    profile_enrich_skills = profile_subparsers.add_parser(
        "enrich-skills",
        help="Run interactive LLM dialogue to enrich local skill profile.",
    )
    profile_enrich_skills.add_argument(
        "--max-questions",
        type=int,
        default=10,
        dest="max_questions",
        help="Maximum number of questions to ask (default: 10).",
    )
    profile_enrich_skills.add_argument(
        "--model",
        default=None,
        help="Ollama model name for the dialogue (default: from config).",
    )
    from app.cli.profile_enrich import handle_profile_enrich_skills
    profile_enrich_skills.set_defaults(handler=handle_profile_enrich_skills)

    profile_research_diplomas = profile_subparsers.add_parser(
        "research-diplomas",
        help="Crawl the web for declared diplomas/formations and enrich the skill profile.",
    )
    profile_research_diplomas.add_argument(
        "--model",
        default=None,
        help="Ollama model name for skill extraction (default: from config).",
    )
    from app.cli.profile_research_diplomas import handle_profile_research_diplomas
    profile_research_diplomas.set_defaults(handler=handle_profile_research_diplomas)

    return parser


def _print_dispatch_decisions(decisions: object) -> None:
    from app.crawlers import serialize_dispatch_decisions

    print(
        json.dumps(
            serialize_dispatch_decisions(decisions),
            indent=2,
            sort_keys=True,
        )
    )


def handle_crawl_dispatch_stub(args: argparse.Namespace) -> int:
    from app.crawlers import (
        materialize_crawl_run_intent,
        materialize_crawl_task_requests,
        materialize_dispatch_decisions,
    )

    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)

    try:
        repository = SourceRegistryRepository(connection)
        selection = _build_crawl_target_selection(args)
        run_input = prepare_crawl_run_input(
            repository,
            selection,
            generated_at=args.generated_at,
        )
        run_intent = materialize_crawl_run_intent(run_input)
        task_requests = materialize_crawl_task_requests(run_intent)
        dispatch_decisions = materialize_dispatch_decisions(task_requests)
    except ValueError as exc:
        print(f"Invalid crawl dispatch stub request: {exc}", file=sys.stderr)
        return 1
    finally:
        connection.close()

    _print_dispatch_decisions(dispatch_decisions)
    return 0


def add_crawl_target_selection_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--source-id",
        type=int,
        default=None,
        help="Select one registered source by identifier when needed.",
    )
    parser.add_argument(
        "--source-name",
        default=None,
        help="Select one registered source by lookup-key source name when needed.",
    )
    parser.add_argument(
        "--source-type",
        default=None,
        help="Filter by source type or complete a lookup-key selection.",
    )
    parser.add_argument(
        "--root-url",
        default=None,
        help="Optional root URL for exact lookup-key selection.",
    )
    parser.add_argument(
        "--status",
        default=None,
        help="Filter selected sources by source status.",
    )
    parser.add_argument(
        "--access-mode",
        default=None,
        help="Filter selected sources by source access mode.",
    )
    parser.add_argument(
        "--crawl-priority",
        default=None,
        help="Filter selected sources by resolved crawl priority.",
    )
    parser.add_argument(
        "--target-scope",
        default=None,
        help="Filter selected sources by resolved crawl target scope.",
    )


def handle_config_show(args: argparse.Namespace) -> int:
    config = load_config(args.root_dir)
    print(json.dumps(serialize_config(config), indent=2, sort_keys=True))
    return 0


def handle_config_doctor(args: argparse.Namespace) -> int:
    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    secret_key = load_or_create_local_secret_key(config.paths.root_dir)
    env_example_path = config.paths.root_dir / ".env.example"
    connection = connect_database(sqlite_path)
    try:
        github_secret = get_user_secret_metadata(
            connection,
            user_id=1,
            secret_name="github_token",
        )
    finally:
        connection.close()
    payload = {
        "status": "ok",
        "checks": {
            "env_example_present": env_example_path.is_file(),
            "local_secret_key_loaded": bool(secret_key),
            "db_path_excluded_from_distribution": should_exclude_from_distribution(sqlite_path.name),
            "var_dir_excluded_from_distribution": should_exclude_from_distribution("var"),
            "github_token_configured_for_local_user": github_secret.configured,
        },
        "limitations": [
            "Local secret protection uses a local symmetric key, not an enterprise KMS.",
            "Distribution bundles must exclude .env, .git, var/, local DB files, raw CVs, and private logs.",
        ],
    }
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 0


def handle_db_init(args: argparse.Namespace) -> int:
    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    print(f"Initialized SQLite database at {sqlite_path}")
    return 0


def handle_sources_seed(args: argparse.Namespace) -> int:
    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)

    try:
        report = seed_curated_sources(SourceRegistryRepository(connection))
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

    print(f"Seeded {report.definition_count} curated sources into {sqlite_path}")
    print(
        f"Created {report.created_count} new sources; "
        f"reused {report.existing_count} existing sources."
    )
    return 0


def handle_sources_list(args: argparse.Namespace) -> int:
    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)

    try:
        repository = SourceRegistryRepository(connection)
        selection = SourceSelection(
            source_type=args.source_type,
            status=args.status,
            access_mode=args.access_mode,
        )
        sources = repository.list_sources(selection)
    finally:
        connection.close()

    if getattr(args, "sites", False):
        site_counts: dict[str, int] = {}
        for s in sources:
            name = s.definition.source_name.replace("\n", " ").replace("\r", " ").strip()
            site_counts[name] = site_counts.get(name, 0) + 1
        for name, count in sorted(site_counts.items()):
            print(f"{name}\t({count} url{'s' if count > 1 else ''})")
        print(f"\n{len(site_counts)} sites")
    elif getattr(args, "brief", False):
        for s in sources:
            name = s.definition.source_name.replace("\n", " ").replace("\r", " ").strip()
            url = s.definition.root_url
            print(f"{s.source_id}\t{name}\t{url}")
    else:
        print(
            json.dumps(
                {
                    "count": len(sources),
                    "sources": [
                        serialize_registered_source(source) for source in sources
                    ],
                },
                indent=2,
                sort_keys=True,
            )
        )
    return 0


def handle_sources_select(args: argparse.Namespace) -> int:
    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)

    try:
        repository = SourceRegistryRepository(connection)
        selection = _build_crawl_target_selection(args)
        sources = select_crawl_targets(repository, selection)
    except ValueError as exc:
        print(f"Invalid crawl target selection request: {exc}", file=sys.stderr)
        return 1
    finally:
        connection.close()

    print(
        json.dumps(
            {
                "count": len(sources),
                "sources": [
                    serialize_registered_source(source) for source in sources
                ],
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


def _build_crawl_target_selection(
    args: argparse.Namespace,
) -> CrawlTargetSelection:
    return CrawlTargetSelection(
        source_id=args.source_id,
        source_name=args.source_name,
        source_type=args.source_type,
        root_url=args.root_url,
        status=args.status,
        access_mode=args.access_mode,
        crawl_priority=args.crawl_priority,
        target_scope=args.target_scope,
    )


def _print_crawl_run_input(run_input: CrawlRunInput) -> None:
    print(
        json.dumps(
            serialize_crawl_run_input(run_input),
            indent=2,
            sort_keys=True,
        )
    )


def _print_crawl_run_intent(run_intent: object) -> None:
    print(
        json.dumps(
            serialize_crawl_run_intent(run_intent),
            indent=2,
            sort_keys=True,
        )
    )


def _print_crawl_task_requests(run_intent: object) -> None:
    print(
        json.dumps(
            serialize_crawl_task_requests(run_intent),
            indent=2,
            sort_keys=True,
        )
    )


def handle_sources_prepare_run(args: argparse.Namespace) -> int:
    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)

    try:
        repository = SourceRegistryRepository(connection)
        selection = _build_crawl_target_selection(args)
        run_input = prepare_crawl_run_input(
            repository,
            selection,
            generated_at=args.generated_at,
        )
    except ValueError as exc:
        print(f"Invalid crawl run input request: {exc}", file=sys.stderr)
        return 1
    finally:
        connection.close()

    _print_crawl_run_input(run_input)
    return 0


def handle_crawl_run_stub(args: argparse.Namespace) -> int:
    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)

    try:
        repository = SourceRegistryRepository(connection)
        selection = _build_crawl_target_selection(args)
        run_input = prepare_crawl_run_input(
            repository,
            selection,
            generated_at=args.generated_at,
        )
        run_intent = materialize_crawl_run_intent(run_input)
    except ValueError as exc:
        print(f"Invalid crawl run stub request: {exc}", file=sys.stderr)
        return 1
    finally:
        connection.close()

    _print_crawl_run_intent(run_intent)
    return 0


def handle_crawl_task_requests(args: argparse.Namespace) -> int:
    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)

    try:
        repository = SourceRegistryRepository(connection)
        selection = _build_crawl_target_selection(args)
        run_input = prepare_crawl_run_input(
            repository,
            selection,
            generated_at=args.generated_at,
        )
        run_intent = materialize_crawl_run_intent(run_input)
    except ValueError as exc:
        print(f"Invalid crawl task request: {exc}", file=sys.stderr)
        return 1
    finally:
        connection.close()

    _print_crawl_task_requests(run_intent)
    return 0


def _describe_source_lookup(args: argparse.Namespace) -> str:
    if args.source_id is not None:
        return f"source_id={args.source_id}"

    return (
        f"source_name={args.source_name!r}, "
        f"source_type={args.source_type!r}, "
        f"root_url={args.root_url!r}"
    )


def handle_sources_inspect(args: argparse.Namespace) -> int:
    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)

    try:
        repository = SourceRegistryRepository(connection)
        source = inspect_source(
            repository,
            source_id=args.source_id,
            source_name=args.source_name,
            source_type=args.source_type,
            root_url=args.root_url,
        )
    except ValueError as exc:
        print(f"Invalid source inspection request: {exc}", file=sys.stderr)
        return 1
    finally:
        connection.close()

    if source is None:
        print(
            "Registered source not found for lookup: "
            f"{_describe_source_lookup(args)}",
            file=sys.stderr,
        )
        return 1

    print(json.dumps(serialize_registered_source(source), indent=2, sort_keys=True))
    return 0


def _normalize_optional_cli_text(value: str | None) -> str | None:
    if value is None:
        return None
    normalized = value.strip()
    return normalized or None


def _source_readiness_selection(args: argparse.Namespace) -> dict[str, str]:
    selection: dict[str, str] = {}
    for field_name in ("source_type", "status", "access_mode"):
        normalized = _normalize_optional_cli_text(getattr(args, field_name))
        if normalized is not None:
            selection[field_name] = normalized
    return selection


def handle_sources_readiness(args: argparse.Namespace) -> int:
    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)
    selection = _source_readiness_selection(args)

    try:
        snapshot = build_platform_readiness_snapshot(
            connection,
            source_type=selection.get("source_type"),
            status=selection.get("status"),
            access_mode=selection.get("access_mode"),
        )
    finally:
        connection.close()

    output = {
        "payload_kind": "source_platform_readiness_snapshot",
        "read_only": True,
        "selection": selection,
        "summary": snapshot["summary"],
    }
    if not args.summary_only:
        output["profiles"] = snapshot["profiles"]

    print(json.dumps(output, indent=2, sort_keys=True))
    return 0


def _load_source_crawl_planning_override(
    payload_text: str,
) -> SourceCrawlPlanningOverride:
    try:
        payload = json.loads(payload_text)
    except json.JSONDecodeError as exc:
        raise ValueError("payload must be a JSON object") from exc

    if not isinstance(payload, dict):
        raise ValueError("payload must be a JSON object")

    return SourceCrawlPlanningOverride.from_mapping(payload)


def _print_source_action(action: str, source: RegisteredSource) -> None:
    print(
        json.dumps(
            {
                "action": action,
                "source": serialize_registered_source(source),
            },
            indent=2,
            sort_keys=True,
        )
    )


def handle_sources_planning_override_set(args: argparse.Namespace) -> int:
    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)

    try:
        repository = SourceRegistryRepository(connection)
        override = _load_source_crawl_planning_override(args.payload)
        updated_source = repository.set_crawl_planning_override(
            source_id=args.source_id,
            override=override,
        )
        connection.commit()
    except ValueError as exc:
        connection.rollback()
        print(f"Invalid source crawl planning override: {exc}", file=sys.stderr)
        return 1
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

    _print_source_action("set", updated_source)
    return 0


def handle_sources_planning_override_clear(args: argparse.Namespace) -> int:
    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)

    try:
        repository = SourceRegistryRepository(connection)
        updated_source = repository.clear_crawl_planning_override(
            source_id=args.source_id
        )
        connection.commit()
    except ValueError as exc:
        connection.rollback()
        print(f"Invalid source crawl planning override request: {exc}", file=sys.stderr)
        return 1
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

    _print_source_action("clear", updated_source)
    return 0


def _serialize_source_candidate(record, *, connection=None) -> dict:
    from dataclasses import asdict
    payload = asdict(record)
    if connection is not None:
        from app.sources.discovery_priority import score_source_candidates

        priority = score_source_candidates(connection, [record])[record.id]
        payload["priority_score"] = priority.priority_score
        payload["priority_band"] = priority.priority_band
        payload["priority_reasons"] = list(priority.priority_reasons)
        payload["session_quality_score"] = priority.session_quality_score
    return payload


def handle_sources_discover_candidates(args: argparse.Namespace) -> int:
    from dataclasses import asdict
    from app.sources.discovery import (
        DISCOVERY_SEEDS,
        ExtractedCandidate,
        run_discovery,
    )
    from app.sources.discovery_audit import (
        build_discovery_session_id,
        record_discovery_execution,
        utc_now_iso,
    )
    from app.db.persistence.source_candidates import upsert_source_candidate

    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)
    started_at = utc_now_iso()
    discovery_session_id = build_discovery_session_id("sources_discover_candidates", now=started_at)

    try:
        import urllib.request

        def fetch_fn(url: str) -> str | None:
            try:
                req = urllib.request.Request(
                    url,
                    headers={"User-Agent": "FastJobCrawler/0.1 SourceDiscovery"},
                )
                with urllib.request.urlopen(req, timeout=30) as resp:
                    return resp.read().decode("utf-8", errors="replace")
            except Exception:
                return None

        def persist_fn(
            candidate: ExtractedCandidate,
            method: str,
            query: str,
        ) -> tuple[bool, bool]:
            record, created = upsert_source_candidate(
                connection,
                discovered_url=candidate.url,
                source_name=candidate.link_text[:200] if candidate.link_text else None,
                source_type_candidate=candidate.source_type,
                access_mode_candidate="html",
                discovery_method=method,
                discovery_query=query,
                discovered_from_url=candidate.discovered_from_url,
                domain=candidate.domain,
                title_hint=candidate.link_text[:500] if candidate.link_text else None,
                confidence_score=candidate.confidence_score,
                is_promotable=candidate.is_promotable,
                discovery_session_id=discovery_session_id,
            )
            return (created, record.is_promotable)

        report = run_discovery(
            seeds=DISCOVERY_SEEDS,
            fetch_fn=fetch_fn,
            persist_fn=persist_fn,
            discovery_session_id=discovery_session_id,
        )
        finished_at = utc_now_iso()
        output = asdict(report)
        record_discovery_execution(
            connection,
            run_type="sources_discover_candidates",
            discovery_session_id=discovery_session_id,
            started_at=started_at,
            finished_at=finished_at,
            sources_checked=report.pages_scanned,
            errors_count=0,
            summary=output,
        )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

    print(json.dumps(asdict(report), indent=2, sort_keys=True))
    return 0


def handle_sources_list_candidates(args: argparse.Namespace) -> int:
    from app.db.persistence.source_candidates import list_source_candidates

    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)

    try:
        records = list_source_candidates(
            connection,
            source_type_candidate=args.source_type_candidate,
            promotable_only=args.promotable_only,
            domain=args.domain,
            min_confidence=args.min_confidence,
            review_status=args.review_status,
            discovery_session_id=args.discovery_session_id,
            limit=args.limit,
        )
        print(
            json.dumps(
                {
                    "count": len(records),
                    "candidates": [
                        _serialize_source_candidate(r, connection=connection)
                        for r in records
                    ],
                },
                indent=2,
                sort_keys=True,
            )
        )
    except ValueError as exc:
        print(f"Invalid list-candidates request: {exc}", file=sys.stderr)
        return 1
    finally:
        connection.close()
    return 0


def handle_sources_inspect_candidate(args: argparse.Namespace) -> int:
    from app.db.persistence.source_candidates import get_source_candidate_by_id

    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)

    try:
        record = get_source_candidate_by_id(connection, args.candidate_id)
        if record is None:
            print(
                f"Source candidate not found: id={args.candidate_id}",
                file=sys.stderr,
            )
            return 1

        print(
            json.dumps(
                _serialize_source_candidate(record, connection=connection),
                indent=2,
                sort_keys=True,
            )
        )
    finally:
        connection.close()
    return 0


def handle_sources_promote_candidate(args: argparse.Namespace) -> int:
    from app.sources.discovery import promote_candidate_to_source

    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)

    try:
        result = promote_candidate_to_source(connection, args.candidate_id)
        connection.commit()
    except ValueError as exc:
        connection.rollback()
        print(f"Cannot promote candidate: {exc}", file=sys.stderr)
        return 2
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


def handle_sources_promote_candidates(args: argparse.Namespace) -> int:
    from app.sources.discovery import bulk_promote_candidates

    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)

    try:
        report = bulk_promote_candidates(
            connection,
            promotable_only=args.promotable_only,
            min_confidence=args.min_confidence,
            min_llm_score=args.min_llm_score,
            source_type_candidate=args.source_type_candidate,
            limit=args.limit,
            dry_run=args.dry_run,
        )
        if not args.dry_run:
            connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

    output = {
        "candidates_seen": report.candidates_seen,
        "candidates_eligible": report.candidates_eligible,
        "candidates_promoted": report.candidates_promoted,
        "candidates_skipped_existing": report.candidates_skipped_existing,
        "candidates_skipped_already_promoted": report.candidates_skipped_already_promoted,
        "candidates_rejected": report.candidates_rejected,
        "promoted_source_ids": list(report.promoted_source_ids),
        "dry_run": args.dry_run,
        "details": list(report.details),
    }
    print(json.dumps(output, indent=2, sort_keys=True))
    return 0


def handle_sources_harvest_discovery(args: argparse.Namespace) -> int:
    from dataclasses import asdict
    from app.sources.harvest import HarvestCandidate, run_harvest
    from app.sources.discovery_audit import (
        build_discovery_session_id,
        record_discovery_execution,
        utc_now_iso,
    )
    from app.db.persistence.source_candidates import upsert_source_candidate
    from app.db.persistence.sources_registry import list_sources, get_source_by_id

    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)
    started_at = utc_now_iso()
    discovery_session_id = build_discovery_session_id("sources_harvest_discovery", now=started_at)

    include_external = True
    if getattr(args, "no_external_domains", False):
        include_external = False

    try:
        # Resolve source URLs from registry
        source_urls: list[tuple[int | None, str]] = []
        source_ids = getattr(args, "source_ids", None) or []
        source_names = getattr(args, "source_names", None) or []
        limit_sources = getattr(args, "limit_sources", None)

        if source_ids or source_names:
            for sid in source_ids:
                src = get_source_by_id(connection, sid)
                if src is None:
                    print(
                        json.dumps({"status": "error", "message": f"source id {sid} not found"},
                                   sort_keys=True),
                        file=sys.stderr,
                    )
                    return 2
                if src.root_url:
                    source_urls.append((src.id, src.root_url))
            for sname in source_names:
                all_sources = list_sources(connection)
                matched = [s for s in all_sources if s.source_name == sname]
                for src in matched:
                    if src.root_url:
                        source_urls.append((src.id, src.root_url))
                if not matched:
                    print(
                        json.dumps({"status": "error", "message": f"source name {sname!r} not found"},
                                   sort_keys=True),
                        file=sys.stderr,
                    )
                    return 2
        else:
            all_sources = list_sources(connection)
            for src in all_sources:
                if src.root_url:
                    source_urls.append((src.id, src.root_url))

        if limit_sources is not None:
            source_urls = source_urls[:limit_sources]

        seed_urls = getattr(args, "seed_urls", None) or []

        if not source_urls and not seed_urls:
            print(
                json.dumps({"status": "error", "message": "no sources or seed URLs to harvest from"},
                           sort_keys=True),
                file=sys.stderr,
            )
            return 2

        import urllib.request

        def fetch_fn(url: str) -> str | None:
            try:
                req = urllib.request.Request(
                    url,
                    headers={"User-Agent": "FastJobCrawler/0.1 HarvestDiscovery"},
                )
                with urllib.request.urlopen(req, timeout=30) as resp:
                    return resp.read().decode("utf-8", errors="replace")
            except Exception:
                return None

        def persist_fn(candidate: HarvestCandidate) -> tuple[bool, bool]:
            record, created = upsert_source_candidate(
                connection,
                discovered_url=candidate.candidate_url,
                source_name=candidate.anchor_text[:200] if candidate.anchor_text else None,
                source_type_candidate=candidate.candidate_type,
                access_mode_candidate="html",
                discovery_method="harvest_from_registry",
                discovery_query=candidate.evidence_notes[:500] if candidate.evidence_notes else None,
                discovered_from_url=candidate.discovered_from_url,
                domain=candidate.domain,
                title_hint=candidate.anchor_text[:500] if candidate.anchor_text else None,
                description_hint=candidate.looks_like,
                confidence_score=candidate.confidence_score,
                is_promotable=candidate.is_promotable,
                promotion_reason=candidate.evidence_notes[:500] if candidate.is_promotable else None,
                rejection_reason=candidate.evidence_notes[:500] if not candidate.is_promotable else None,
                discovery_session_id=discovery_session_id,
            )
            return (created, record.is_promotable)

        report, candidates = run_harvest(
            source_urls=source_urls,
            seed_urls=seed_urls,
            fetch_fn=fetch_fn,
            persist_fn=persist_fn,
            limit_pages=getattr(args, "limit_pages", None),
            limit_links_per_page=getattr(args, "limit_links_per_page", None),
            min_confidence=getattr(args, "min_confidence", 0.0),
            include_external_domains=include_external,
            dry_run=getattr(args, "dry_run", False),
            discovery_session_id=discovery_session_id,
            source_timeout_seconds=getattr(args, "source_timeout_seconds", 120),
        )

        output = asdict(report)
        output["errors"] = list(report.errors)
        output["dry_run"] = getattr(args, "dry_run", False)
        finished_at = utc_now_iso()
        record_discovery_execution(
            connection,
            run_type="sources_harvest_discovery",
            discovery_session_id=discovery_session_id,
            started_at=started_at,
            finished_at=finished_at,
            sources_checked=report.sources_used + report.seed_urls_used,
            errors_count=len(report.errors),
            summary=output,
            status="ok" if not report.errors else "partial",
        )
        if not getattr(args, "dry_run", False):
            connection.commit()
        else:
            connection.commit()

    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

    output = asdict(report)
    output["errors"] = list(report.errors)
    output["dry_run"] = getattr(args, "dry_run", False)
    print(json.dumps(output, indent=2, sort_keys=True))
    return 0


def handle_sources_catalog_summary(args: argparse.Namespace) -> int:
    from app.sources.discovery import build_catalog_summary

    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)

    try:
        summary = build_catalog_summary(connection)
    finally:
        connection.close()

    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


def handle_sources_coverage_report(args: argparse.Namespace) -> int:
    from app.sources.coverage_report import build_source_coverage_report

    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)

    try:
        report = build_source_coverage_report(connection)
    finally:
        connection.close()

    if args.format == "table":
        print(f"total_sources\t{report['total_sources']}")
        print(f"active_sources\t{report['active_sources']}")
        print(f"never_crawled_sources\t{report['never_crawled_sources']}")
        print(f"crawled_last_7_days_sources\t{report['crawled_last_7_days_sources']}")
        print("top_10_sources_by_yield_score")
        for source in report["top_10_sources_by_yield_score"]:
            print(
                "\t".join(
                    [
                        str(source["source_id"]),
                        str(source["source_name"]),
                        str(source["yield_score"]),
                        str(source["root_url"] or ""),
                    ]
                )
            )
        print("auto_inactivated_sources")
        for source in report["auto_inactivated_sources"]:
            print(
                "\t".join(
                    [
                        str(source["source_id"]),
                        str(source["source_name"]),
                        str(source["consecutive_empty_crawls"]),
                        str(source["root_url"] or ""),
                    ]
                )
            )
    else:
        print(json.dumps(report, indent=2, sort_keys=True))
    return 0


def handle_sources_discover_active(args: argparse.Namespace) -> int:
    from app.sources.active_discovery import run_active_discovery
    from app.sources.discovery_audit import (
        build_discovery_session_id,
        record_discovery_execution,
        utc_now_iso,
    )
    from app.sources.profile_query_builder import build_profile_discovery_queries
    from app.sources.quality_tracking import build_yield_feedback
    from app.cv_profile import get_cv_profile
    from app.qualification.profile import get_profile
    from app.db.persistence.source_candidates import upsert_source_candidate
    from app.db.persistence.sources_registry import list_sources

    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)
    started_at = utc_now_iso()
    discovery_session_id = build_discovery_session_id("sources_discover_active", now=started_at)

    try:
        sources = list_sources(connection)
        feedback = build_yield_feedback(connection)
        profile = get_profile(connection)
        cv_profile = get_cv_profile(connection)
        profile_queries = build_profile_discovery_queries(profile, cv_profile)
        if not profile_queries:
            print(
                "Active discovery requires a configured profile (job titles, "
                "skills, sectors, locations, or remote preference). Complete "
                "the profile and CV profile (see `fastjobcrawler profile set` "
                "/ `fastjobcrawler cv-profile set`) before running active "
                "discovery — there is no generic fallback.",
                file=sys.stderr,
            )
            return 2

        def persist_fn(**kwargs):
            record, created = upsert_source_candidate(connection, **kwargs)
            return created

        report = run_active_discovery(
            sources,
            persist_fn=persist_fn,
            limit_queries=getattr(args, "limit_queries", None),
            delay_seconds=getattr(args, "delay", 2.0),
            min_relevance=getattr(args, "min_relevance", 0.0),
            dry_run=getattr(args, "dry_run", False),
            verbose=getattr(args, "verbose", False),
            feedback=feedback,
            query_seeds=profile_queries,
            discovery_session_id=discovery_session_id,
        )

        output = {
            "queries_generated": report.queries_generated,
            "queries_searched": report.queries_searched,
            "urls_found": report.urls_found,
            "urls_classified": report.urls_classified,
            "candidates_persisted": report.candidates_persisted,
            "candidates_skipped": report.candidates_skipped,
            "errors": list(report.errors),
            "dry_run": getattr(args, "dry_run", False),
            "discovery_session_id": discovery_session_id,
            "candidates": [
                {
                    "url": c.url,
                    "title": c.title,
                    "llm_site_type": c.llm_site_type,
                    "llm_relevance_score": c.llm_relevance_score,
                    "llm_geographic_scope": c.llm_geographic_scope,
                    "llm_geographic_focus": c.llm_geographic_focus,
                    "llm_resource_focus": c.llm_resource_focus,
                    "persisted": c.persisted,
                }
                for c in report.candidates
            ],
        }
        finished_at = utc_now_iso()
        record_discovery_execution(
            connection,
            run_type="sources_discover_active",
            discovery_session_id=discovery_session_id,
            started_at=started_at,
            finished_at=finished_at,
            sources_checked=report.queries_searched,
            errors_count=len(report.errors),
            summary=output,
            status="ok" if not report.errors else "partial",
        )
        connection.commit()

    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

    output = {
        "queries_generated": report.queries_generated,
        "queries_searched": report.queries_searched,
        "urls_found": report.urls_found,
        "urls_classified": report.urls_classified,
        "candidates_persisted": report.candidates_persisted,
        "candidates_skipped": report.candidates_skipped,
        "errors": list(report.errors),
        "dry_run": getattr(args, "dry_run", False),
        "discovery_session_id": discovery_session_id,
        "candidates": [
            {
                "url": c.url,
                "title": c.title,
                "llm_site_type": c.llm_site_type,
                "llm_relevance_score": c.llm_relevance_score,
                "llm_geographic_scope": c.llm_geographic_scope,
                "llm_geographic_focus": c.llm_geographic_focus,
                "llm_resource_focus": c.llm_resource_focus,
                "persisted": c.persisted,
            }
            for c in report.candidates
        ],
    }
    print(json.dumps(output, indent=2, sort_keys=True))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    # Ensure stdout/stderr use UTF-8 on Windows to prevent UnicodeEncodeError
    # when printing non-ASCII content (e.g. French job titles) in cp1252 locales.
    if sys.platform == "win32":
        try:
            if hasattr(sys.stdout, "reconfigure"):
                sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            if hasattr(sys.stderr, "reconfigure"):
                sys.stderr.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    parser = build_parser()
    # Normalize global options so they are accepted before or after subcommands.
    if argv is None:
        argv = sys.argv[1:]
    else:
        argv = list(argv)
    global_args = []
    other_args = []
    boolean_global_options = set(CONFIRMATION_FLAGS.values())
    i = 0
    while i < len(argv):
        if argv[i] == "--root-dir":
            global_args.append(argv[i])
            if i + 1 < len(argv):
                global_args.append(argv[i + 1])
                i += 2
            else:
                i += 1
        elif argv[i] in boolean_global_options:
            global_args.append(argv[i])
            i += 1
        else:
            other_args.append(argv[i])
            i += 1
    normalized_argv = global_args + other_args
    args = parser.parse_args(normalized_argv)

    handler = getattr(args, "handler", None)
    if handler is None:
        parser.print_help()
        return 0

    guard_exit_code = enforce_command_guard(args)
    if guard_exit_code is not None:
        return guard_exit_code

    return handler(args)


if __name__ == "__main__":
    raise SystemExit(main())
