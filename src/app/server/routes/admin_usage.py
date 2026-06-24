"""Admin usage & cost console — LLM token accounting for the business model.

All routes require is_admin=True. They expose per-user / per-model token
consumption and verified-profile cost, with a synthetic-vs-human scope so
automated test traffic can be separated from real beta testers.

Routes:
  GET /admin/usage/summary  - totals + per-model + per-user (scope filter)
  GET /admin/usage/events   - raw usage events (paginated)
  GET /admin/usage/pricing  - verified cost profiles
  GET /admin/usage/business-plan - real token distributions
"""
from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, Query

from app.auth.session import AuthUser, require_admin
from app.server.dependencies import get_db
from app.usage.business_plan import summarize_business_plan_usage
from app.usage.ledger import Scope, list_usage_events, summarize_usage
from app.usage.pricing import active_cost_profile_id, list_cost_profiles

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
    """Token totals, per-model and per-user breakdown with verified-profile cost."""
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
    """Return verified cost profiles. No profile is selected by default."""
    return {
        "data": {
            "active_profile_id": active_cost_profile_id(),
            "profiles": list_cost_profiles(),
            "note": "Costs are only calculated when FASTJOBCRAWLER_LLM_COST_PROFILE selects a verified profile.",
        }
    }


@router.get("/business-plan")
def get_business_plan_usage(
    scope: str = Query(default="human"),
    since: str | None = Query(default=None),
    cost_profile_id: str | None = Query(default=None),
    connection: sqlite3.Connection = Depends(get_db),
    admin: AuthUser = Depends(require_admin),
) -> dict:
    """Real token distributions for campaign/user business-plan modelling."""
    return {
        "data": summarize_business_plan_usage(
            connection,
            scope=_normalize_scope(scope),
            since=since,
            cost_profile_id=cost_profile_id,
        )
    }
