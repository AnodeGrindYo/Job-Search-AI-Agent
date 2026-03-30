from __future__ import annotations

import argparse
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Mapping, Sequence


REPO_ROOT = Path(__file__).resolve().parent
SRC_DIR = REPO_ROOT / "src"
WORK_DIR = REPO_ROOT / ".tmp"
REPO_TEMP_DIR = WORK_DIR / "temp"
VALIDATION_SMOKE_ROOT = WORK_DIR / "validate-bootstrap"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from app.config import load_config
from app.db import bootstrap_from_config


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python dev.py",
        description="Repository-native developer workflow commands.",
    )
    subparsers = parser.add_subparsers(dest="command")

    bootstrap_parser = subparsers.add_parser(
        "bootstrap",
        help="Create the local runtime directory and SQLite database.",
    )
    bootstrap_parser.add_argument(
        "--root-dir",
        type=Path,
        default=None,
        help="Override the root directory used for runtime paths.",
    )
    bootstrap_parser.set_defaults(handler=handle_bootstrap)

    install_parser = subparsers.add_parser(
        "install",
        help="Install the repository in editable mode using repo-local temp directories.",
    )
    install_parser.set_defaults(handler=handle_install)

    test_parser = subparsers.add_parser(
        "test",
        help="Run the current automated test suite.",
    )
    test_parser.set_defaults(handler=handle_test)

    validate_parser = subparsers.add_parser(
        "validate",
        help="Run the current repository validation commands.",
    )
    validate_parser.set_defaults(handler=handle_validate)

    return parser


def handle_bootstrap(args: argparse.Namespace) -> int:
    target_root = args.root_dir.resolve() if args.root_dir is not None else REPO_ROOT
    config = load_config(target_root)
    sqlite_path = bootstrap_from_config(config)

    print("Bootstrap complete.")
    print(f"Root directory: {config.paths.root_dir}")
    print(f"SQLite database: {sqlite_path}")
    return 0


def ensure_work_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def build_repo_temp_env(base_env: Mapping[str, str] | None = None) -> dict[str, str]:
    env = os.environ.copy() if base_env is None else dict(base_env)
    repo_temp = str(ensure_work_dir(REPO_TEMP_DIR))
    env["TEMP"] = repo_temp
    env["TMP"] = repo_temp
    env["TMPDIR"] = repo_temp
    return env


def apply_repo_temp_environment() -> Path:
    repo_temp_env = build_repo_temp_env(os.environ)
    os.environ["TEMP"] = repo_temp_env["TEMP"]
    os.environ["TMP"] = repo_temp_env["TMP"]
    os.environ["TMPDIR"] = repo_temp_env["TMPDIR"]
    tempfile.tempdir = None
    return Path(repo_temp_env["TEMP"])


def build_test_env() -> dict[str, str]:
    env = build_repo_temp_env()
    existing_pythonpath = env.get("PYTHONPATH")

    if existing_pythonpath:
        env["PYTHONPATH"] = f"{SRC_DIR}{os.pathsep}{existing_pythonpath}"
    else:
        env["PYTHONPATH"] = str(SRC_DIR)

    return env


def run_command(command: Sequence[str], env: Mapping[str, str]) -> int:
    return subprocess.run(
        command,
        cwd=REPO_ROOT,
        check=False,
        env=dict(env),
    ).returncode


def ensure_pip_available() -> int:
    if importlib.util.find_spec("pip") is not None:
        return 0

    ensurepip_command = [sys.executable, "-m", "ensurepip", "--upgrade"]
    return run_command(ensurepip_command, build_repo_temp_env())


def handle_install(args: argparse.Namespace) -> int:
    del args
    pip_exit_code = ensure_pip_available()
    if pip_exit_code != 0:
        return pip_exit_code

    command = [sys.executable, "-m", "pip", "install", "-e", "."]
    return run_command(command, build_repo_temp_env())


def run_test_command() -> int:
    command = [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"]
    return run_command(command, build_test_env())


def handle_test(args: argparse.Namespace) -> int:
    del args
    return run_test_command()


def remove_tree(target: Path, retries: int = 20, delay_seconds: float = 0.25) -> None:
    for _ in range(retries):
        if not target.exists():
            return

        shutil.rmtree(target, ignore_errors=True)
        if not target.exists():
            return

        time.sleep(delay_seconds)

    if target.exists():
        raise RuntimeError(f"failed to clean temporary directory {target}")


def run_validation_smoke_check() -> None:
    smoke_root = VALIDATION_SMOKE_ROOT

    remove_tree(smoke_root)

    try:
        config = load_config(smoke_root)
        sqlite_path = bootstrap_from_config(config)
        if not sqlite_path.exists():
            raise RuntimeError(f"bootstrap did not create {sqlite_path}")
    finally:
        remove_tree(smoke_root)


def handle_validate(args: argparse.Namespace) -> int:
    del args

    test_exit_code = run_test_command()
    if test_exit_code != 0:
        return test_exit_code

    try:
        run_validation_smoke_check()
    except Exception as exc:  # pragma: no cover - exercised through exit path
        print(f"Validation smoke check failed: {exc}", file=sys.stderr)
        return 1

    print("Validation smoke check completed.")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    apply_repo_temp_environment()
    parser = build_parser()
    args = parser.parse_args(argv)

    handler = getattr(args, "handler", None)
    if handler is None:
        parser.print_help()
        return 0

    return handler(args)


if __name__ == "__main__":
    raise SystemExit(main())
