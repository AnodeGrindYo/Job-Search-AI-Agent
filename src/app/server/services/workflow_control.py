from __future__ import annotations

import threading
from pathlib import Path
from typing import Any

from app.db.persistence.workflow_runs import (
    count_active_workflow_runs,
    create_workflow_run,
    request_workflow_run_cancel,
)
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
MAX_ACTIVE_RUNS_PER_USER = 1


class WorkflowController:
    def __init__(
        self,
        *,
        data_dir: Path,
        sqlite_path: Path,
        max_active_runs_per_user: int = MAX_ACTIVE_RUNS_PER_USER,
    ) -> None:
        if max_active_runs_per_user < 1:
            raise ValueError("max_active_runs_per_user must be at least 1")
        self._data_dir = data_dir
        self._sqlite_path = sqlite_path
        self._max_active_runs_per_user = max_active_runs_per_user
        self._lock = threading.RLock()
        self._threads: dict[int, threading.Thread] = {}
        self._last_result: dict[str, Any] | None = None
        self._worker_runner = run_worker

    def start(
        self,
        config: WorkerConfig,
        *,
        connection: Any | None = None,
        limits_json: str | None = None,
        consent_snapshot_json: str | None = None,
        retry_of_run_id: int | None = None,
        resume_of_run_id: int | None = None,
    ) -> dict[str, Any]:
        with self._lock:
            thread = self._threads.get(config.user_id)
            thread_alive = thread is not None and thread.is_alive()
            lock_info = read_lock(self._data_dir, user_id=config.user_id)
            if thread_alive or lock_info is not None:
                return {
                    "status": "rejected",
                    "reason": "user_worker_already_running",
                    "lock_info": lock_info,
                    "user_id": config.user_id,
                }

            if connection is not None:
                active_runs = count_active_workflow_runs(
                    connection,
                    user_id=config.user_id,
                    workflow_name="continuous-worker",
                )
                if active_runs >= self._max_active_runs_per_user:
                    return {
                        "status": "rejected",
                        "reason": "user_active_run_limit_reached",
                        "active_runs": active_runs,
                        "max_active_runs": self._max_active_runs_per_user,
                        "user_id": config.user_id,
                    }
                run = create_workflow_run(
                    connection,
                    user_id=config.user_id,
                    workspace_id=config.workspace_id,
                    workflow_name="continuous-worker",
                    triggered_by="api",
                    dry_run=config.dry_run,
                    status="queued",
                    mode=config.mode,
                    limits_json=limits_json,
                    consent_snapshot_json=consent_snapshot_json,
                    retry_of_run_id=retry_of_run_id,
                    resume_of_run_id=resume_of_run_id,
                )
                connection.commit()
                config.initial_run_id = run.id

            thread = threading.Thread(
                target=self._run_background_worker,
                args=(config,),
                name=(
                    "fastjobcrawler-workflow"
                    if config.user_id == 1
                    else f"fastjobcrawler-workflow-user-{config.user_id}"
                ),
                daemon=True,
            )
            self._threads[config.user_id] = thread
            self._last_result = None
            thread.start()
            return {
                "status": "starting",
                "mode": config.mode,
                "dry_run": config.dry_run,
                "user_id": config.user_id,
                "workspace_id": config.workspace_id,
                "run_id": config.initial_run_id,
                "thread_name": thread.name,
            }

    def stop(self, *, user_id: int, connection: Any | None = None) -> dict[str, Any]:
        lock_info = read_lock(self._data_dir, user_id=user_id)
        if lock_info is None:
            return {"status": "no_worker", "reason": "no worker lock found"}

        if is_stop_requested(self._data_dir, user_id=user_id):
            return {"status": "already_requested", "lock_info": lock_info}

        request_stop(self._data_dir, user_id=user_id)
        if connection is not None and isinstance(lock_info, dict) and lock_info.get("run_id"):
            try:
                request_workflow_run_cancel(connection, int(lock_info["run_id"]), user_id=user_id)
                connection.commit()
            except Exception:
                connection.rollback()
        return {"status": "stop_requested", "lock_info": lock_info}

    def pause(self, *, user_id: int, connection: Any | None = None) -> dict[str, Any]:
        lock_info = read_lock(self._data_dir, user_id=user_id)
        if lock_info is None:
            return {"status": "no_worker", "reason": "no worker lock found"}

        if is_stop_requested(self._data_dir, user_id=user_id):
            return {"status": "already_requested", "lock_info": lock_info}

        request_stop(self._data_dir, user_id=user_id)
        if connection is not None and isinstance(lock_info, dict) and lock_info.get("run_id"):
            try:
                request_workflow_run_cancel(connection, int(lock_info["run_id"]), user_id=user_id)
                connection.commit()
            except Exception:
                connection.rollback()
        return {"status": "pause_requested", "lock_info": lock_info}

    def resume(
        self,
        config: WorkerConfig,
        *,
        connection: Any | None = None,
        limits_json: str | None = None,
        consent_snapshot_json: str | None = None,
        resume_of_run_id: int | None = None,
    ) -> dict[str, Any]:
        return self.start(
            config,
            connection=connection,
            limits_json=limits_json,
            consent_snapshot_json=consent_snapshot_json,
            resume_of_run_id=resume_of_run_id,
        )

    def run_step(self, connection: Any, *, step_name: str, config: WorkerConfig) -> dict[str, Any]:
        lock_info = read_lock(self._data_dir, user_id=config.user_id)
        if lock_info is not None:
            return {
                "status": "rejected",
                "reason": "user_worker_already_running",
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
            for thread in self._threads.values():
                if thread.is_alive():
                    return thread.name
            return None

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
            self._threads.pop(config.user_id, None)
