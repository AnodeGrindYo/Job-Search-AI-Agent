from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException

from app.server.api_contract import (
    API_DESCRIPTION,
    API_VERSION,
    target_profile_required_exception_handler,
)
from app.server.config import ServerConfig, build_server_config
from app.server.dependencies import bootstrap_app_state
from app.server.middleware_diagnostics import install_diagnostics_middleware
from app.server.mcp import configure_mcp_routes
from app.server.routes import api_router
from app.server.ui import configure_ui_routes
from app.server.websocket.router import router as websocket_router


def create_app(
    server_config: ServerConfig | None = None,
    *,
    root_dir: Path | None = None,
) -> FastAPI:
    config = server_config or build_server_config(root_dir=root_dir)

    app = FastAPI(
        title=config.title,
        version=API_VERSION,
        description=API_DESCRIPTION,
    )
    app.add_exception_handler(HTTPException, target_profile_required_exception_handler)
    bootstrap_app_state(app, config)
    install_diagnostics_middleware(app)
    app.include_router(api_router, prefix=config.api_prefix)
    configure_mcp_routes(app)
    app.include_router(websocket_router)
    configure_ui_routes(app, config)
    return app
