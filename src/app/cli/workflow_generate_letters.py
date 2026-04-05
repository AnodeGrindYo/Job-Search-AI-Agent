"""CLI handler for ``workflow generate-letters``."""

from __future__ import annotations

import argparse
import json
import sys


def handle_workflow_generate_letters(args: argparse.Namespace) -> int:
    """Generate motivation letters and application emails for pending targets."""
    from app.config import load_config
    from app.db import bootstrap_from_config, connect_database
    from app.llm.motivation_writer import run_motivation_pipeline

    config = load_config()
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)

    user_data_dir = config.paths.root_dir / "user_data"
    output_dir = config.paths.data_dir / "letters"

    kwargs: dict = {
        "limit": getattr(args, "limit", None),
        "dry_run": getattr(args, "dry_run", False),
    }
    model = getattr(args, "model", None)
    if model:
        kwargs["model"] = model

    result = run_motivation_pipeline(
        connection,
        user_data_dir=user_data_dir,
        output_dir=output_dir,
        **kwargs,
    )
    json.dump(result, sys.stdout, indent=2, ensure_ascii=False)
    print()
    return 0
