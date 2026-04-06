"""CLI handler for ``workflow build-proof-tracker``.

Orchestrates a full proof-oriented job search tracker pipeline:
    A. Source expansion  (registry-wide, bounded)
    B. Candidate promotion  (bulk, confidence-gated)
    C. Company evidence harvest  (bounded, only-missing)
    D. Company intelligence build  (bounded, only-missing)
    E. Master tracker projection build + sync to Google Sheets

Fail-fast: stops on the first failed step and returns exit code 2.
Emits one deterministic JSON summary with sorted keys.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.request

from app.cli._google_sheets_auth import build_sheets_client

_this_module = sys.modules[__name__]


# ---------------------------------------------------------------------------
# Step runners
# ---------------------------------------------------------------------------

def _run_source_expansion(connection, args):
    """Step A: expand the source registry from existing registered sources."""
    from app.sources.expand_registry import (
        ExpandRegistryConfig,
        ExpandRegistryValidationError,
        run_expand_registry,
        serialize_report,
        validate_config,
    )

    config = ExpandRegistryConfig(
        source_id=None,
        source_name=None,
        source_type=None,
        root_url=None,
        status=None,
        access_mode=None,
        crawl_priority=None,
        target_scope=None,
        limit_sources=getattr(args, "source_limit", None),
        limit_pages_per_source=getattr(args, "page_limit", None),
        limit_links_per_page=getattr(args, "links_per_page_limit", None),
        min_confidence=getattr(args, "min_confidence", 0.0),
        include_external_domains=getattr(args, "include_external_domains", True),
        dry_run=getattr(args, "dry_run", False),
        only_job_board=False,
        only_company_careers=False,
        only_aggregator=False,
        skip_existing_root_urls=True,
    )

    validate_config(config)

    def fetch_fn(url: str) -> str | None:
        try:
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "FastJobCrawler/0.1 BuildProofTracker"},
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                return resp.read().decode("utf-8", errors="replace")
        except Exception:
            return None

    report = run_expand_registry(
        connection=connection,
        config=config,
        fetch_fn=fetch_fn,
    )

    if not config.dry_run:
        connection.commit()

    return serialize_report(report)


def _run_candidate_promotion(connection, args):
    """Step B: bulk promote eligible discovered candidates into the registry."""
    from app.sources.discovery import bulk_promote_candidates

    dry_run = getattr(args, "dry_run", False)

    report = bulk_promote_candidates(
        connection,
        promotable_only=True,
        min_confidence=getattr(args, "min_confidence", None),
        source_type_candidate=None,
        limit=getattr(args, "candidate_limit", None),
        dry_run=dry_run,
    )

    if not dry_run:
        connection.commit()

    return {
        "candidates_seen": report.candidates_seen,
        "candidates_eligible": report.candidates_eligible,
        "candidates_promoted": report.candidates_promoted,
        "candidates_skipped_existing": report.candidates_skipped_existing,
        "candidates_skipped_already_promoted": report.candidates_skipped_already_promoted,
        "candidates_rejected": report.candidates_rejected,
        "dry_run": dry_run,
    }


def _run_yield_computation(connection, args):
    """Step B2: recompute per-source yield scores after promotions."""
    from app.sources.quality_tracking import update_all_source_yields

    dry_run = getattr(args, "dry_run", False)
    yields = update_all_source_yields(connection)
    if not dry_run:
        connection.commit()
    return {
        "sources_computed": len(yields),
        "dry_run": dry_run,
    }


def _run_company_evidence_harvest(connection, args):
    """Step C: harvest evidence (URLs, pages) for companies."""
    from app.enrichment.company_evidence_harvest import run_evidence_harvest_pipeline

    def _fetch_fn(url: str) -> str | None:
        try:
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "FastJobCrawler/0.1 EvidenceHarvest"},
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                return resp.read().decode("utf-8", errors="replace")
        except Exception:
            return None

    return run_evidence_harvest_pipeline(
        connection,
        company_id=None,
        canonical_name=None,
        only_missing=getattr(args, "only_missing_company_evidence", False),
        limit=getattr(args, "company_limit", None),
        max_pages_per_company=10,
        include_opening_urls=True,
        include_source_urls=False,
        dry_run=getattr(args, "dry_run", False),
        fetcher=_fetch_fn,
    )


def _run_company_intelligence(connection, args):
    """Step D: build company intelligence snapshots from local evidence."""
    from app.enrichment.company_intelligence import run_intelligence_pipeline

    return run_intelligence_pipeline(
        connection,
        company_id=None,
        canonical_name=None,
        only_missing=getattr(args, "only_missing_company_intelligence", False),
        limit=getattr(args, "company_limit", None),
    )


def _run_master_tracker_sync(connection, args):
    """Step E: build the master tracker projection and sync to Google Sheets."""
    from app.reporting.master_tracker import (
        MASTER_TRACKER_COLUMNS,
        build_master_tracker_projection,
        count_row_types,
    )

    spreadsheet_id = args.spreadsheet_id
    worksheet_name = getattr(args, "worksheet_name", None) or "master_tracker"

    all_rows = build_master_tracker_projection(connection)
    records = [r.to_dict() for r in all_rows]
    row_type_counts = count_row_types(all_rows)

    if not getattr(args, "dry_run", False):
        client = build_sheets_client()
        spreadsheet = client.open_by_key(spreadsheet_id)

        try:
            worksheet = spreadsheet.worksheet(worksheet_name)
        except Exception:
            worksheet = spreadsheet.add_worksheet(
                title=worksheet_name,
                rows=max(len(records) + 1, 100),
                cols=len(MASTER_TRACKER_COLUMNS),
            )

        header = list(MASTER_TRACKER_COLUMNS)
        data_rows = []
        for rec in records:
            data_rows.append([_scalar(rec.get(f)) for f in MASTER_TRACKER_COLUMNS])
        all_sheet_rows = [header] + data_rows
        worksheet.clear()
        if all_sheet_rows:
            worksheet.update(all_sheet_rows, value_input_option="RAW")

    return {
        "spreadsheet_id": spreadsheet_id,
        "worksheet_name": worksheet_name,
        "synced_count": len(records),
        "row_type_counts": row_type_counts,
    }


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------



def _scalar(value):
    """Coerce a value to a plain JSON-safe scalar for Sheets."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return value
    return value


# ---------------------------------------------------------------------------
# Pipeline steps definition
# ---------------------------------------------------------------------------

_STEPS = [
    ("source_expansion", "_run_source_expansion"),
    ("candidate_promotion", "_run_candidate_promotion"),
    ("yield_computation", "_run_yield_computation"),
    ("company_evidence_harvest", "_run_company_evidence_harvest"),
    ("company_intelligence", "_run_company_intelligence"),
    ("master_tracker_sync", "_run_master_tracker_sync"),
]


# ---------------------------------------------------------------------------
# Main handler
# ---------------------------------------------------------------------------

def handle_workflow_build_proof_tracker(args: argparse.Namespace) -> int:
    """Orchestrate the full proof-tracker pipeline."""
    from app.config import load_config
    from app.db import bootstrap_from_config, connect_database

    spreadsheet_id = getattr(args, "spreadsheet_id", None)
    if not spreadsheet_id:
        print("Missing required argument: --spreadsheet-id", file=sys.stderr)
        return 2

    worksheet_name = getattr(args, "worksheet_name", None) or "master_tracker"
    dry_run = getattr(args, "dry_run", False)

    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)

    step_results: dict[str, object] = {}
    step_failed: str | None = None

    try:
        for step_name, fn_name in _STEPS:
            try:
                step_fn = getattr(_this_module, fn_name)
                step_results[step_name] = step_fn(connection, args)
            except Exception as exc:
                step_failed = step_name
                step_results[step_name] = {"error": str(exc)}
                break
    finally:
        connection.close()

    # Fill in None for steps that were not reached
    for step_name, _ in _STEPS:
        if step_name not in step_results:
            step_results[step_name] = None

    summary = {
        "candidate_promotion": step_results.get("candidate_promotion"),
        "company_evidence_harvest": step_results.get("company_evidence_harvest"),
        "company_intelligence": step_results.get("company_intelligence"),
        "dry_run": dry_run,
        "master_tracker_sync": step_results.get("master_tracker_sync"),
        "source_expansion": step_results.get("source_expansion"),
        "spreadsheet_id": spreadsheet_id,
        "status": "error" if step_failed else "ok",
        "step_failed": step_failed,
        "worksheet_name": worksheet_name,
        "yield_computation": step_results.get("yield_computation"),
    }

    print(json.dumps(summary, sort_keys=True))
    return 2 if step_failed else 0
