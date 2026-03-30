from __future__ import annotations

import subprocess
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent
WORKFLOW_COMMANDS = ("install", "bootstrap", "test", "validate")


def run_step(command_name: str) -> int:
    command = [sys.executable, "dev.py", command_name]
    print(f"Running: {sys.executable} dev.py {command_name}", flush=True)
    completed = subprocess.run(
        command,
        cwd=REPO_ROOT,
        check=False,
    )
    return int(completed.returncode)


def main() -> int:
    for command_name in WORKFLOW_COMMANDS:
        exit_code = run_step(command_name)
        if exit_code != 0:
            return exit_code
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
