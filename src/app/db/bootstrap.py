from __future__ import annotations

import sqlite3
from pathlib import Path

from app.config import AppConfig


SCHEMA_VERSION = 2

REQUIRED_TABLE_COLUMNS: dict[str, tuple[str, ...]] = {
    "companies": (
        "id",
        "name",
        "canonical_name",
        "domain",
        "siret_or_identifier",
        "company_type",
        "sector",
        "size_band",
        "headquarters_city",
        "has_toulouse_presence",
        "toulouse_relevance_score",
        "careers_url",
        "ats_type",
        "spontaneous_application_possible",
        "spontaneous_application_url",
        "spontaneous_application_email",
        "best_positioning_angle",
        "secondary_positioning_angle",
        "fit_score",
        "priority_score",
        "last_investigated_at",
        "next_refresh_at",
        "notes",
    ),
    "job_openings": (
        "id",
        "company_id",
        "source_id",
        "raw_title",
        "normalized_title",
        "raw_location",
        "normalized_location",
        "remote_type",
        "contract_type",
        "salary_raw",
        "salary_min",
        "salary_max",
        "posting_url",
        "canonical_url",
        "published_at",
        "last_seen_at",
        "relevance_score",
        "status",
    ),
    "application_targets": (
        "id",
        "company_id",
        "job_opening_id",
        "apply_type",
        "apply_url",
        "contact_email",
        "contact_name",
        "confidence_score",
        "recommended_action",
        "discovered_at",
        "validated_at",
    ),
    "company_intelligence": (
        "id",
        "company_id",
        "summary_short",
        "summary_long",
        "products_or_services",
        "technical_signals",
        "ai_signals",
        "data_signals",
        "software_signals",
        "hiring_signals",
        "local_presence_details",
        "why_relevant_for_user",
        "investigation_status",
        "investigation_confidence",
    ),
    "sources_registry": (
        "id",
        "source_name",
        "root_url",
        "source_type",
        "access_mode",
        "query_template",
        "parser_name",
        "status",
        "success_rate",
        "last_checked_at",
        "next_check_at",
        "notes",
    ),
    "source_crawl_planning_overrides": (
        "source_id",
        "crawl_priority",
        "source_classification",
        "target_page_type",
        "target_scope",
        "parser_strategy",
        "pagination_expectation",
        "notes_json",
        "todos_json",
    ),
    "applications": (
        "id",
        "company_id",
        "job_opening_id",
        "application_target_id",
        "applied_at",
        "application_type",
        "cv_version",
        "message_version",
        "contact_used",
        "status",
        "next_followup_at",
        "result",
        "evidence_path",
        "notes",
    ),
    "execution_logs": (
        "id",
        "run_type",
        "started_at",
        "finished_at",
        "sources_checked",
        "companies_added",
        "jobs_added",
        "companies_updated",
        "errors_count",
        "summary",
    ),
}


def load_schema_sql(schema_path: Path | None = None) -> str:
    target_path = schema_path or Path(__file__).with_name("schema.sql")
    return target_path.read_text(encoding="utf-8")


def connect_database(sqlite_path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(sqlite_path.resolve())
    connection.execute("PRAGMA foreign_keys = ON;")
    return connection


def read_schema_version(connection: sqlite3.Connection) -> int:
    row = connection.execute("PRAGMA user_version;").fetchone()
    return int(row[0]) if row is not None else 0


def validate_database_schema(
    connection: sqlite3.Connection,
    *,
    require_all_tables: bool,
) -> None:
    rows = connection.execute(
        """
        SELECT name
        FROM sqlite_master
        WHERE type = 'table' AND name NOT LIKE 'sqlite_%';
        """
    ).fetchall()
    existing_tables = {row[0] for row in rows}

    missing_tables = (
        sorted(set(REQUIRED_TABLE_COLUMNS) - existing_tables)
        if require_all_tables
        else []
    )

    missing_columns: dict[str, list[str]] = {}
    for table_name, required_columns in REQUIRED_TABLE_COLUMNS.items():
        if table_name not in existing_tables:
            continue

        column_rows = connection.execute(
            f"PRAGMA table_info({table_name});"
        ).fetchall()
        existing_columns = {row[1] for row in column_rows}
        missing = [
            column_name
            for column_name in required_columns
            if column_name not in existing_columns
        ]
        if missing:
            missing_columns[table_name] = missing

    if not missing_tables and not missing_columns:
        return

    problems: list[str] = []
    if missing_tables:
        problems.append(f"missing tables: {', '.join(missing_tables)}")
    if missing_columns:
        column_details = "; ".join(
            f"{table_name} -> {', '.join(columns)}"
            for table_name, columns in sorted(missing_columns.items())
        )
        problems.append(f"missing columns: {column_details}")

    raise RuntimeError(
        "database schema does not match the expected project foundation; "
        + "; ".join(problems)
    )


def bootstrap_database(sqlite_path: Path) -> Path:
    sqlite_path = sqlite_path.resolve()
    sqlite_path.parent.mkdir(parents=True, exist_ok=True)

    connection = connect_database(sqlite_path)

    try:
        current_version = read_schema_version(connection)
        if current_version > SCHEMA_VERSION:
            raise RuntimeError(
                "database schema version "
                f"{current_version} is newer than supported version {SCHEMA_VERSION}"
            )

        existing_rows = connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table' AND name NOT LIKE 'sqlite_%';
            """
        ).fetchall()
        existing_tables = {row[0] for row in existing_rows}
        if existing_tables.intersection(REQUIRED_TABLE_COLUMNS):
            validate_database_schema(connection, require_all_tables=False)

        connection.executescript(load_schema_sql())
        validate_database_schema(connection, require_all_tables=True)
        connection.execute(f"PRAGMA user_version = {SCHEMA_VERSION};")
        connection.commit()
    finally:
        connection.close()

    return sqlite_path


def bootstrap_from_config(config: AppConfig) -> Path:
    return bootstrap_database(config.database.sqlite_path)
