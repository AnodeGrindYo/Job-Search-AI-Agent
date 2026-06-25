from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field


API_VERSION = "0.1.0"
API_DESCRIPTION = (
    "Local-first FastJobCrawler API for authenticated job-search workflows. "
    "Commercial contract foundations cover route classification, machine-readable "
    "errors, bounded pagination, idempotency headers, and async run status."
)


class APIError(BaseModel):
    code: str
    message: str
    details: dict[str, Any] | None = None
    request_id: str | None = None


class APIErrorEnvelope(BaseModel):
    error: APIError


class PaginationMetadata(BaseModel):
    limit: int = Field(ge=1)
    offset: int = Field(ge=0)
    total: int = Field(ge=0)
    has_more: bool


class PaginatedResponse(BaseModel):
    items: list[dict[str, Any]]
    pagination: PaginationMetadata
    # Compatibility fields kept while INIT-0156-B migrates consumers.
    data: list[dict[str, Any]]
    total: int = Field(ge=0)
    limit: int = Field(ge=1)
    offset: int = Field(ge=0)


ASYNC_STATUS_VALUES = (
    "queued",
    "running",
    "completed",
    "failed",
    "cancelled",
    "blocked",
    "skipped",
)

_LEGACY_WORKFLOW_STATUS_MAP = {
    "pending": "queued",
    "running": "running",
    "ok": "completed",
    "succeeded": "completed",
    "success": "completed",
    "completed": "completed",
    "error": "failed",
    "failed": "failed",
    "cancelled": "cancelled",
    "canceled": "cancelled",
    "blocked": "blocked",
    "skipped": "skipped",
}

IDEMPOTENCY_KEY_HEADER = "Idempotency-Key"


@dataclass(frozen=True)
class IdempotencyRequest:
    key: str
    payload_hash: str


def api_error_payload(
    *,
    code: str,
    message: str,
    details: dict[str, Any] | None = None,
    request_id: str | None = None,
) -> dict[str, Any]:
    return APIErrorEnvelope(
        error=APIError(
            code=code,
            message=message,
            details=details,
            request_id=request_id,
        )
    ).model_dump(exclude_none=True)


def api_error_response(
    status_code: int,
    *,
    code: str,
    message: str,
    details: dict[str, Any] | None = None,
    request_id: str | None = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=api_error_payload(
            code=code,
            message=message,
            details=details,
            request_id=request_id,
        ),
    )


def paginated_response(
    items: list[dict[str, Any]],
    *,
    limit: int,
    offset: int,
    total: int,
) -> dict[str, Any]:
    pagination = PaginationMetadata(
        limit=limit,
        offset=offset,
        total=total,
        has_more=offset + len(items) < total,
    )
    return PaginatedResponse(
        items=items,
        pagination=pagination,
        data=items,
        total=total,
        limit=limit,
        offset=offset,
    ).model_dump()


def normalize_async_status(status: str | None) -> str | None:
    if status is None:
        return None
    return _LEGACY_WORKFLOW_STATUS_MAP.get(status.strip().lower(), status)


def parse_idempotency_key(raw_value: str | None) -> str | None:
    if raw_value is None:
        return None
    value = raw_value.strip()
    if not value:
        raise ValueError("Idempotency-Key cannot be blank")
    if len(value) > 255:
        raise ValueError("Idempotency-Key cannot exceed 255 characters")
    return value


def build_payload_hash(payload: Any) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def build_idempotency_request(
    *,
    key: str | None,
    payload: Any,
) -> IdempotencyRequest | None:
    parsed_key = parse_idempotency_key(key)
    if parsed_key is None:
        return None
    return IdempotencyRequest(key=parsed_key, payload_hash=build_payload_hash(payload))


def idempotency_conflict_response(
    *,
    route_key: str,
    request_hash: str,
    stored_hash: str,
    request_id: str | None = None,
) -> JSONResponse:
    return api_error_response(
        409,
        code="IDEMPOTENCY_KEY_CONFLICT",
        message="Idempotency-Key was already used with a different request payload.",
        details={
            "route_key": route_key,
            "request_payload_hash": request_hash,
            "stored_payload_hash": stored_hash,
        },
        request_id=request_id,
    )


def replay_idempotency_response(
    *,
    status_code: int,
    response_payload: dict[str, Any],
) -> JSONResponse:
    return JSONResponse(status_code=status_code, content=response_payload)


async def target_profile_required_exception_handler(
    request: Request,
    exc: HTTPException,
) -> JSONResponse:
    if exc.detail != "TARGET_PROFILE_REQUIRED":
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail},
            headers=exc.headers,
        )
    return api_error_response(
        exc.status_code,
        code="TARGET_PROFILE_REQUIRED",
        message="A complete target profile is required before starting personalized automation.",
        details={"profile_step": "required"},
        request_id=request.headers.get("X-Request-ID"),
    )


STANDARD_ERROR_RESPONSES = {
    400: {"model": APIErrorEnvelope},
    401: {"model": APIErrorEnvelope},
    403: {"model": APIErrorEnvelope},
    404: {"model": APIErrorEnvelope},
    409: {"model": APIErrorEnvelope},
    422: {"model": APIErrorEnvelope},
    500: {"model": APIErrorEnvelope},
    503: {"model": APIErrorEnvelope},
}


ROUTE_CONTRACT_INVENTORY: dict[str, dict[str, str]] = {
    "assistant.py": {
        "auth_level": "auth_required",
        "contract_status": "needs_response_model",
    },
    "admin_console.py": {
        "auth_level": "admin_required",
        "contract_status": "deferred",
    },
    "admin_llm_observability.py": {
        "auth_level": "admin_required",
        "contract_status": "deferred",
    },
    "admin_llm_models.py": {
        "auth_level": "admin_required",
        "contract_status": "deferred",
    },
    "admin_reporting.py": {
        "auth_level": "admin_required",
        "contract_status": "deferred",
    },
    "admin_sources.py": {
        "auth_level": "admin_required",
        "contract_status": "deferred",
    },
    "admin_usage.py": {
        "auth_level": "admin_required",
        "contract_status": "deferred",
    },
    "applications.py": {
        "auth_level": "auth_required",
        "contract_status": "needs_idempotency",
    },
    "auth.py": {
        "auth_level": "public_and_admin_required",
        "contract_status": "needs_error_standardization",
    },
    "companies.py": {
        "auth_level": "auth_required",
        "contract_status": "needs_idempotency",
    },
    "cv.py": {
        "auth_level": "auth_required",
        "contract_status": "needs_idempotency",
    },
    "dashboard.py": {
        "auth_level": "auth_required",
        "contract_status": "needs_response_model",
    },
    "followup.py": {
        "auth_level": "auth_required",
        "contract_status": "needs_idempotency",
    },
    "forms.py": {
        "auth_level": "auth_required",
        "contract_status": "needs_idempotency",
    },
    "game.py": {
        "auth_level": "auth_required",
        "contract_status": "needs_response_model",
    },
    "github_skills.py": {
        "auth_level": "auth_required",
        "contract_status": "needs_idempotency",
    },
    "health.py": {
        "auth_level": "public",
        "contract_status": "good",
    },
    "infra.py": {
        "auth_level": "auth_required_and_admin_required",
        "contract_status": "deferred",
    },
    "interview.py": {
        "auth_level": "auth_required",
        "contract_status": "needs_idempotency",
    },
    "learning.py": {
        "auth_level": "auth_required",
        "contract_status": "needs_idempotency",
    },
    "onboarding.py": {
        "auth_level": "auth_required",
        "contract_status": "needs_error_standardization",
    },
    "openings.py": {
        "auth_level": "auth_required",
        "contract_status": "needs_response_model",
    },
    "profile.py": {
        "auth_level": "auth_required",
        "contract_status": "needs_pagination",
    },
    "settings.py": {
        "auth_level": "auth_required",
        "contract_status": "needs_response_model",
    },
    "telemetry.py": {
        "auth_level": "auth_required",
        "contract_status": "needs_response_model",
    },
    "sources.py": {
        "auth_level": "auth_required_and_admin_required",
        "contract_status": "needs_idempotency",
    },
    "workflow.py": {
        "auth_level": "auth_required",
        "contract_status": "needs_idempotency",
    },
    "workflow_clarifications.py": {
        "auth_level": "auth_required",
        "contract_status": "needs_response_model",
    },
    "workflow_composite.py": {
        "auth_level": "auth_required",
        "contract_status": "needs_idempotency",
    },
}
