"""CLI handler for ``workflow autopilot``.

Thin CLI entry point that drives the full accumulation pipeline:
seed discovery → source expansion → candidate promotion → crawl openings →
company evidence harvest → company intelligence → master tracker → sheets sync.

Also provides ``workflow stop-autopilot`` for requesting graceful stop.
"""

from __future__ import annotations

import argparse
import json
import sys


def handle_workflow_autopilot(args: argparse.Namespace) -> int:
    """Start the autopilot worker."""
    from app.config import load_config
    from app.db import bootstrap_from_config
    from app.workers.continuous import CycleBudget, WorkerConfig, run_worker

    mode = "once" if getattr(args, "once", False) else "loop"
    max_cycles = getattr(args, "max_cycles", None)
    sleep_seconds = getattr(args, "sleep_seconds", 300) or 300
    continue_on_error = getattr(args, "continue_on_error", False)
    dry_run = getattr(args, "dry_run", False)
    spreadsheet_id = getattr(args, "spreadsheet_id", None)
    worksheet_name = getattr(args, "worksheet_name", None) or "master_tracker"

    budget = CycleBudget(
        max_sources_to_expand=getattr(args, "max_sources_expand", None),
        max_candidate_promotions=getattr(args, "max_candidate_promotions", None),
        max_sources_to_crawl=getattr(args, "max_sources_crawl", None),
        max_cv_generations=getattr(args, "max_cv_generations", None),
        max_companies_to_harvest=getattr(args, "max_companies_harvest", None),
        max_companies_to_build_intelligence=getattr(args, "max_companies_intelligence", None),
        max_motivation_letters=getattr(args, "max_motivation_letters", None),
        max_letters_per_cycle=getattr(args, "max_letters_per_cycle", None),
        max_auto_applications=getattr(args, "max_auto_applications", None),
        page_limit=getattr(args, "page_limit", None),
        links_per_page_limit=getattr(args, "links_per_page_limit", None),
        min_confidence=getattr(args, "min_confidence", 0.0) or 0.0,
    )

    verbose = getattr(args, "verbose", False)

    worker_config = WorkerConfig(
        mode=mode,
        max_cycles=max_cycles,
        sleep_seconds=sleep_seconds,
        continue_on_error=continue_on_error,
        dry_run=dry_run,
        verbose=verbose,
        spreadsheet_id=spreadsheet_id,
        worksheet_name=worksheet_name,
        budget=budget,
    )

    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)

    result = run_worker(
        data_dir=config.paths.data_dir,
        sqlite_path=sqlite_path,
        config=worker_config,
    )

    print(json.dumps(result, sort_keys=True))

    if result["status"] == "rejected":
        return 1
    if result["status"] == "error":
        return 2
    return 0


def handle_workflow_stop_autopilot(args: argparse.Namespace) -> int:
    """Request the running autopilot worker to stop gracefully."""
    from app.config import load_config
    from app.workers.continuous import is_stop_requested, read_lock, request_stop

    config = load_config(args.root_dir)
    data_dir = config.paths.data_dir

    lock_info = read_lock(data_dir)
    if lock_info is None:
        print(json.dumps({"status": "no_worker", "reason": "no worker lock found"}))
        return 1

    if is_stop_requested(data_dir):
        print(json.dumps({"status": "already_requested", "lock_info": lock_info}))
        return 0

    request_stop(data_dir)
    print(json.dumps({"status": "stop_requested", "lock_info": lock_info}))
    return 0
