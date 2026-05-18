"""CLI handler for ``workflow convert-letters-pdf``."""

from __future__ import annotations

import argparse
import json
import sys


def _progress_printer(current: int, total: int, name: str, status: str) -> None:
    """Print real-time progress to stderr."""
    if status == "start":
        print(f"Converting {total} letter(s) to PDF…", file=sys.stderr, flush=True)
        return
    tag = "OK" if status == "ok" else "ERROR"
    print(f"  [{current}/{total}] {tag}  {name}", file=sys.stderr, flush=True)


def handle_workflow_convert_letters_pdf(args: argparse.Namespace) -> int:
    """Convert existing Markdown letters to PDF."""
    from app.config import load_config
    from app.llm.letter_pdf import convert_letters_dir

    config = load_config(args.root_dir)
    letters_dir = config.paths.data_dir / "letters"

    if not letters_dir.exists():
        print(json.dumps({"status": "skipped", "reason": "no letters directory"}))
        return 0

    result = convert_letters_dir(letters_dir, on_progress=_progress_printer)

    print(file=sys.stderr)
    json.dump(result, sys.stdout, indent=2, ensure_ascii=False)
    print()
    return 0
