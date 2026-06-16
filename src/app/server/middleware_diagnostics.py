from __future__ import annotations

from time import perf_counter
from typing import Any

from fastapi import FastAPI, Request

from app.auth.session import AuthUser
from app.db import connect_database
from app.observability.correlation import correlation_context
from app.observability.diagnostics import DiagEvent, log_event
from app.observability.redaction import redact


def _loggable_http_path(path: str) -> bool:
    return path == "/health" or path.startswith("/api/")


def _request_detail(request: Request, *, response_status: int | None = None) -> dict[str, Any]:
    client_host = None
    if request.client is not None:
        client_host = request.client.host
    detail: dict[str, Any] = {
        "method": request.method,
        "path": request.url.path,
        "query_keys": sorted(request.query_params.keys()),
        "client_host": client_host,
    }
    if response_status is not None:
        detail["http_status"] = response_status
    return detail


def install_diagnostics_middleware(app: FastAPI) -> None:
    @app.middleware("http")
    async def diagnostics_middleware(request: Request, call_next):
        path = request.url.path
        incoming_cid = (
            request.headers.get("X-Request-ID")
            or request.headers.get("X-Correlation-ID")
        )

        with correlation_context(incoming_cid) as correlation_id:
            request.state.correlation_id = correlation_id
            started_at = perf_counter()
            try:
                response = await call_next(request)
            except Exception as exc:
                duration_ms = round((perf_counter() - started_at) * 1000.0, 2)
                if _loggable_http_path(path):
                    connection = connect_database(app.state.sqlite_path)
                    try:
                        auth_user = getattr(request.state, "auth_user", None)
                        user_id = auth_user.id if isinstance(auth_user, AuthUser) else None
                        log_event(
                            connection,
                            DiagEvent(
                                event_type="api_error",
                                level="error",
                                route=path,
                                user_id=user_id,
                                status="uncaught_exception",
                                duration_ms=duration_ms,
                                detail=_request_detail(request),
                                error_class=exc.__class__.__name__,
                                error_summary=redact(str(exc))[:300],
                            ),
                        )
                        connection.commit()
                    finally:
                        connection.close()
                raise

            response.headers.setdefault("X-Request-ID", correlation_id)
            response.headers.setdefault("X-Correlation-ID", correlation_id)

            if not _loggable_http_path(path):
                return response

            duration_ms = round((perf_counter() - started_at) * 1000.0, 2)
            status_code = int(response.status_code)
            if status_code >= 500:
                level = "error"
                event_type = "api_error"
            elif status_code >= 400:
                level = "warning"
                event_type = "api_error"
            else:
                level = "info"
                event_type = "api_request"

            auth_user = getattr(request.state, "auth_user", None)
            user_id = auth_user.id if isinstance(auth_user, AuthUser) else None
            connection = connect_database(app.state.sqlite_path)
            try:
                log_event(
                    connection,
                    DiagEvent(
                        event_type=event_type,
                        level=level,
                        route=path,
                        user_id=user_id,
                        status="ok" if status_code < 400 else f"http_{status_code}",
                        duration_ms=duration_ms,
                        detail=_request_detail(request, response_status=status_code),
                        error_summary=(
                            f"HTTP {status_code} on {request.method} {path}"
                            if status_code >= 400
                            else None
                        ),
                    ),
                )
                connection.commit()
            finally:
                connection.close()

            return response
