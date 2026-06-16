from __future__ import annotations

import json
from importlib.metadata import PackageNotFoundError, version as package_version
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import sqlite3

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict

from app.auth.session import AuthUser, get_current_user
from app.cli._google_sheets_auth import (
    _default_oauth_credentials_path,
    resolve_credentials_path,
)
from app.server.dependencies import get_db
from app.server.dependencies import get_runtime_config, get_server_config
from app.server.config import ServerConfig
from app.workers.continuous import WorkerConfig


router = APIRouter(tags=["settings"], dependencies=[Depends(get_current_user)])

OLLAMA_BASE_URL = "http://localhost:11434"
OLLAMA_TIMEOUT_SECONDS = 2
DOC_PATHS = {
    "project_brief": "project_brief.md",
    "development": "docs/development.md",
    "architecture": "docs/architecture.md",
    "evolution_readme": "docs/evolution/README.md",
    "tracking_readme": "tracking/README.md",
}

RESET_EXCLUDED_TABLES = {"users", "user_sessions"}


class ResetWorkspacePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    confirm: bool = False


def _package_version() -> str:
    try:
        return package_version("fastjobcrawler")
    except PackageNotFoundError:
        return "0.1.0"


def _default_workflow_payload() -> dict[str, Any]:
    worker = WorkerConfig()
    budget = worker.budget
    return {
        "once": worker.mode == "once",
        "max_cycles": worker.max_cycles,
        "sleep_seconds": worker.sleep_seconds,
        "continue_on_error": worker.continue_on_error,
        "dry_run": worker.dry_run,
        "spreadsheet_id": worker.spreadsheet_id,
        "worksheet_name": worker.worksheet_name,
        "max_sources_expand": budget.max_sources_to_expand,
        "max_candidate_promotions": budget.max_candidate_promotions,
        "max_sources_crawl": budget.max_sources_to_crawl,
        "max_cv_generations": budget.max_cv_generations,
        "max_companies_harvest": budget.max_companies_to_harvest,
        "max_companies_intelligence": budget.max_companies_to_build_intelligence,
        "max_motivation_letters": budget.max_motivation_letters,
        "page_limit": budget.page_limit,
        "links_per_page_limit": budget.links_per_page_limit,
        "min_confidence": budget.min_confidence,
    }


def _fetch_ollama_json(path: str) -> dict[str, Any]:
    request = Request(
        f"{OLLAMA_BASE_URL}{path}",
        headers={"Accept": "application/json"},
        method="GET",
    )
    with urlopen(request, timeout=OLLAMA_TIMEOUT_SECONDS) as response:
        payload = json.loads(response.read())
    return payload if isinstance(payload, dict) else {}


def _serialize_ollama_models(models: list[dict[str, Any]]) -> list[dict[str, Any]]:
    serialized: list[dict[str, Any]] = []
    for model in models:
        details = model.get("details")
        serialized.append(
            {
                "name": model.get("name"),
                "model": model.get("model"),
                "size": model.get("size"),
                "size_vram": model.get("size_vram"),
                "expires_at": model.get("expires_at"),
                "modified_at": model.get("modified_at"),
                "details": details if isinstance(details, dict) else {},
            }
        )
    return serialized


def _collect_ollama_status(runtime_config: Any) -> dict[str, Any]:
    configured_models = {
        "primary_model": runtime_config.llm.primary_model,
        "secondary_model": runtime_config.llm.secondary_model,
    }
    try:
        version_payload = _fetch_ollama_json("/api/version")
        tags_payload = _fetch_ollama_json("/api/tags")
        running_payload = _fetch_ollama_json("/api/ps")
    except (HTTPError, URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        return {
            "base_url": OLLAMA_BASE_URL,
            "reachable": False,
            "version": None,
            "configured_models": configured_models,
            "available_model_count": 0,
            "running_model_count": 0,
            "available_models": [],
            "running_models": [],
            "error": str(exc),
        }

    available_models = tags_payload.get("models")
    running_models = running_payload.get("models")
    if not isinstance(available_models, list):
        available_models = []
    if not isinstance(running_models, list):
        running_models = []

    return {
        "base_url": OLLAMA_BASE_URL,
        "reachable": True,
        "version": version_payload.get("version"),
        "configured_models": configured_models,
        "available_model_count": len(available_models),
        "running_model_count": len(running_models),
        "available_models": _serialize_ollama_models(available_models),
        "running_models": _serialize_ollama_models(running_models),
        "error": None,
    }


def _collect_sheets_status() -> dict[str, Any]:
    service_account_path = resolve_credentials_path()
    oauth_path = Path(_default_oauth_credentials_path())
    return {
        "source_of_truth": "sqlite",
        "projection_layer": "google_sheets_optional",
        "default_worksheet": "master_tracker",
        "projection_enabled_by_default": False,
        "credentials": {
            "auth_ready": bool(service_account_path or oauth_path.is_file()),
            "service_account_configured": service_account_path is not None,
            "service_account_path": service_account_path,
            "oauth_client_path": str(oauth_path),
            "oauth_client_present": oauth_path.is_file(),
        },
    }


def _serialize_runtime_config(runtime_config: Any) -> dict[str, Any]:
    return {
        "sqlite_path": str(runtime_config.database.sqlite_path),
        "data_dir": str(runtime_config.paths.data_dir),
        "docs_dir": str(runtime_config.paths.docs_dir),
        "tracking_dir": str(runtime_config.paths.tracking_dir),
        "crawler": {
            "primary_backend": runtime_config.crawler.primary_backend,
            "secondary_backend": runtime_config.crawler.secondary_backend,
        },
        "llm": {
            "primary_model": runtime_config.llm.primary_model,
            "secondary_model": runtime_config.llm.secondary_model,
        },
        "scope": {
            "broad_inclusion": runtime_config.scope.broad_inclusion,
            "include_full_remote": runtime_config.scope.include_full_remote,
            "primary_geographies": list(runtime_config.scope.primary_geographies),
        },
    }


def _serialize_server_config(server_config: ServerConfig) -> dict[str, Any]:
    return {
        "title": server_config.title,
        "host": server_config.host,
        "port": server_config.port,
        "api_prefix": server_config.api_prefix,
        "root_dir": str(server_config.resolved_root_dir),
        "ui_dist_dir": str(server_config.ui_dist_dir),
    }


def _user_owned_tables(connection: sqlite3.Connection) -> list[str]:
    tables = connection.execute(
        """
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
          AND name NOT LIKE 'sqlite_%'
        ORDER BY name ASC;
        """
    ).fetchall()
    owned: list[str] = []
    for (table_name,) in tables:
        if table_name in RESET_EXCLUDED_TABLES:
            continue
        columns = connection.execute(f"PRAGMA table_info({table_name});").fetchall()
        if any(str(column[1]) == "user_id" for column in columns):
            owned.append(str(table_name))
    return owned


@router.get("/settings")
def get_settings(
    runtime_config: Any = Depends(get_runtime_config),
    server_config: ServerConfig = Depends(get_server_config),
) -> dict[str, Any]:
    return {
        "data": {
            "app": {
                "name": "fastjobcrawler",
                "version": _package_version(),
            },
            "server": _serialize_server_config(server_config),
            "runtime": _serialize_runtime_config(runtime_config),
            "workflow_defaults": {
                "persisted": False,
                "source": "WorkerConfig defaults",
                "start_payload": _default_workflow_payload(),
            },
            "sheets": _collect_sheets_status(),
            "ollama": _collect_ollama_status(runtime_config),
            "docs": DOC_PATHS,
        }
    }


@router.post("/settings/reset-workspace")
def reset_workspace(
    payload: ResetWorkspacePayload,
    connection: sqlite3.Connection = Depends(get_db),
    current_user: AuthUser = Depends(get_current_user),
) -> dict[str, Any]:
    if connection is None:
        raise HTTPException(status_code=503, detail="Database unavailable")
    if not payload.confirm:
        raise HTTPException(status_code=422, detail="confirm is required")

    deleted_rows: dict[str, int] = {}
    tables = _user_owned_tables(connection)
    connection.execute("PRAGMA foreign_keys = OFF;")
    try:
        for table_name in tables:
            cursor = connection.execute(
                f"DELETE FROM {table_name} WHERE user_id = ?;",
                (current_user.id,),
            )
            deleted_rows[table_name] = int(cursor.rowcount or 0)
        connection.commit()
    finally:
        connection.execute("PRAGMA foreign_keys = ON;")

    return {
        "reset": True,
        "user_id": current_user.id,
        "tables": deleted_rows,
        "preserved": ["users", "user_sessions"],
    }
