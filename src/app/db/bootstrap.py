from __future__ import annotations

import sqlite3
from pathlib import Path

from app.config import AppConfig


def load_schema_sql(schema_path: Path | None = None) -> str:
    target_path = schema_path or Path(__file__).with_name('schema.sql')
    return target_path.read_text(encoding='utf-8')


def bootstrap_database(sqlite_path: Path) -> Path:
    sqlite_path = sqlite_path.resolve()
    sqlite_path.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(sqlite_path)

    try:
        connection.execute('PRAGMA foreign_keys = ON;')
        connection.executescript(load_schema_sql())
        connection.commit()
    finally:
        connection.close()

    return sqlite_path


def bootstrap_from_config(config: AppConfig) -> Path:
    return bootstrap_database(config.database.sqlite_path)
