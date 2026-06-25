"""Local self-hosted observability stack control helpers."""

from __future__ import annotations

import shutil
import subprocess
import os
import time
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).resolve().parents[3]
COMPOSE_FILE = REPO_ROOT / "infra" / "observability" / "docker-compose.yml"
STACK_SERVICES = (
    "litellm",
    "growthbook-mongo",
    "growthbook",
    "metabase",
    "promptfoo",
    "langfuse-postgres",
    "langfuse-clickhouse",
    "langfuse-redis",
    "langfuse-minio",
    "langfuse-web",
    "langfuse-worker",
    "openpanel-db",
    "openpanel-kv",
    "openpanel-clickhouse",
    "openpanel-api",
    "openpanel-dashboard",
    "openpanel-worker",
    "glitchtip-db",
    "glitchtip",
    "highlight-postgres",
    "highlight-zookeeper",
    "highlight-kafka",
    "highlight-redis",
    "highlight-clickhouse",
    "highlight-backend",
    "highlight-frontend",
)
WINDOWS_DOCKER_CANDIDATES = (
    Path("C:/Program Files/Docker/Docker/resources/bin/docker.exe"),
    Path("C:/Program Files/Docker/Docker/resources/bin/docker"),
)
WINDOWS_DOCKER_DESKTOP_CANDIDATES = (
    Path("C:/Program Files/Docker/Docker/Docker Desktop.exe"),
)


def _docker_command() -> list[str] | None:
    docker = shutil.which("docker")
    if not docker:
        for candidate in WINDOWS_DOCKER_CANDIDATES:
            if candidate.exists():
                docker = str(candidate)
                break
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


def _docker_desktop_command() -> str | None:
    for candidate in WINDOWS_DOCKER_DESKTOP_CANDIDATES:
        if candidate.exists():
            return str(candidate)
    return None


def _is_docker_daemon_error(message: str) -> bool:
    lowered = message.lower()
    return (
        "docker daemon is not running" in lowered
        or "docker desktop engine is not running" in lowered
        or "docker_engine" in lowered
        or "cannot connect to the docker daemon" in lowered
    )


def _docker_desktop_autostart_enabled() -> bool:
    value = os.environ.get("FASTJOBCRAWLER_DOCKER_DESKTOP_AUTOSTART", "1").strip().lower()
    return value not in {"0", "false", "no", "off"}


def _docker_start_timeout_seconds() -> float:
    raw_value = os.environ.get("FASTJOBCRAWLER_DOCKER_START_TIMEOUT_SECONDS", "45").strip()
    try:
        return max(0.0, float(raw_value))
    except ValueError:
        return 45.0


def _try_start_docker_desktop() -> bool:
    command = _docker_desktop_command()
    if not command or not _docker_desktop_autostart_enabled():
        return False

    kwargs: dict[str, Any] = {
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
    }
    if hasattr(subprocess, "CREATE_NO_WINDOW"):
        kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
    subprocess.Popen([command], **kwargs)
    return True


def _wait_for_docker_daemon(timeout_seconds: float) -> dict[str, Any]:
    deadline = time.monotonic() + timeout_seconds
    last_status = get_stack_status()
    while time.monotonic() < deadline:
        if last_status.get("status") != "error" or not _is_docker_daemon_error(
            str(last_status.get("message") or "")
        ):
            return last_status
        time.sleep(2)
        last_status = get_stack_status()
    return last_status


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
        message = (stderr or stdout or "Docker Compose status failed.").strip()
        status["status"] = "error"
        status["message"] = message
        if _is_docker_daemon_error(message):
            status["message"] = (
                "Docker CLI is installed, but the Docker Desktop engine is not running. "
                "Start Docker Desktop, then retry the stack start."
            )
        return status
    running = [line.strip() for line in stdout.splitlines() if line.strip()]
    missing = [service for service in STACK_SERVICES if service not in running]
    status["running"] = running
    status["missing"] = missing
    if not running:
        status["status"] = "ready"
        status["message"] = "Stack is not running."
    elif missing:
        status["status"] = "starting"
        status["message"] = "Stack is partially running; remaining services are starting."
    else:
        status["status"] = "running"
        status["message"] = "All stack services are running."
    return status


def start_stack() -> dict[str, Any]:
    """Start the local Docker Compose observability stack."""
    status = get_stack_status()
    if status["status"] == "blocked":
        return status
    if status["status"] == "error" and _is_docker_daemon_error(str(status.get("message") or "")):
        started = _try_start_docker_desktop()
        if not started:
            return {
                **status,
                "message": (
                    str(status.get("message") or "Docker daemon is not running.")
                    + " Docker Desktop auto-start is unavailable or disabled."
                ),
            }
        waited = _wait_for_docker_daemon(_docker_start_timeout_seconds())
        if waited.get("status") == "error":
            return {
                **waited,
                "message": (
                    "Docker Desktop was started, but the Docker engine is not ready yet. "
                    "Wait for Docker Desktop to finish starting, then retry."
                ),
            }
        status = waited
    if not COMPOSE_FILE.exists():
        return {
            **status,
            "status": "blocked",
            "message": "Observability docker-compose.yml is missing.",
        }
    code, stdout, stderr = _run_compose(["up", "-d", "--quiet-pull", "--no-color"], timeout=300)
    if code != 0:
        detail = _compact_compose_error(stderr or stdout)
        return {
            **status,
            "status": "error",
            "message": detail or "Docker Compose start failed.",
        }
    refreshed = get_stack_status()
    return {
        **refreshed,
        "message": refreshed.get("message") or "Stack start requested.",
    }


def _compact_compose_error(output: str) -> str:
    """Return a short operator message without Docker pull progress spam."""
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    if not lines:
        return ""
    interesting = [
        line
        for line in lines
        if any(
            token in line.lower()
            for token in (
                "error",
                "failed",
                "denied",
                "not found",
                "cannot",
                "invalid",
                "unavailable",
                "timeout",
            )
        )
    ]
    selected = interesting or lines[-3:]
    return " ".join(selected[:3])[:600]
