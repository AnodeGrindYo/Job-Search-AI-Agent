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
UI_DIR = REPO_ROOT / "ui"
UI_PACKAGE_JSON = UI_DIR / "package.json"
UI_NODE_MODULES_DIR = UI_DIR / "node_modules"
UI_LOCKFILE = UI_DIR / "package-lock.json"
UI_NODEENV_DIR = WORK_DIR / "nodeenv"
UI_NODE_VERSION = "22.14.0"
PYTHON_CONSTRAINTS_FILE = REPO_ROOT / "requirements-lock.txt"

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
    validate_parser.add_argument(
        "--skip-tests",
        action="store_true",
        default=False,
        help=(
            "Skip unittest discovery inside validation. Use only after "
            "`python dev.py test` has already run on the same repository state."
        ),
    )
    validate_parser.set_defaults(handler=handle_validate)

    serve_parser = subparsers.add_parser(
        "serve",
        help="Build the local desktop UI if needed, bootstrap runtime state, and start the local host UI/API.",
    )
    serve_parser.add_argument(
        "--root-dir",
        type=Path,
        default=None,
        help="Override the root directory used for runtime paths.",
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
    serve_parser.set_defaults(handler=handle_serve)

    return parser


def load_repo_dotenv(path: Path = REPO_ROOT / ".env") -> None:
    """Load simple KEY=VALUE entries without overriding the process environment."""
    if not path.exists():
        return

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if not key or key in os.environ:
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        os.environ[key] = value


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


def run_command_in_dir(
    command: Sequence[str],
    env: Mapping[str, str],
    cwd: Path,
) -> int:
    return subprocess.run(
        command,
        cwd=cwd,
        check=False,
        env=dict(env),
    ).returncode


def ensure_pip_available() -> int:
    if importlib.util.find_spec("pip") is not None:
        return 0

    ensurepip_command = [sys.executable, "-m", "ensurepip", "--upgrade"]
    return run_command(ensurepip_command, build_repo_temp_env())


def ensure_python_module_available(
    module_name: str,
    package_name: str | None = None,
) -> int:
    if importlib.util.find_spec(module_name) is not None:
        return 0

    target = package_name or module_name
    install_command = [sys.executable, "-m", "pip", "install", target]
    return run_command(install_command, build_repo_temp_env())


def _node_bin_dir() -> Path:
    if os.name == "nt":
        return UI_NODEENV_DIR / "Scripts"
    return UI_NODEENV_DIR / "bin"


def _system_node_path() -> str | None:
    """Return system node path if version >= 22, else None."""
    node = shutil.which("node")
    if not node:
        return None
    try:
        result = subprocess.run(
            [node, "--version"], capture_output=True, text=True, timeout=5
        )
        if result.returncode == 0:
            major = int(result.stdout.strip().lstrip("v").split(".")[0])
            if major >= 22:
                return node
    except Exception:  # noqa: BLE001
        pass
    return None


def _node_executable() -> Path:
    nodeenv_path = _node_bin_dir() / ("node.exe" if os.name == "nt" else "node")
    if nodeenv_path.exists():
        return nodeenv_path
    system_node = _system_node_path()
    if system_node:
        return Path(system_node)
    return nodeenv_path


def _npm_executable() -> Path:
    nodeenv_npm = _node_bin_dir() / ("npm.cmd" if os.name == "nt" else "npm")
    if nodeenv_npm.exists():
        return nodeenv_npm
    system_npm = shutil.which("npm")
    if system_npm:
        return Path(system_npm)
    return nodeenv_npm


def ensure_ui_runtime() -> int:
    if not UI_PACKAGE_JSON.exists():
        return 0

    # Prefer system Node.js >= 22 to avoid downloading a prebuilt binary
    if _system_node_path() is not None:
        return 0

    module_exit_code = ensure_python_module_available("nodeenv")
    if module_exit_code != 0:
        return module_exit_code

    node_path = _node_executable()
    npm_path = _npm_executable()
    if node_path.exists() and npm_path.exists():
        return 0

    if UI_NODEENV_DIR.exists():
        remove_tree(UI_NODEENV_DIR)

    command = [
        sys.executable,
        "-m",
        "nodeenv",
        "--prebuilt",
        f"--node={UI_NODE_VERSION}",
        str(UI_NODEENV_DIR),
    ]
    return run_command(command, build_repo_temp_env())


def build_ui_env() -> dict[str, str]:
    env = build_repo_temp_env()
    node_bin_dir = _node_bin_dir()
    existing_path = env.get("PATH", "")
    env["PATH"] = f"{node_bin_dir}{os.pathsep}{existing_path}"
    npm_cache_dir = ensure_work_dir(WORK_DIR / "npm-cache")
    env["NPM_CONFIG_CACHE"] = str(npm_cache_dir)
    env["npm_config_cache"] = str(npm_cache_dir)
    return env


def ensure_ui_dependencies_installed() -> int:
    if not UI_PACKAGE_JSON.exists():
        return 0

    runtime_exit_code = ensure_ui_runtime()
    if runtime_exit_code != 0:
        return runtime_exit_code

    npm_executable = _npm_executable()
    env = build_ui_env()
    command: list[str]
    if UI_LOCKFILE.exists():
        command = [str(npm_executable), "ci"]
    else:
        command = [str(npm_executable), "install"]
    return run_command_in_dir(command, env, UI_DIR)


def run_ui_build() -> int:
    if not UI_PACKAGE_JSON.exists():
        return 0

    runtime_exit_code = ensure_ui_runtime()
    if runtime_exit_code != 0:
        return runtime_exit_code

    if not UI_NODE_MODULES_DIR.exists():
        install_exit_code = ensure_ui_dependencies_installed()
        if install_exit_code != 0:
            return install_exit_code

    command = [str(_npm_executable()), "run", "build"]
    return run_command_in_dir(command, build_ui_env(), UI_DIR)


def handle_install(args: argparse.Namespace) -> int:
    del args
    pip_exit_code = ensure_pip_available()
    if pip_exit_code != 0:
        return pip_exit_code

    command = [sys.executable, "-m", "pip", "install"]
    if PYTHON_CONSTRAINTS_FILE.exists():
        command.extend(["--constraint", str(PYTHON_CONSTRAINTS_FILE)])
    command.extend(["-e", "."])
    install_exit_code = run_command(command, build_repo_temp_env())
    if install_exit_code != 0:
        return install_exit_code

    return ensure_ui_dependencies_installed()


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


def run_tracking_governance_check() -> int:
    command = [sys.executable, "scripts/validate_tracking_governance.py"]
    return run_command(command, build_test_env())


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
    governance_exit_code = run_tracking_governance_check()
    if governance_exit_code != 0:
        return governance_exit_code

    if not getattr(args, "skip_tests", False):
        test_exit_code = run_test_command()
        if test_exit_code != 0:
            return test_exit_code

    ui_build_exit_code = run_ui_build()
    if ui_build_exit_code != 0:
        return ui_build_exit_code

    try:
        run_validation_smoke_check()
    except Exception as exc:  # pragma: no cover - exercised through exit path
        print(f"Validation smoke check failed: {exc}", file=sys.stderr)
        return 1

    print("Validation smoke check completed.")
    return 0


def handle_serve(args: argparse.Namespace) -> int:
    load_repo_dotenv()

    ui_build_exit_code = run_ui_build()
    if ui_build_exit_code != 0:
        return ui_build_exit_code

    target_root = args.root_dir.resolve() if args.root_dir is not None else REPO_ROOT
    runtime_config = load_config(target_root)
    bootstrap_from_config(runtime_config)
    maybe_start_observability_stack()

    from app.cli.serve import handle_serve as cli_handle_serve

    args.root_dir = target_root
    return cli_handle_serve(args)


def maybe_start_observability_stack() -> None:
    """Best-effort local observability startup for the desktop server."""
    enabled = os.environ.get("FASTJOBCRAWLER_OBSERVABILITY_STACK_AUTOSTART", "1").strip().lower()
    if enabled in {"0", "false", "no", "off"}:
        return

    try:
        from app.llm_observability.stack_manager import start_stack

        status = start_stack()
    except Exception as exc:  # noqa: BLE001
        print(f"Observability stack auto-start skipped: {exc}", file=sys.stderr)
        return

    state = str(status.get("status") or "unknown")
    message = str(status.get("message") or "no detail")
    if state in {"running", "ready"}:
        print(f"Observability stack: {state}. {message}")
    else:
        print(f"Observability stack: {state}. {message}", file=sys.stderr)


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
