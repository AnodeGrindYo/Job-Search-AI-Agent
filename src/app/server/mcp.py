from __future__ import annotations

import warnings

from fastapi import FastAPI
from pydantic.warnings import PydanticDeprecatedSince211

from app.server.agent_policy import (
    AGENT_MCP_FORWARDED_HEADERS,
    AGENT_MCP_MOUNT_PATH,
    AGENT_MCP_SERVER_NAME,
    build_agent_mcp_operation_ids,
)

MCP_MOUNT_PATH = AGENT_MCP_MOUNT_PATH
MCP_SERVER_NAME = AGENT_MCP_SERVER_NAME
MCP_FORWARDED_HEADERS = AGENT_MCP_FORWARDED_HEADERS


def build_mcp_operation_ids(app: FastAPI) -> list[str]:
    """Return the FastAPI operation IDs exposed to the standard user agent."""
    return build_agent_mcp_operation_ids(app)


def configure_mcp_routes(app: FastAPI) -> None:
    """Mount the controlled MCP facade used by the product agent."""
    from fastapi_mcp import FastApiMCP

    operation_ids = tuple(build_mcp_operation_ids(app))
    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore",
            category=PydanticDeprecatedSince211,
            message=".*__get_pydantic_core_schema__.*",
        )
        mcp = FastApiMCP(
            app,
            name=MCP_SERVER_NAME,
            description=(
                "Controlled agent-facing MCP facade for FastJob. "
                "The tools delegate to existing authenticated FastAPI endpoints "
                "so the AI agent can run profile, CV, prospecting, workflow, "
                "application, follow-up, and analytics actions without exposing "
                "admin/operator internals."
            ),
            include_operations=list(operation_ids),
            headers=MCP_FORWARDED_HEADERS,
        )
        mcp.mount_http(mount_path=MCP_MOUNT_PATH)

    app.state.mcp_mount_path = MCP_MOUNT_PATH
    app.state.mcp_operation_ids = operation_ids
