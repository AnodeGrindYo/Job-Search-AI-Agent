"""Local self-hosted observability stack control helpers."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).resolve().parents[3]
COMPOSE_FILE = REPO_ROOT / "infra" / "observability" / "docker-compose.yml"
STACK_SERVICES = ("litellm", "growthbook", "metabase", "promptfoo")


def _docker_command() -> list[str] | None:
    docker = shutil.which("docker")
    if not docker:
        return None
    return [docker, "compose"]


def _run_compose(args: list[str], *, timeout: int = 60) -> tuple[int, str, str]:
    base = _docker_command()
    if base is None:
        return 127, "", "Docker is not installed or not available in PATH."
    command = [*base, "-f", str(COMPOSE_FILE), *args]
    try:
        result = subprocess.run(
            command,
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        stdout = exc.stdout if isinstance(exc.stdout, str) else ""
        stderr = exc.stderr if isinstance(exc.stderr, str) else ""
        return 124, stdout, stderr or "Docker Compose command timed out."
    return result.returncode, result.stdout, result.stderr


def get_stack_status() -> dict[str, Any]:
    """Return local stack readiness without starting anything."""
    docker_available = _docker_command() is not None
    status: dict[str, Any] = {
        "docker_available": docker_available,
        "compose_file": str(COMPOSE_FILE),
        "compose_file_exists": COMPOSE_FILE.exists(),
        "services": list(STACK_SERVICES),
        "running": [],
        "status": "blocked" if not docker_available else "ready",
        "message": (
            "Docker is not installed or not available in PATH."
            if not docker_available
            else "Docker is available; the local observability stack can be started."
        ),
    }
    if not docker_available or not COMPOSE_FILE.exists():
        return status
    code, stdout, stderr = _run_compose(["ps", "--services", "--filter", "status=running"], timeout=20)
    if code != 0:
        status["status"] = "error"
        status["message"] = (stderr or stdout or "Docker Compose status failed.").strip()
        return status
    running = [line.strip() for line in stdout.splitlines() if line.strip()]
    status["running"] = running
    status["status"] = "running" if running else "ready"
    status["message"] = "Stack services are running." if running else "Stack is not running."
    return status


def start_stack() -> dict[str, Any]:
    """Start the local Docker Compose observability stack."""
    status = get_stack_status()
    if status["status"] == "blocked":
        return status
    if not COMPOSE_FILE.exists():
        return {
            **status,
            "status": "blocked",
            "message": "Observability docker-compose.yml is missing.",
        }
    code, stdout, stderr = _run_compose(["up", "-d"], timeout=180)
    if code != 0:
        return {
            **status,
            "status": "error",
            "message": (stderr or stdout or "Docker Compose start failed.").strip(),
        }
    refreshed = get_stack_status()
    return {
        **refreshed,
        "message": refreshed.get("message") or "Stack start requested.",
    }
