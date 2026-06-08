from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class APIIdempotencyRecord:
    id: int
    user_id: int
    method: str
    route_key: str
    idempotency_key: str
    payload_hash: str
    status_code: int
    response_json: str
    created_at: str
    updated_at: str

    @classmethod
    def from_row(cls, row: tuple[object, ...]) -> "APIIdempotencyRecord":
        return cls(
            id=int(row[0]),
            user_id=int(row[1]),
            method=str(row[2]),
            route_key=str(row[3]),
            idempotency_key=str(row[4]),
            payload_hash=str(row[5]),
            status_code=int(row[6]),
            response_json=str(row[7]),
            created_at=str(row[8]),
            updated_at=str(row[9]),
        )

    def response_payload(self) -> dict[str, Any]:
        loaded = json.loads(self.response_json)
        if not isinstance(loaded, dict):
            raise ValueError("stored idempotency response must be a JSON object")
        return loaded


def get_api_idempotency_record(
    connection: sqlite3.Connection,
    *,
    user_id: int,
    method: str,
    route_key: str,
    idempotency_key: str,
) -> APIIdempotencyRecord | None:
    row = connection.execute(
        """
        SELECT
            id,
            user_id,
            method,
            route_key,
            idempotency_key,
            payload_hash,
            status_code,
            response_json,
            created_at,
            updated_at
        FROM api_idempotency_records
        WHERE user_id = ?
          AND method = ?
          AND route_key = ?
          AND idempotency_key = ?
        LIMIT 1;
        """,
        (user_id, method, route_key, idempotency_key),
    ).fetchone()
    return APIIdempotencyRecord.from_row(row) if row is not None else None


def store_api_idempotency_record(
    connection: sqlite3.Connection,
    *,
    user_id: int,
    method: str,
    route_key: str,
    idempotency_key: str,
    payload_hash: str,
    status_code: int,
    response_payload: dict[str, Any],
) -> APIIdempotencyRecord:
    response_json = json.dumps(response_payload, sort_keys=True, separators=(",", ":"))
    connection.execute(
        """
        INSERT INTO api_idempotency_records (
            user_id,
            method,
            route_key,
            idempotency_key,
            payload_hash,
            status_code,
            response_json
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(user_id, method, route_key, idempotency_key) DO UPDATE SET
            status_code = excluded.status_code,
            response_json = excluded.response_json,
            updated_at = CURRENT_TIMESTAMP
        WHERE api_idempotency_records.payload_hash = excluded.payload_hash;
        """,
        (
            user_id,
            method,
            route_key,
            idempotency_key,
            payload_hash,
            status_code,
            response_json,
        ),
    )
    connection.commit()
    record = get_api_idempotency_record(
        connection,
        user_id=user_id,
        method=method,
        route_key=route_key,
        idempotency_key=idempotency_key,
    )
    if record is None:  # pragma: no cover - defensive guard
        raise RuntimeError("failed to persist API idempotency record")
    return record
