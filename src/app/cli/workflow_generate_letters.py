"""CLI handler for ``workflow generate-letters``."""

from __future__ import annotations

import argparse
import json
import sys


def _progress_printer(current: int, total: int, company: str, status: str) -> None:
    """Print real-time progress to stderr so stdout stays machine-readable."""
    if status == "start":
        print(f"Generating letters for {total} target(s)…", file=sys.stderr, flush=True)
        return
    tag = "OK" if status == "ok" else "ERROR"
    print(
        f"  [{current}/{total}] {tag}  {company}",
        file=sys.stderr,
        flush=True,
    )


def handle_workflow_generate_letters(args: argparse.Namespace) -> int:
    """Generate motivation letters and application emails for pending targets."""
    from app.config import load_config
    from app.db import bootstrap_from_config, connect_database
    from app.llm.motivation_writer import run_motivation_pipeline

    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)

    user_data_dir = config.paths.root_dir / "user_data"
    output_dir = config.paths.data_dir / "letters"

    print(f"Output directory: {output_dir}", file=sys.stderr, flush=True)
    print(f"Each target produces a Markdown file with letter + email.", file=sys.stderr, flush=True)

    kwargs: dict = {
        "limit": getattr(args, "limit", None),
        "dry_run": getattr(args, "dry_run", False),
        "user_id": getattr(args, "user_id", 1),
    }
    model = getattr(args, "model", None)
    if model:
        kwargs["model"] = model

    result = run_motivation_pipeline(
        connection,
        user_data_dir=user_data_dir,
        output_dir=output_dir,
        on_progress=_progress_printer,
        **kwargs,
    )

    print(file=sys.stderr)
    json.dump(result, sys.stdout, indent=2, ensure_ascii=False)
    print()
    return 0
