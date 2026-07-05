from __future__ import annotations

from fastapi import FastAPI


AGENT_MCP_MOUNT_PATH = "/mcp"
AGENT_MCP_SERVER_NAME = "FastJob Agent MCP"

AGENT_MCP_EXCLUDED_PATH_PREFIXES = (
    "/api/v1/admin",
    "/api/v1/game",
    "/api/v1/infra",
)

AGENT_MCP_EXCLUDED_ROUTE_KEYS = frozenset(
    {
        ("DELETE", "/api/v1/auth/sessions/current"),
        ("GET", "/api/v1/auth/users"),
        ("POST", "/api/v1/auth/sessions"),
        ("POST", "/api/v1/auth/users"),
        ("GET", "/api/v1/assistant/bootstrap"),
        ("POST", "/api/v1/assistant/respond"),
        ("POST", "/api/v1/assistant/respond-stream"),
        ("PUT", "/api/v1/companies/{company_id}"),
        ("POST", "/api/v1/companies/{company_id}/recrawl"),
        ("POST", "/api/v1/companies/import"),
        ("POST", "/api/v1/companies/sync-from-openings"),
        ("POST", "/api/v1/companies/batch/build-intelligence"),
        ("POST", "/api/v1/companies/batch/harvest-intelligence"),
        ("PUT", "/api/v1/github/token"),
        ("POST", "/api/v1/settings/reset-workspace"),
        ("POST", "/api/v1/telemetry/events"),
        ("POST", "/api/v1/sources"),
        ("PUT", "/api/v1/sources/{source_id}"),
        ("PATCH", "/api/v1/sources/{source_id}/status"),
        ("POST", "/api/v1/sources/{source_id}/crawl"),
        ("PUT", "/api/v1/sources/{source_id}/planning"),
        ("DELETE", "/api/v1/sources/{source_id}/planning"),
        ("PATCH", "/api/v1/candidates/{candidate_id}/review"),
        ("POST", "/api/v1/candidates/{candidate_id}/promote"),
        ("POST", "/api/v1/candidates/bulk-promote"),
        ("POST", "/api/v1/workflow/composite/company-to-sheet"),
        ("POST", "/api/v1/workflow/composite/opening-to-sheet"),
        ("POST", "/api/v1/workflow/composite/refresh-to-sheets"),
    }
)

AGENT_MCP_FORWARDED_HEADERS = [
    "authorization",
    "idempotency-key",
    "x-request-id",
]

AGENT_MCP_FORBIDDEN_FORWARDED_HEADERS = frozenset(
    {
        "cookie",
        "set-cookie",
        "x-api-key",
        "x-admin-token",
        "x-fastjob-admin-token",
        "fastjobcrawler_litellm_api_key",
    }
)


def is_agent_mcp_route_allowed(*, path: str, method: str) -> bool:
    """Return whether a FastAPI route may be exposed as an agent MCP tool.

    The LLM/tool caller is intentionally treated as untrusted. This policy keeps
    admin/operator/destructive/secret-entry endpoints outside the agent facade;
    every exposed route still relies on normal FastAPI auth, ownership and
    consent checks at execution time.
    """
    normalized_method = method.upper()
    if not path.startswith("/api/v1/"):
        return False
    if path.startswith(AGENT_MCP_EXCLUDED_PATH_PREFIXES):
        return False
    if (normalized_method, path) in AGENT_MCP_EXCLUDED_ROUTE_KEYS:
        return False
    return True


def openapi_operation_ids(app: FastAPI) -> dict[tuple[str, str], str]:
    operation_ids: dict[tuple[str, str], str] = {}
    for path, methods in app.openapi().get("paths", {}).items():
        for method, operation in methods.items():
            operation_id = operation.get("operationId")
            if isinstance(operation_id, str) and operation_id:
                operation_ids[(path, method.upper())] = operation_id
    return operation_ids


def build_agent_mcp_operation_ids(app: FastAPI) -> list[str]:
    allowed_operation_ids: set[str] = set()

    for (path, method), operation_id in openapi_operation_ids(app).items():
        if is_agent_mcp_route_allowed(path=path, method=method):
            allowed_operation_ids.add(operation_id)

    return sorted(allowed_operation_ids)
