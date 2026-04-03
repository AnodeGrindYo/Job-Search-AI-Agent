"""CLI handlers for ``workflow list-runs`` and ``workflow inspect-run``.

Reporting / inspection commands for the durable workflow run ledger.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict


def handle_workflow_list_runs(args: argparse.Namespace) -> int:
    """List workflow runs with optional filters."""
    from app.config import load_config
    from app.db import bootstrap_from_config, connect_database
    from app.db.persistence.workflow_runs import list_workflow_runs

    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)

    try:
        runs = list_workflow_runs(
            connection,
            workflow_name=getattr(args, "workflow_name", None),
            status=getattr(args, "status", None),
            limit=getattr(args, "limit", None),
        )
        records = [asdict(r) for r in runs]
    finally:
        connection.close()

    print(json.dumps(records, sort_keys=True))
    return 0


def handle_workflow_inspect_run(args: argparse.Namespace) -> int:
    """Inspect a single workflow run by id, including its steps."""
    from app.config import load_config
    from app.db import bootstrap_from_config, connect_database
    from app.db.persistence.workflow_runs import (
        get_workflow_run_by_id,
        list_workflow_run_steps,
    )

    run_id = getattr(args, "run_id", None)
    if run_id is None:
        print("Missing required argument: --run-id", file=sys.stderr)
        return 2

    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)

    try:
        run = get_workflow_run_by_id(connection, run_id)
        if run is None:
            print(json.dumps({"error": f"workflow run id={run_id} not found"}))
            return 1

        steps = list_workflow_run_steps(connection, run_id)
    finally:
        connection.close()

    result = asdict(run)
    result["steps"] = [asdict(s) for s in steps]

    print(json.dumps(result, sort_keys=True))
    return 0
