"""Admin usage & cost console — LLM token accounting for the business model.

All routes require is_admin=True. They expose per-user / per-model token
consumption and estimated cost, with a synthetic-vs-human scope so automated
test traffic can be separated from real beta testers.

Routes:
  GET /admin/usage/summary  - totals + per-model + per-user (scope filter)
  GET /admin/usage/events   - raw usage events (paginated)
  GET /admin/usage/pricing  - the estimated rate card used for cost figures
"""
from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, Query

from app.auth.session import AuthUser, require_admin
from app.server.dependencies import get_db
from app.usage.ledger import Scope, list_usage_events, summarize_usage
from app.usage.pricing import DEFAULT_RATE, MODEL_RATES

router = APIRouter(prefix="/admin/usage", tags=["admin", "usage"])

_SCOPES = ("all", "human", "synthetic")


def _normalize_scope(scope: str) -> Scope:
    return scope if scope in _SCOPES else "all"


@router.get("/summary")
def get_usage_summary(
    scope: str = Query(default="all"),
    since: str | None = Query(default=None),
    connection: sqlite3.Connection = Depends(get_db),
    admin: AuthUser = Depends(require_admin),
) -> dict:
    """Token totals, per-model and per-user breakdown with estimated cost."""
    return {"data": summarize_usage(connection, scope=_normalize_scope(scope), since=since)}


@router.get("/events")
def get_usage_events(
    scope: str = Query(default="all"),
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    since: str | None = Query(default=None),
    connection: sqlite3.Connection = Depends(get_db),
    admin: AuthUser = Depends(require_admin),
) -> dict:
    """Paginated raw usage events (most recent first)."""
    return list_usage_events(
        connection,
        scope=_normalize_scope(scope),
        limit=limit,
        offset=offset,
        since=since,
    )


@router.get("/pricing")
def get_usage_pricing(
    admin: AuthUser = Depends(require_admin),
) -> dict:
    """Return the estimated rate card (USD per 1M tokens) used for cost figures."""
    return {
        "data": {
            "currency": "USD",
            "unit": "per_1m_tokens",
            "default_rate": DEFAULT_RATE,
            "model_rates": MODEL_RATES,
            "note": (
                "Local inference has no per-token invoice; these are planning "
                "estimates of equivalent hosted cost, not actual charges."
            ),
        }
    }
