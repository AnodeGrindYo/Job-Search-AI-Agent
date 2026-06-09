from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass

from ._common import fetch_optional_single


WORKFLOW_RUN_COLUMNS = (
    "id",
    "user_id",
    "workspace_id",
    "workflow_name",
    "status",
    "mode",
    "started_at",
    "queued_at",
    "claimed_at",
    "finished_at",
    "cancel_requested_at",
    "duration_seconds",
    "triggered_by",
    "dry_run",
    "limits_json",
    "consent_snapshot_json",
    "summary_json",
    "artifact_links_json",
    "error_message",
    "retry_of_run_id",
    "resume_of_run_id",
)

WORKFLOW_RUN_SELECT = ", ".join(WORKFLOW_RUN_COLUMNS)

WORKFLOW_RUN_STEP_COLUMNS = (
    "id",
    "workflow_run_id",
    "user_id",
    "workspace_id",
    "step_name",
    "status",
    "started_at",
    "finished_at",
    "duration_seconds",
    "progress_json",
    "summary_json",
    "artifact_links_json",
    "error_message",
)

WORKFLOW_RUN_STEP_SELECT = ", ".join(WORKFLOW_RUN_STEP_COLUMNS)


@dataclass(frozen=True, slots=True)
class WorkflowRunRecord:
    id: int
    user_id: int
    workspace_id: str
    workflow_name: str
    status: str
    mode: str
    started_at: str
    queued_at: str | None
    claimed_at: str | None
    finished_at: str | None
    cancel_requested_at: str | None
    duration_seconds: float | None
    triggered_by: str
    dry_run: int
    limits_json: str | None
    consent_snapshot_json: str | None
    summary_json: str | None
    artifact_links_json: str | None
    error_message: str | None
    retry_of_run_id: int | None
    resume_of_run_id: int | None

    @classmethod
    def from_row(cls, row: tuple[object, ...]) -> WorkflowRunRecord:
        return cls(
            id=row[0],
            user_id=int(row[1]) if row[1] is not None else 1,
            workspace_id=str(row[2] or "default"),
            workflow_name=row[3],
            status=row[4],
            mode=str(row[5] or "once"),
            started_at=row[6],
            queued_at=row[7],
            claimed_at=row[8],
            finished_at=row[9],
            cancel_requested_at=row[10],
            duration_seconds=row[11],
            triggered_by=row[12],
            dry_run=row[13],
            limits_json=row[14],
            consent_snapshot_json=row[15],
            summary_json=row[16],
            artifact_links_json=row[17],
            error_message=row[18],
            retry_of_run_id=row[19],
            resume_of_run_id=row[20],
        )


@dataclass(frozen=True, slots=True)
class WorkflowRunStepRecord:
    id: int
    workflow_run_id: int
    user_id: int
    workspace_id: str
    step_name: str
    status: str
    started_at: str
    finished_at: str | None
    duration_seconds: float | None
    progress_json: str | None
    summary_json: str | None
    artifact_links_json: str | None
    error_message: str | None

    @classmethod
    def from_row(cls, row: tuple[object, ...]) -> WorkflowRunStepRecord:
        return cls(
            id=row[0],
            workflow_run_id=row[1],
            user_id=int(row[2]) if row[2] is not None else 1,
            workspace_id=str(row[3] or "default"),
            step_name=row[4],
            status=row[5],
            started_at=row[6],
            finished_at=row[7],
            duration_seconds=row[8],
            progress_json=row[9],
            summary_json=row[10],
            artifact_links_json=row[11],
            error_message=row[12],
        )


def create_workflow_run(
    connection: sqlite3.Connection,
    *,
    user_id: int = 1,
    workspace_id: str = "default",
    workflow_name: str,
    triggered_by: str = "cli",
    dry_run: bool = False,
    status: str = "running",
    mode: str = "once",
    limits_json: str | None = None,
    consent_snapshot_json: str | None = None,
    artifact_links_json: str | None = None,
    retry_of_run_id: int | None = None,
    resume_of_run_id: int | None = None,
    started_at: str | None = None,
) -> WorkflowRunRecord:
    if started_at is not None:
        cursor = connection.execute(
            f"INSERT INTO workflow_runs (user_id, workspace_id, workflow_name, status,"
            f" mode, triggered_by, dry_run, started_at, queued_at, limits_json,"
            f" consent_snapshot_json, artifact_links_json, retry_of_run_id, resume_of_run_id)"
            f" VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
            f" RETURNING {WORKFLOW_RUN_SELECT};",
            (
                user_id,
                workspace_id,
                workflow_name,
                status,
                mode,
                triggered_by,
                1 if dry_run else 0,
                started_at,
                started_at if status == "queued" else None,
                limits_json,
                consent_snapshot_json,
                artifact_links_json,
                retry_of_run_id,
                resume_of_run_id,
            ),
        )
    else:
        cursor = connection.execute(
            f"INSERT INTO workflow_runs (user_id, workspace_id, workflow_name, status,"
            f" mode, triggered_by, dry_run, queued_at, limits_json,"
            f" consent_snapshot_json, artifact_links_json, retry_of_run_id, resume_of_run_id)"
            f" VALUES (?, ?, ?, ?, ?, ?, ?, CASE WHEN ? = 'queued' THEN CURRENT_TIMESTAMP ELSE NULL END,"
            f" ?, ?, ?, ?, ?)"
            f" RETURNING {WORKFLOW_RUN_SELECT};",
            (
                user_id,
                workspace_id,
                workflow_name,
                status,
                mode,
                triggered_by,
                1 if dry_run else 0,
                status,
                limits_json,
                consent_snapshot_json,
                artifact_links_json,
                retry_of_run_id,
                resume_of_run_id,
            ),
        )
    row = cursor.fetchone()
    return WorkflowRunRecord.from_row(row)


def claim_workflow_run(
    connection: sqlite3.Connection,
    workflow_run_id: int,
    *,
    user_id: int,
    status: str = "running",
    claimed_at: str | None = None,
) -> WorkflowRunRecord:
    if claimed_at is not None:
        cursor = connection.execute(
            f"UPDATE workflow_runs"
            f" SET status = ?, claimed_at = ?, started_at = COALESCE(started_at, ?)"
            f" WHERE id = ? AND user_id = ?"
            f" RETURNING {WORKFLOW_RUN_SELECT};",
            (status, claimed_at, claimed_at, workflow_run_id, user_id),
        )
    else:
        cursor = connection.execute(
            f"UPDATE workflow_runs"
            f" SET status = ?, claimed_at = CURRENT_TIMESTAMP,"
            f" started_at = COALESCE(started_at, CURRENT_TIMESTAMP)"
            f" WHERE id = ? AND user_id = ?"
            f" RETURNING {WORKFLOW_RUN_SELECT};",
            (status, workflow_run_id, user_id),
        )
    row = cursor.fetchone()
    if row is None:
        raise RuntimeError(f"workflow run id={workflow_run_id} not found for user_id={user_id}")
    return WorkflowRunRecord.from_row(row)


def request_workflow_run_cancel(
    connection: sqlite3.Connection,
    workflow_run_id: int,
    *,
    user_id: int,
    cancel_requested_at: str | None = None,
) -> WorkflowRunRecord:
    if cancel_requested_at is not None:
        cursor = connection.execute(
            f"UPDATE workflow_runs"
            f" SET cancel_requested_at = ?, status = CASE WHEN status = 'queued' THEN 'cancel_requested' ELSE status END"
            f" WHERE id = ? AND user_id = ?"
            f" RETURNING {WORKFLOW_RUN_SELECT};",
            (cancel_requested_at, workflow_run_id, user_id),
        )
    else:
        cursor = connection.execute(
            f"UPDATE workflow_runs"
            f" SET cancel_requested_at = CURRENT_TIMESTAMP,"
            f" status = CASE WHEN status = 'queued' THEN 'cancel_requested' ELSE status END"
            f" WHERE id = ? AND user_id = ?"
            f" RETURNING {WORKFLOW_RUN_SELECT};",
            (workflow_run_id, user_id),
        )
    row = cursor.fetchone()
    if row is None:
        raise RuntimeError(f"workflow run id={workflow_run_id} not found for user_id={user_id}")
    return WorkflowRunRecord.from_row(row)


def count_active_workflow_runs(
    connection: sqlite3.Connection,
    *,
    user_id: int,
    workflow_name: str | None = None,
) -> int:
    clauses = ["user_id = ?", "status IN ('queued', 'running', 'cancel_requested')"]
    params: list[object] = [user_id]
    if workflow_name is not None:
        clauses.append("workflow_name = ?")
        params.append(workflow_name)
    row = connection.execute(
        f"SELECT COUNT(*) FROM workflow_runs WHERE {' AND '.join(clauses)};",
        tuple(params),
    ).fetchone()
    return int(row[0]) if row is not None else 0


def finish_workflow_run(
    connection: sqlite3.Connection,
    workflow_run_id: int,
    *,
    status: str,
    finished_at: str | None = None,
    duration_seconds: float | None = None,
    summary_json: str | None = None,
    error_message: str | None = None,
) -> WorkflowRunRecord:
    if finished_at is not None:
        cursor = connection.execute(
            f"UPDATE workflow_runs"
            f" SET status = ?, finished_at = ?, duration_seconds = ?,"
            f" summary_json = ?, error_message = ?"
            f" WHERE id = ?"
            f" RETURNING {WORKFLOW_RUN_SELECT};",
            (status, finished_at, duration_seconds, summary_json, error_message, workflow_run_id),
        )
    else:
        cursor = connection.execute(
            f"UPDATE workflow_runs"
            f" SET status = ?, finished_at = CURRENT_TIMESTAMP, duration_seconds = ?,"
            f" summary_json = ?, error_message = ?"
            f" WHERE id = ?"
            f" RETURNING {WORKFLOW_RUN_SELECT};",
            (status, duration_seconds, summary_json, error_message, workflow_run_id),
        )
    row = cursor.fetchone()
    if row is None:
        raise RuntimeError(f"workflow run id={workflow_run_id} not found")
    return WorkflowRunRecord.from_row(row)


def create_workflow_run_step(
    connection: sqlite3.Connection,
    *,
    workflow_run_id: int,
    step_name: str,
    user_id: int | None = None,
    workspace_id: str | None = None,
    started_at: str | None = None,
) -> WorkflowRunStepRecord:
    if user_id is None or workspace_id is None:
        owner_row = connection.execute(
            "SELECT user_id, workspace_id FROM workflow_runs WHERE id = ?;",
            (workflow_run_id,),
        ).fetchone()
        if owner_row is None:
            raise RuntimeError(f"workflow run id={workflow_run_id} not found")
        user_id = int(owner_row[0]) if user_id is None else user_id
        workspace_id = str(owner_row[1] or "default") if workspace_id is None else workspace_id
    if started_at is not None:
        cursor = connection.execute(
            f"INSERT INTO workflow_run_steps (workflow_run_id, user_id, workspace_id, step_name, started_at)"
            f" VALUES (?, ?, ?, ?, ?)"
            f" RETURNING {WORKFLOW_RUN_STEP_SELECT};",
            (workflow_run_id, user_id, workspace_id, step_name, started_at),
        )
    else:
        cursor = connection.execute(
            f"INSERT INTO workflow_run_steps (workflow_run_id, user_id, workspace_id, step_name)"
            f" VALUES (?, ?, ?, ?)"
            f" RETURNING {WORKFLOW_RUN_STEP_SELECT};",
            (workflow_run_id, user_id, workspace_id, step_name),
        )
    row = cursor.fetchone()
    return WorkflowRunStepRecord.from_row(row)


def finish_workflow_run_step(
    connection: sqlite3.Connection,
    step_id: int,
    *,
    status: str,
    finished_at: str | None = None,
    duration_seconds: float | None = None,
    progress_json: str | None = None,
    summary_json: str | None = None,
    artifact_links_json: str | None = None,
    error_message: str | None = None,
) -> WorkflowRunStepRecord:
    if finished_at is not None:
        cursor = connection.execute(
            f"UPDATE workflow_run_steps"
            f" SET status = ?, finished_at = ?, duration_seconds = ?,"
            f" progress_json = ?, summary_json = ?, artifact_links_json = ?, error_message = ?"
            f" WHERE id = ?"
            f" RETURNING {WORKFLOW_RUN_STEP_SELECT};",
            (
                status,
                finished_at,
                duration_seconds,
                progress_json,
                summary_json,
                artifact_links_json,
                error_message,
                step_id,
            ),
        )
    else:
        cursor = connection.execute(
            f"UPDATE workflow_run_steps"
            f" SET status = ?, finished_at = CURRENT_TIMESTAMP, duration_seconds = ?,"
            f" progress_json = ?, summary_json = ?, artifact_links_json = ?, error_message = ?"
            f" WHERE id = ?"
            f" RETURNING {WORKFLOW_RUN_STEP_SELECT};",
            (
                status,
                duration_seconds,
                progress_json,
                summary_json,
                artifact_links_json,
                error_message,
                step_id,
            ),
        )
    row = cursor.fetchone()
    if row is None:
        raise RuntimeError(f"workflow run step id={step_id} not found")
    return WorkflowRunStepRecord.from_row(row)


def list_workflow_runs(
    connection: sqlite3.Connection,
    *,
    workflow_name: str | None = None,
    status: str | None = None,
    user_id: int | None = None,
    limit: int | None = None,
) -> list[WorkflowRunRecord]:
    clauses: list[str] = []
    params: list[object] = []

    if workflow_name is not None:
        clauses.append("workflow_name = ?")
        params.append(workflow_name)
    if user_id is not None:
        clauses.append("user_id = ?")
        params.append(user_id)
    if status is not None:
        clauses.append("status = ?")
        params.append(status)

    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    order = " ORDER BY id DESC"
    limit_sql = f" LIMIT {int(limit)}" if limit is not None else ""

    query = f"SELECT {WORKFLOW_RUN_SELECT} FROM workflow_runs{where}{order}{limit_sql};"
    rows = connection.execute(query, tuple(params)).fetchall()
    return [WorkflowRunRecord.from_row(r) for r in rows]


def get_workflow_run_by_id(
    connection: sqlite3.Connection,
    workflow_run_id: int,
    *,
    user_id: int | None = None,
) -> WorkflowRunRecord | None:
    owner_clause = " AND user_id = ?" if user_id is not None else ""
    params: tuple[object, ...] = (
        (workflow_run_id, user_id) if user_id is not None else (workflow_run_id,)
    )
    return fetch_optional_single(
        connection,
        f"SELECT {WORKFLOW_RUN_SELECT} FROM workflow_runs WHERE id = ?{owner_clause};",
        params,
        WorkflowRunRecord.from_row,
        entity_name="workflow_runs",
        lookup_description=(
            f"id={workflow_run_id}, user_id={user_id}" if user_id is not None else f"id={workflow_run_id}"
        ),
    )


def list_workflow_run_steps(
    connection: sqlite3.Connection,
    workflow_run_id: int,
    *,
    user_id: int | None = None,
) -> list[WorkflowRunStepRecord]:
    owner_join = " JOIN workflow_runs wr ON wr.id = s.workflow_run_id" if user_id is not None else ""
    owner_clause = " AND wr.user_id = ?" if user_id is not None else ""
    params: tuple[object, ...] = (
        (workflow_run_id, user_id) if user_id is not None else (workflow_run_id,)
    )
    rows = connection.execute(
        f"SELECT {', '.join('s.' + column for column in WORKFLOW_RUN_STEP_COLUMNS)}"
        f" FROM workflow_run_steps s{owner_join}"
        f" WHERE s.workflow_run_id = ?{owner_clause} ORDER BY s.id ASC;",
        params,
    ).fetchall()
    return [WorkflowRunStepRecord.from_row(r) for r in rows]
