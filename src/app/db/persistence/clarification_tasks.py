from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from urllib.parse import urlparse

from app.db.persistence._common import as_sqlite_bool
from app.qualification.profile import upsert_profile


@dataclass(frozen=True, slots=True)
class ClarificationTaskRecord:
    id: int
    user_id: int
    clarification_key: str
    question: str
    target_field: str
    reason: str
    application_ids: tuple[int, ...]
    blocker_count: int
    reusable: bool
    sensitive: bool
    status: str
    answer_value: str | None
    answer_source: str | None
    evidence_json: str | None
    created_at: str
    updated_at: str
    answered_at: str | None

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "clarification_key": self.clarification_key,
            "question": self.question,
            "target_field": self.target_field,
            "reason": self.reason,
            "application_ids": list(self.application_ids),
            "blocker_count": self.blocker_count,
            "reusable": self.reusable,
            "sensitive": self.sensitive,
            "status": self.status,
            "answer_value": self.answer_value,
            "answer_source": self.answer_source,
            "evidence_json": self.evidence_json,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "answered_at": self.answered_at,
        }


@dataclass(frozen=True, slots=True)
class ClarificationTaskImportResult:
    scanned: int
    upserted: int
    open_tasks: int
    reusable_open_tasks: int
    sensitive_open_tasks: int
    tasks: tuple[ClarificationTaskRecord, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "scanned": self.scanned,
            "upserted": self.upserted,
            "open_tasks": self.open_tasks,
            "reusable_open_tasks": self.reusable_open_tasks,
            "sensitive_open_tasks": self.sensitive_open_tasks,
            "tasks": [task.to_dict() for task in self.tasks],
        }


@dataclass(frozen=True, slots=True)
class ClarificationTaskAnswerResult:
    task: ClarificationTaskRecord
    profile_updates: dict[str, str]

    def to_dict(self) -> dict[str, object]:
        return {
            "task": self.task.to_dict(),
            "profile_updates": dict(self.profile_updates),
        }


def upsert_clarification_tasks_from_plan(
    connection: sqlite3.Connection,
    plan_payload: dict[str, object],
    *,
    user_id: int = 1,
) -> ClarificationTaskImportResult:
    questions = _questions_from_plan(plan_payload)
    upserted = 0
    for question in questions:
        key = str(question["key"])
        application_ids = _owned_application_ids(
            connection,
            question.get("application_ids", []),
            user_id=user_id,
        )
        evidence = dict(question)
        evidence["application_ids"] = list(application_ids)
        connection.execute(
            """
            INSERT INTO application_clarification_tasks (
                user_id,
                clarification_key,
                question,
                target_field,
                reason,
                application_ids_json,
                blocker_count,
                reusable,
                sensitive,
                status,
                evidence_json,
                updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'open', ?, CURRENT_TIMESTAMP)
            ON CONFLICT(user_id, clarification_key) DO UPDATE SET
                question = excluded.question,
                target_field = excluded.target_field,
                reason = excluded.reason,
                application_ids_json = excluded.application_ids_json,
                blocker_count = excluded.blocker_count,
                reusable = excluded.reusable,
                sensitive = excluded.sensitive,
                evidence_json = excluded.evidence_json,
                updated_at = CURRENT_TIMESTAMP;
            """,
            (
                user_id,
                key,
                str(question["question"]),
                str(question["target_field"]),
                str(question["reason"]),
                json.dumps(list(application_ids), ensure_ascii=False),
                int(question.get("blocker_count") or 0),
                as_sqlite_bool(bool(question.get("reusable", True))),
                as_sqlite_bool(bool(question.get("sensitive", False))),
                json.dumps(evidence, ensure_ascii=False),
            ),
        )
        upserted += 1
    connection.commit()

    tasks = list_clarification_tasks(connection, status="open", user_id=user_id)
    return ClarificationTaskImportResult(
        scanned=len(questions),
        upserted=upserted,
        open_tasks=len(tasks),
        reusable_open_tasks=sum(1 for task in tasks if task.reusable),
        sensitive_open_tasks=sum(1 for task in tasks if task.sensitive),
        tasks=tuple(tasks),
    )


def answer_clarification_task(
    connection: sqlite3.Connection,
    *,
    clarification_key: str,
    answer_value: str,
    answer_source: str = "user",
    apply_to_profile: bool = True,
    user_id: int = 1,
) -> ClarificationTaskAnswerResult:
    value = str(answer_value).strip()
    if not value:
        raise ValueError("answer_value must not be empty")

    existing = _get_task_by_key(connection, clarification_key, user_id=user_id)
    if existing is None:
        raise LookupError(f"clarification task not found: {clarification_key}")

    profile_updates: dict[str, str] = {}
    if apply_to_profile and existing.reusable:
        profile_updates = _apply_reusable_profile_answer(
            connection,
            target_field=existing.target_field,
            answer_value=value,
            user_id=user_id,
        )

    connection.execute(
        """
        UPDATE application_clarification_tasks
        SET
            status = 'answered',
            answer_value = ?,
            answer_source = ?,
            answered_at = CURRENT_TIMESTAMP,
            updated_at = CURRENT_TIMESTAMP
        WHERE user_id = ? AND clarification_key = ?;
        """,
        (value, answer_source, user_id, clarification_key),
    )
    connection.commit()
    task = _get_task_by_key(connection, clarification_key, user_id=user_id)
    if task is None:
        raise RuntimeError(f"clarification task disappeared after update: {clarification_key}")
    return ClarificationTaskAnswerResult(task=task, profile_updates=profile_updates)


def list_clarification_tasks(
    connection: sqlite3.Connection,
    *,
    status: str | None = None,
    user_id: int | None = 1,
) -> tuple[ClarificationTaskRecord, ...]:
    sql = """
        SELECT
            id,
            user_id,
            clarification_key,
            question,
            target_field,
            reason,
            application_ids_json,
            blocker_count,
            reusable,
            sensitive,
            status,
            answer_value,
            answer_source,
            evidence_json,
            created_at,
            updated_at,
            answered_at
        FROM application_clarification_tasks
    """
    clauses: list[str] = []
    params: list[object] = []
    if user_id is not None:
        clauses.append("user_id = ?")
        params.append(user_id)
    if status is not None:
        clauses.append("status = ?")
        params.append(status)
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY reusable DESC, blocker_count DESC, clarification_key ASC;"
    rows = connection.execute(sql, tuple(params)).fetchall()
    return tuple(_row_to_task(row) for row in rows)


def _get_task_by_key(
    connection: sqlite3.Connection,
    clarification_key: str,
    *,
    user_id: int = 1,
) -> ClarificationTaskRecord | None:
    rows = connection.execute(
        """
        SELECT
            id,
            user_id,
            clarification_key,
            question,
            target_field,
            reason,
            application_ids_json,
            blocker_count,
            reusable,
            sensitive,
            status,
            answer_value,
            answer_source,
            evidence_json,
            created_at,
            updated_at,
            answered_at
        FROM application_clarification_tasks
        WHERE user_id = ? AND clarification_key = ?;
        """,
        (user_id, clarification_key),
    ).fetchall()
    if not rows:
        return None
    return _row_to_task(rows[0])


def _apply_reusable_profile_answer(
    connection: sqlite3.Connection,
    *,
    target_field: str,
    answer_value: str,
    user_id: int = 1,
) -> dict[str, str]:
    if target_field == "profile.linkedin_url":
        upsert_profile(connection, linkedin_url=answer_value, user_id=user_id)
        return {"user_profile.linkedin_url": answer_value}
    if target_field == "profile.github_username":
        username = _github_username_from_answer(answer_value)
        upsert_profile(connection, github_username=username, user_id=user_id)
        return {"user_profile.github_username": username}
    if target_field == "profile.portfolio_url":
        upsert_profile(connection, portfolio_url=answer_value, user_id=user_id)
        return {"user_profile.portfolio_url": answer_value}
    if target_field == "profile.phone":
        upsert_profile(connection, phone=answer_value, user_id=user_id)
        return {"user_profile.phone": answer_value}
    if target_field in {"profile.location", "profile.address"}:
        upsert_profile(connection, address=answer_value, user_id=user_id)
        return {"user_profile.address": answer_value}
    return {}


def _github_username_from_answer(answer_value: str) -> str:
    value = answer_value.strip()
    parsed = urlparse(value)
    if parsed.netloc.lower().endswith("github.com"):
        path = parsed.path.strip("/")
        if path:
            return path.split("/", 1)[0]
    return value


def _questions_from_plan(plan_payload: dict[str, object]) -> list[dict[str, object]]:
    result = plan_payload.get("result", plan_payload)
    if not isinstance(result, dict):
        return []
    questions = result.get("clarification_questions", [])
    return [question for question in questions if isinstance(question, dict)]


def _row_to_task(row: tuple[object, ...]) -> ClarificationTaskRecord:
    return ClarificationTaskRecord(
        id=int(row[0]),
        user_id=int(row[1]) if row[1] is not None else 1,
        clarification_key=str(row[2]),
        question=str(row[3]),
        target_field=str(row[4]),
        reason=str(row[5]),
        application_ids=_loads_int_tuple(row[6]),
        blocker_count=int(row[7]),
        reusable=bool(row[8]),
        sensitive=bool(row[9]),
        status=str(row[10]),
        answer_value=row[11],
        answer_source=row[12],
        evidence_json=row[13],
        created_at=str(row[14]),
        updated_at=str(row[15]),
        answered_at=row[16],
    )


def _loads_int_tuple(value: object) -> tuple[int, ...]:
    if not value:
        return ()
    try:
        parsed = json.loads(str(value))
    except json.JSONDecodeError:
        return ()
    if not isinstance(parsed, list):
        return ()
    ids: list[int] = []
    for item in parsed:
        try:
            ids.append(int(item))
        except (TypeError, ValueError):
            continue
    return tuple(ids)


def _table_exists(connection: sqlite3.Connection, table_name: str) -> bool:
    row = connection.execute(
        """
        SELECT 1
        FROM sqlite_master
        WHERE type = 'table' AND name = ?;
        """,
        (table_name,),
    ).fetchone()
    return row is not None


def _owned_application_ids(
    connection: sqlite3.Connection,
    raw_application_ids: object,
    *,
    user_id: int,
) -> tuple[int, ...]:
    requested_ids = _normalise_application_ids(raw_application_ids)
    if not requested_ids or not _table_exists(connection, "applications"):
        return requested_ids

    placeholders = ", ".join("?" for _ in requested_ids)
    rows = connection.execute(
        f"""
        SELECT id
        FROM applications
        WHERE user_id = ? AND id IN ({placeholders});
        """,
        (user_id, *requested_ids),
    ).fetchall()
    owned_ids = {int(row[0]) for row in rows}
    missing_ids = [application_id for application_id in requested_ids if application_id not in owned_ids]
    if missing_ids:
        raise LookupError(f"application not found: {missing_ids[0]}")
    return requested_ids


def _normalise_application_ids(value: object) -> tuple[int, ...]:
    if not isinstance(value, list):
        return ()
    ids: list[int] = []
    seen: set[int] = set()
    for item in value:
        try:
            application_id = int(item)
        except (TypeError, ValueError):
            continue
        if application_id in seen:
            continue
        seen.add(application_id)
        ids.append(application_id)
    return tuple(ids)
