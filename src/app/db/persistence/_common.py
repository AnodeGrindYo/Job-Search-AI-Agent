from __future__ import annotations

import sqlite3
from collections.abc import Callable
from typing import TypeVar


T = TypeVar("T")


def as_sqlite_bool(value: bool) -> int:
    return 1 if value else 0


def fetch_optional_single(
    connection: sqlite3.Connection,
    query: str,
    parameters: tuple[object, ...],
    row_builder: Callable[[tuple[object, ...]], T],
    *,
    entity_name: str,
    lookup_description: str,
) -> T | None:
    rows = connection.execute(query, parameters).fetchmany(2)
    if not rows:
        return None

    if len(rows) > 1:
        raise RuntimeError(
            f"multiple {entity_name} rows matched {lookup_description}"
        )

    return row_builder(rows[0])
