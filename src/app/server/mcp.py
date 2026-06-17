from __future__ import annotations

import warnings

from fastapi import FastAPI
from pydantic.warnings import PydanticDeprecatedSince211


MCP_MOUNT_PATH = "/mcp"
MCP_SERVER_NAME = "FastJob Agent MCP"
MCP_EXCLUDED_PATH_PREFIXES = (
    "/api/v1/admin",
    "/api/v1/game",
    "/api/v1/infra",
)
MCP_EXCLUDED_ROUTE_KEYS = frozenset(
    {
        ("GET", "/api/v1/auth/users"),
        ("POST", "/api/v1/auth/sessions"),
        ("POST", "/api/v1/auth/users"),
        ("PUT", "/api/v1/companies/{company_id}"),
        ("POST", "/api/v1/companies/{company_id}/recrawl"),
        ("POST", "/api/v1/companies/import"),
        ("POST", "/api/v1/companies/sync-from-openings"),
        ("POST", "/api/v1/companies/batch/build-intelligence"),
        ("POST", "/api/v1/companies/batch/harvest-intelligence"),
        ("POST", "/api/v1/sources"),
        ("PUT", "/api/v1/sources/{source_id}"),
        ("PATCH", "/api/v1/sources/{source_id}/status"),
        ("POST", "/api/v1/sources/{source_id}/crawl"),
        ("PUT", "/api/v1/sources/{source_id}/planning"),
        ("DELETE", "/api/v1/sources/{source_id}/planning"),
        ("PATCH", "/api/v1/candidates/{candidate_id}/review"),
        ("POST", "/api/v1/candidates/{candidate_id}/promote"),
        ("POST", "/api/v1/candidates/bulk-promote"),
    }
)
MCP_FORWARDED_HEADERS = [
    "authorization",
    "idempotency-key",
    "x-request-id",
]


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
    allowed_operation_ids: set[str] = set()

    for (path, method), operation_id in _openapi_operation_ids(app).items():
        if not path.startswith("/api/v1/"):
            continue
        if path.startswith(MCP_EXCLUDED_PATH_PREFIXES):
            continue
        if (method, path) in MCP_EXCLUDED_ROUTE_KEYS:
            continue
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
