from __future__ import annotations

import threading
from pathlib import Path
from typing import Any

from app.workers.continuous import (
    _STEP_NAMES,
    _get_step_fn,
    _run_step_sheets_sync,
    WorkerConfig,
    is_stop_requested,
    read_lock,
    request_stop,
    run_worker,
)

SUPPORTED_WORKFLOW_STEPS = tuple(_STEP_NAMES)


class WorkflowController:
    def __init__(
        self,
        *,
        data_dir: Path,
        sqlite_path: Path,
    ) -> None:
        self._data_dir = data_dir
        self._sqlite_path = sqlite_path
        self._lock = threading.RLock()
        self._thread: threading.Thread | None = None
        self._last_result: dict[str, Any] | None = None
        self._worker_runner = run_worker

    def start(self, config: WorkerConfig) -> dict[str, Any]:
        with self._lock:
            thread_alive = self._thread is not None and self._thread.is_alive()
            lock_info = read_lock(self._data_dir)
            if thread_alive or lock_info is not None:
                return {
                    "status": "rejected",
                    "reason": "worker_already_running",
                    "lock_info": lock_info,
                }

            thread = threading.Thread(
                target=self._run_background_worker,
                args=(config,),
                name="fastjobcrawler-workflow",
                daemon=True,
            )
            self._thread = thread
            self._last_result = None
            thread.start()
            return {
                "status": "starting",
                "mode": config.mode,
                "dry_run": config.dry_run,
                "thread_name": thread.name,
            }

    def stop(self) -> dict[str, Any]:
        lock_info = read_lock(self._data_dir)
        if lock_info is None:
            return {"status": "no_worker", "reason": "no worker lock found"}

        if is_stop_requested(self._data_dir):
            return {"status": "already_requested", "lock_info": lock_info}

        request_stop(self._data_dir)
        return {"status": "stop_requested", "lock_info": lock_info}

    def pause(self) -> dict[str, Any]:
        lock_info = read_lock(self._data_dir)
        if lock_info is None:
            return {"status": "no_worker", "reason": "no worker lock found"}

        if is_stop_requested(self._data_dir):
            return {"status": "already_requested", "lock_info": lock_info}

        request_stop(self._data_dir)
        return {"status": "pause_requested", "lock_info": lock_info}

    def resume(self, config: WorkerConfig) -> dict[str, Any]:
        return self.start(config)

    def run_step(self, connection: Any, *, step_name: str, config: WorkerConfig) -> dict[str, Any]:
        lock_info = read_lock(self._data_dir)
        if lock_info is not None:
            return {
                "status": "rejected",
                "reason": "worker_already_running",
                "lock_info": lock_info,
            }

        if step_name not in SUPPORTED_WORKFLOW_STEPS:
            return {
                "status": "invalid_step",
                "reason": f"Unsupported workflow step: {step_name}",
                "supported_steps": list(SUPPORTED_WORKFLOW_STEPS),
            }

        try:
            if step_name == "sheets_sync":
                result = _run_step_sheets_sync(connection, config)
            else:
                step_fn = _get_step_fn(step_name)
                result = step_fn(connection, config.budget, config.dry_run)
            return {
                "status": "ok",
                "step_name": step_name,
                "dry_run": config.dry_run,
                "result": result,
            }
        except Exception as exc:
            return {
                "status": "error",
                "step_name": step_name,
                "dry_run": config.dry_run,
                "error": str(exc),
            }

    def current_thread_name(self) -> str | None:
        with self._lock:
            if self._thread is None:
                return None
            return self._thread.name

    def last_result(self) -> dict[str, Any] | None:
        with self._lock:
            if self._last_result is None:
                return None
            return dict(self._last_result)

    def _run_background_worker(self, config: WorkerConfig) -> None:
        try:
            result = self._worker_runner(
                self._data_dir,
                self._sqlite_path,
                config,
            )
        except Exception as exc:
            result = {"status": "error", "reason": str(exc)}

        with self._lock:
            self._last_result = result
            self._thread = None
