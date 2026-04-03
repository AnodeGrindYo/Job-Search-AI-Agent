from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass

from ._common import fetch_optional_single


WORKFLOW_RUN_COLUMNS = (
    "id",
    "workflow_name",
    "status",
    "started_at",
    "finished_at",
    "duration_seconds",
    "triggered_by",
    "dry_run",
    "summary_json",
    "error_message",
)

WORKFLOW_RUN_SELECT = ", ".join(WORKFLOW_RUN_COLUMNS)

WORKFLOW_RUN_STEP_COLUMNS = (
    "id",
    "workflow_run_id",
    "step_name",
    "status",
    "started_at",
    "finished_at",
    "duration_seconds",
    "summary_json",
    "error_message",
)

WORKFLOW_RUN_STEP_SELECT = ", ".join(WORKFLOW_RUN_STEP_COLUMNS)


@dataclass(frozen=True, slots=True)
class WorkflowRunRecord:
    id: int
    workflow_name: str
    status: str
    started_at: str
    finished_at: str | None
    duration_seconds: float | None
    triggered_by: str
    dry_run: int
    summary_json: str | None
    error_message: str | None

    @classmethod
    def from_row(cls, row: tuple[object, ...]) -> WorkflowRunRecord:
        return cls(
            id=row[0],
            workflow_name=row[1],
            status=row[2],
            started_at=row[3],
            finished_at=row[4],
            duration_seconds=row[5],
            triggered_by=row[6],
            dry_run=row[7],
            summary_json=row[8],
            error_message=row[9],
        )


@dataclass(frozen=True, slots=True)
class WorkflowRunStepRecord:
    id: int
    workflow_run_id: int
    step_name: str
    status: str
    started_at: str
    finished_at: str | None
    duration_seconds: float | None
    summary_json: str | None
    error_message: str | None

    @classmethod
    def from_row(cls, row: tuple[object, ...]) -> WorkflowRunStepRecord:
        return cls(
            id=row[0],
            workflow_run_id=row[1],
            step_name=row[2],
            status=row[3],
            started_at=row[4],
            finished_at=row[5],
            duration_seconds=row[6],
            summary_json=row[7],
            error_message=row[8],
        )


def create_workflow_run(
    connection: sqlite3.Connection,
    *,
    workflow_name: str,
    triggered_by: str = "cli",
    dry_run: bool = False,
    started_at: str | None = None,
) -> WorkflowRunRecord:
    if started_at is not None:
        cursor = connection.execute(
            f"INSERT INTO workflow_runs (workflow_name, triggered_by, dry_run, started_at)"
            f" VALUES (?, ?, ?, ?)"
            f" RETURNING {WORKFLOW_RUN_SELECT};",
            (workflow_name, triggered_by, 1 if dry_run else 0, started_at),
        )
    else:
        cursor = connection.execute(
            f"INSERT INTO workflow_runs (workflow_name, triggered_by, dry_run)"
            f" VALUES (?, ?, ?)"
            f" RETURNING {WORKFLOW_RUN_SELECT};",
            (workflow_name, triggered_by, 1 if dry_run else 0),
        )
    row = cursor.fetchone()
    return WorkflowRunRecord.from_row(row)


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
    started_at: str | None = None,
) -> WorkflowRunStepRecord:
    if started_at is not None:
        cursor = connection.execute(
            f"INSERT INTO workflow_run_steps (workflow_run_id, step_name, started_at)"
            f" VALUES (?, ?, ?)"
            f" RETURNING {WORKFLOW_RUN_STEP_SELECT};",
            (workflow_run_id, step_name, started_at),
        )
    else:
        cursor = connection.execute(
            f"INSERT INTO workflow_run_steps (workflow_run_id, step_name)"
            f" VALUES (?, ?)"
            f" RETURNING {WORKFLOW_RUN_STEP_SELECT};",
            (workflow_run_id, step_name),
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
    summary_json: str | None = None,
    error_message: str | None = None,
) -> WorkflowRunStepRecord:
    if finished_at is not None:
        cursor = connection.execute(
            f"UPDATE workflow_run_steps"
            f" SET status = ?, finished_at = ?, duration_seconds = ?,"
            f" summary_json = ?, error_message = ?"
            f" WHERE id = ?"
            f" RETURNING {WORKFLOW_RUN_STEP_SELECT};",
            (status, finished_at, duration_seconds, summary_json, error_message, step_id),
        )
    else:
        cursor = connection.execute(
            f"UPDATE workflow_run_steps"
            f" SET status = ?, finished_at = CURRENT_TIMESTAMP, duration_seconds = ?,"
            f" summary_json = ?, error_message = ?"
            f" WHERE id = ?"
            f" RETURNING {WORKFLOW_RUN_STEP_SELECT};",
            (status, duration_seconds, summary_json, error_message, step_id),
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
    limit: int | None = None,
) -> list[WorkflowRunRecord]:
    clauses: list[str] = []
    params: list[object] = []

    if workflow_name is not None:
        clauses.append("workflow_name = ?")
        params.append(workflow_name)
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
) -> WorkflowRunRecord | None:
    return fetch_optional_single(
        connection,
        f"SELECT {WORKFLOW_RUN_SELECT} FROM workflow_runs WHERE id = ?;",
        (workflow_run_id,),
        WorkflowRunRecord.from_row,
        entity_name="workflow_runs",
        lookup_description=f"id={workflow_run_id}",
    )


def list_workflow_run_steps(
    connection: sqlite3.Connection,
    workflow_run_id: int,
) -> list[WorkflowRunStepRecord]:
    rows = connection.execute(
        f"SELECT {WORKFLOW_RUN_STEP_SELECT} FROM workflow_run_steps"
        f" WHERE workflow_run_id = ? ORDER BY id ASC;",
        (workflow_run_id,),
    ).fetchall()
    return [WorkflowRunStepRecord.from_row(r) for r in rows]
