from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Sequence

from app.config import load_config, serialize_config
from app.db import bootstrap_from_config


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fastjobcrawler",
        description="Repository bootstrap CLI for the local-first job prospecting system.",
    )
    parser.add_argument(
        "--root-dir",
        type=Path,
        default=None,
        help="Override the project root used for config and runtime paths.",
    )

    subparsers = parser.add_subparsers(dest="command")

    config_parser = subparsers.add_parser("config", help="Inspect resolved configuration.")
    config_subparsers = config_parser.add_subparsers(dest="config_command")
    config_show = config_subparsers.add_parser("show", help="Print the resolved configuration.")
    config_show.set_defaults(handler=handle_config_show)

    db_parser = subparsers.add_parser("db", help="Database maintenance commands.")
    db_subparsers = db_parser.add_subparsers(dest="db_command")
    db_init = db_subparsers.add_parser("init", help="Create the local SQLite database if needed.")
    db_init.set_defaults(handler=handle_db_init)

    return parser


def handle_config_show(args: argparse.Namespace) -> int:
    config = load_config(args.root_dir)
    print(json.dumps(serialize_config(config), indent=2, sort_keys=True))
    return 0


def handle_db_init(args: argparse.Namespace) -> int:
    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    print(f"Initialized SQLite database at {sqlite_path}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    handler = getattr(args, "handler", None)
    if handler is None:
        parser.print_help()
        return 0

    return handler(args)


if __name__ == "__main__":
    raise SystemExit(main())
