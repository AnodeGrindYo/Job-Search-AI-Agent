from __future__ import annotations

import os
import sqlite3
from collections.abc import Generator
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request

from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.observability.diagnostics import configure_diagnostics_file_sink
from app.server.config import ServerConfig
from app.server.services import EventBus, WebSocketManager, WorkflowController
from app.server.websocket.events import EventChannel


def _max_active_workflow_runs_per_user_from_env() -> int:
    raw_value = os.environ.get("FASTJOBCRAWLER_MAX_ACTIVE_WORKFLOW_RUNS_PER_USER")
    if raw_value is None or raw_value == "":
        return 1
    value = int(raw_value)
    if value < 1:
        raise ValueError("FASTJOBCRAWLER_MAX_ACTIVE_WORKFLOW_RUNS_PER_USER must be at least 1")
    return value


def bootstrap_app_state(app: FastAPI, server_config: ServerConfig) -> None:
    runtime_config = load_config(server_config.root_dir)
    sqlite_path = bootstrap_from_config(runtime_config)
    app.state.server_config = server_config
    app.state.runtime_config = runtime_config
    app.state.sqlite_path = sqlite_path
    app.state.diagnostics_log_path = (
        runtime_config.paths.root_dir / ".tmp" / "logs" / "diagnostics.jsonl"
    )
    configure_diagnostics_file_sink(app.state.diagnostics_log_path)
    app.state.event_bus = EventBus()
    app.state.websocket_manager = WebSocketManager()
    app.state.workflow_controller = WorkflowController(
        data_dir=runtime_config.paths.data_dir,
        sqlite_path=sqlite_path,
        max_active_runs_per_user=_max_active_workflow_runs_per_user_from_env(),
    )
    for channel in EventChannel:
        app.state.event_bus.subscribe(channel, app.state.websocket_manager.handle_event)

    # Persist LLM token usage (business-model accounting) for every model call.
    from app.usage.recorder import install_db_usage_recorder

    install_db_usage_recorder(sqlite_path)


def get_runtime_config(request: Request) -> Any:
    return request.app.state.runtime_config


def get_server_config(request: Request) -> ServerConfig:
    return request.app.state.server_config


def get_sqlite_path(request: Request) -> Path:
    return request.app.state.sqlite_path


def get_db(request: Request) -> Generator[sqlite3.Connection, None, None]:
    connection = connect_database(request.app.state.sqlite_path)
    try:
        yield connection
    finally:
        connection.close()


def get_event_bus(request: Request) -> EventBus:
    return request.app.state.event_bus


def get_websocket_manager(request: Request) -> WebSocketManager:
    return request.app.state.websocket_manager


def get_workflow_controller(request: Request) -> WorkflowController:
    return request.app.state.workflow_controller
