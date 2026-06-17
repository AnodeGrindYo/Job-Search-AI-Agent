from __future__ import annotations

import warnings
from collections.abc import Callable

from fastapi import FastAPI
from fastapi.routing import APIRoute
from pydantic.warnings import PydanticDeprecatedSince211

from app.auth.session import require_admin


MCP_MOUNT_PATH = "/mcp"
MCP_SERVER_NAME = "FastJob Agent MCP"
MCP_EXCLUDED_PATH_PREFIXES = (
    "/api/v1/admin",
    "/api/v1/game",
    "/api/v1/infra",
)
MCP_FORWARDED_HEADERS = [
    "authorization",
    "idempotency-key",
    "x-request-id",
]


def _route_uses_dependency(route: APIRoute, dependency: Callable[..., object]) -> bool:
    stack = list(route.dependant.dependencies)
    while stack:
        candidate = stack.pop()
        if candidate.call is dependency:
            return True
        stack.extend(candidate.dependencies)
    return False


def _openapi_operation_ids(app: FastAPI) -> dict[tuple[str, str], str]:
    operation_ids: dict[tuple[str, str], str] = {}
    for path, methods in app.openapi().get("paths", {}).items():
        for method, operation in methods.items():
            operation_id = operation.get("operationId")
            if isinstance(operation_id, str) and operation_id:
                operation_ids[(path, method.upper())] = operation_id
    return operation_ids


def build_mcp_operation_ids(app: FastAPI) -> list[str]:
    """Return the FastAPI operation IDs exposed to the standard user agent."""
    operation_ids_by_route = _openapi_operation_ids(app)
    allowed_operation_ids: set[str] = set()

    for route in app.routes:
        if not isinstance(route, APIRoute):
            continue
        if not route.path.startswith("/api/v1/"):
            continue
        if route.path.startswith(MCP_EXCLUDED_PATH_PREFIXES):
            continue
        if _route_uses_dependency(route, require_admin):
            continue

        for method in sorted(set(route.methods or ()) - {"HEAD", "OPTIONS"}):
            operation_id = operation_ids_by_route.get((route.path, method))
            if operation_id:
                allowed_operation_ids.add(operation_id)

    return sorted(allowed_operation_ids)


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
