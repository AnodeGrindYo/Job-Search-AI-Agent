"""Infrastructure / topology routes (INIT-0139).

GET /infra/topology        - server capability snapshot (admin only)
GET /infra/topology/brief  - brief capability for workflow scheduling (any auth)
"""

from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, Request

from app.auth.session import AuthUser, get_current_user, require_admin
from app.server.dependencies import get_db
from app.infra.topology import OLLAMA_DEFAULT_URL, resolve_server_topology

router = APIRouter(prefix="/infra", tags=["infra"])


@router.get("/topology")
def get_topology(
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
    admin: AuthUser = Depends(require_admin),
) -> dict:
    """Full server topology snapshot (admin only — may include sensitive infra detail)."""
    # connection is injected via Depends(get_db)
    from app.config import load_config
    config = None
    try:
        config = load_config()
    except Exception:
        pass

    primary_model = config.llm.primary_model if config else None
    topology = resolve_server_topology(primary_model=primary_model)

    # Audit the probe
    if connection is not None:
        from app.observability.diagnostics import DiagEvent, log_event
        log_event(connection, DiagEvent(
            event_type="system",
            level="info",
            route="/infra/topology",
            user_id=admin.id,
            status="ok",
            detail={
                "inference_status": topology.inference.status,
                "accelerator_detected": topology.accelerator.detected,
                "is_capable": topology.is_capable_for_automation,
            },
        ))

    return topology.to_dict()


@router.get("/topology/brief")
def get_topology_brief(
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
) -> dict:
    """Brief capability report for workflow scheduling.

    Returns only the fields needed for scheduling decisions — no detailed
    infra metadata that should be admin-only.
    """
    from app.config import load_config
    config = None
    try:
        config = load_config()
    except Exception:
        pass

    primary_model = config.llm.primary_model if config else None
    topology = resolve_server_topology(
        primary_model=primary_model,
        probe_accelerator=False,  # skip GPU probe for fast scheduling check
    )

    return {
        "inference_available": topology.inference.ollama_available,
        "inference_status": topology.inference.status,
        "primary_model_available": topology.inference.primary_model_available,
        "is_capable_for_automation": topology.is_capable_for_automation,
        "max_concurrent_workflows": topology.execution.max_concurrent_workflows,
        "max_concurrent_crawls": topology.execution.max_concurrent_crawls,
        "degraded": topology.degraded,
    }
