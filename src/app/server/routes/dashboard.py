from __future__ import annotations

import json
import sqlite3
from collections import defaultdict
from typing import Any

from fastapi import APIRouter, Depends, Query

from app.db.persistence import (
    WorkflowRunRecord,
    list_workflow_run_steps,
    list_workflow_runs,
)
from app.auth.session import AuthUser, get_current_user
from app.cv_profile import get_cv_profile
from app.qualification.profile import get_profile
from app.server.dependencies import get_db, get_runtime_config
from app.server.routes.openings import _list_openings
from app.sources.discovery_monitoring import build_discovery_monitoring_snapshot
from app.workers.continuous import is_stop_requested, read_lock


router = APIRouter(tags=["dashboard", "analytics"], dependencies=[Depends(get_current_user)])

DEFAULT_ANALYTICS_DAYS = 30
MAX_ANALYTICS_DAYS = 365
DEFAULT_SOURCES_LIMIT = 50
MAX_SOURCES_LIMIT = 500

RESPONSE_STATUSES = ("response", "interview", "offer", "accepted")
REMOTE_TYPES = ("full_remote", "hybrid", "remote")


def _safe_ratio(numerator: int, denominator: int) -> float:
    if denominator <= 0:
        return 0.0
    return round(numerator / denominator, 4)


def _load_summary_json(summary_json: str | None) -> dict[str, Any]:
    if not summary_json:
        return {}
    try:
        loaded = json.loads(summary_json)
    except json.JSONDecodeError:
        return {}
    return loaded if isinstance(loaded, dict) else {}


def _collect_int_values(payload: Any, field_name: str) -> int:
    total = 0
    if isinstance(payload, dict):
        for key, value in payload.items():
            if key == field_name and isinstance(value, (int, float)):
                total += int(value)
            else:
                total += _collect_int_values(value, field_name)
    elif isinstance(payload, list):
        for item in payload:
            total += _collect_int_values(item, field_name)
    return total


def _extract_cycle_deltas(last_run: WorkflowRunRecord | None) -> dict[str, int]:
    if last_run is None:
        return {
            "openings": 0,
            "qualified": 0,
            "applied": 0,
            "responses": 0,
        }

    summary = _load_summary_json(last_run.summary_json)
    embedded = summary.get("deltas_since_last_cycle")
    if isinstance(embedded, dict):
        return {
            "openings": int(embedded.get("openings", 0) or 0),
            "qualified": int(embedded.get("qualified", 0) or 0),
            "applied": int(embedded.get("applied", 0) or 0),
            "responses": int(embedded.get("responses", 0) or 0),
        }

    return {
        "openings": _collect_int_values(summary, "openings_added") + _collect_int_values(summary, "total_persisted"),
        "qualified": _collect_int_values(summary, "qualified") + _collect_int_values(summary, "openings_relevant"),
        "applied": _collect_int_values(summary, "applications_created") + _collect_int_values(summary, "applied"),
        "responses": _collect_int_values(summary, "responses"),
    }


def _count_applications_started(connection: sqlite3.Connection, *, user_id: int) -> int:
    row = connection.execute(
        """
        SELECT COUNT(*)
        FROM applications
        WHERE user_id = ?
          AND (applied_at IS NOT NULL OR status <> 'draft');
        """,
        (user_id,),
    ).fetchone()
    return int(row[0]) if row is not None else 0


def _count_application_responses(connection: sqlite3.Connection, *, user_id: int) -> int:
    placeholders = ", ".join("?" for _ in RESPONSE_STATUSES)
    row = connection.execute(
        f"""
        SELECT COUNT(*)
        FROM applications
        WHERE user_id = ?
          AND (result IS NOT NULL OR status IN ({placeholders}));
        """,
        (user_id, *RESPONSE_STATUSES),
    ).fetchone()
    return int(row[0]) if row is not None else 0


def _has_opening_scope(connection: sqlite3.Connection, *, user_id: int) -> bool:
    cv_profile = get_cv_profile(connection, user_id=user_id)
    if cv_profile is not None and (cv_profile.target_roles or cv_profile.core_skills):
        return True

    profile = get_profile(connection, user_id=user_id)
    if profile is None:
        return False
    remote_level = (profile.remote_level or "any").lower()
    return bool(
        profile.skills_required
        or profile.skills_nice_to_have
        or profile.onsite_zones
        or remote_level not in {"any", "indifferent", "none"}
    )


def _count_profiled_openings(
    connection: sqlite3.Connection,
    *,
    user_id: int,
    status: str | None,
) -> int:
    if not _has_opening_scope(connection, user_id=user_id):
        return 0
    _, total = _list_openings(
        connection,
        user_id=user_id,
        company_id=None,
        remote_type=None,
        contract_type=None,
        min_relevance=None,
        status=status,
        search=None,
        sort="relevance_score",
        order="desc",
        limit=1,
        offset=0,
    )
    return total


def _build_worker_status(runtime_config: Any) -> dict[str, Any]:
    data_dir = runtime_config.paths.data_dir
    lock_info = read_lock(data_dir)
    stop_requested = is_stop_requested(data_dir)

    if lock_info and stop_requested:
        state = "stopping"
        worker_status = "stop_requested"
    elif lock_info:
        state = "running"
        worker_status = "running"
    elif stop_requested:
        state = "stopping"
        worker_status = "stop_requested"
    else:
        state = "idle"
        worker_status = "idle"

    return {
        "state": state,
        "worker_status": worker_status,
        "lock_info": lock_info,
        "stop_requested": stop_requested,
    }


def _build_machine_metrics(
    connection: sqlite3.Connection,
    runtime_config: Any,
    *,
    user_id: int,
) -> dict[str, Any]:
    qualified_openings = _count_profiled_openings(
        connection,
        user_id=user_id,
        status="qualified",
    )
    applications_started = _count_applications_started(connection, user_id=user_id)
    responses_total = _count_application_responses(connection, user_id=user_id)

    remote_placeholders = ", ".join("?" for _ in REMOTE_TYPES)
    remote_row = connection.execute(
        f"""
        SELECT COUNT(*)
        FROM job_openings
        WHERE remote_type IN ({remote_placeholders});
        """,
        REMOTE_TYPES,
    ).fetchone()
    coverage_remote = int(remote_row[0]) if remote_row is not None else 0

    onsite_row = connection.execute(
        """
        SELECT COUNT(*)
        FROM job_openings
        WHERE remote_type = 'onsite';
        """
    ).fetchone()
    coverage_onsite = int(onsite_row[0]) if onsite_row is not None else 0

    countries_row = connection.execute(
        """
        SELECT COUNT(DISTINCT country_hint)
        FROM source_candidates
        WHERE country_hint IS NOT NULL AND TRIM(country_hint) <> '';
        """
    ).fetchone()
    coverage_countries = int(countries_row[0]) if countries_row is not None else 0

    worker = _build_worker_status(runtime_config)
    return {
        "state": worker["state"],
        "worker_status": worker["worker_status"],
        "stop_requested": worker["stop_requested"],
        "auto_send_rate": _safe_ratio(applications_started, qualified_openings),
        "response_rate": _safe_ratio(responses_total, applications_started),
        "coverage_remote": coverage_remote,
        "coverage_onsite": coverage_onsite,
        "coverage_countries": coverage_countries,
        "qualified_openings": qualified_openings,
        "applications_started": applications_started,
        "responses_total": responses_total,
    }


def _build_last_cycle(connection: sqlite3.Connection, *, user_id: int) -> dict[str, Any] | None:
    runs = list_workflow_runs(connection, user_id=user_id, limit=1)
    if not runs:
        return None

    last_run = runs[0]
    steps = []
    for step in list_workflow_run_steps(connection, last_run.id, user_id=user_id):
        steps.append(
            {
                "step_name": step.step_name,
                "status": step.status,
                "duration_seconds": step.duration_seconds,
            }
        )

    return {
        "workflow_run_id": last_run.id,
        "workflow_name": last_run.workflow_name,
        "status": last_run.status,
        "started_at": last_run.started_at,
        "finished_at": last_run.finished_at,
        "duration_seconds": last_run.duration_seconds,
        "triggered_by": last_run.triggered_by,
        "dry_run": bool(last_run.dry_run),
        "error_message": last_run.error_message,
        "steps": steps,
    }


@router.get("/dashboard")
def get_dashboard(
    connection: sqlite3.Connection = Depends(get_db),
    runtime_config: Any = Depends(get_runtime_config),
    current_user: AuthUser = Depends(get_current_user),
) -> dict[str, Any]:
    coverage_row = connection.execute(
        """
        SELECT
            (SELECT COUNT(*) FROM companies) AS companies,
            (SELECT COUNT(*) FROM sources_registry) AS sources,
            (SELECT COUNT(*) FROM source_candidates) AS candidates;
        """
    ).fetchone()

    machine = _build_machine_metrics(connection, runtime_config, user_id=current_user.id)
    openings_total = _count_profiled_openings(
        connection,
        user_id=current_user.id,
        status=None,
    )
    last_cycle = _build_last_cycle(connection, user_id=current_user.id)
    last_run = list_workflow_runs(connection, user_id=current_user.id, limit=1)
    deltas = _extract_cycle_deltas(last_run[0] if last_run else None)
    discovery_monitoring = build_discovery_monitoring_snapshot(connection)

    return {
        "data": {
            "counts": {
                "openings": openings_total,
                "qualified": machine["qualified_openings"],
                "applied": machine["applications_started"],
                "responses": machine["responses_total"],
                "companies": int(coverage_row[0]) if coverage_row is not None else 0,
                "sources": int(coverage_row[1]) if coverage_row is not None else 0,
                "candidates": int(coverage_row[2]) if coverage_row is not None else 0,
            },
            "machine_status": {
                "state": machine["state"],
                "auto_send_rate": machine["auto_send_rate"],
                "response_rate": machine["response_rate"],
                "coverage_remote": machine["coverage_remote"],
                "coverage_onsite": machine["coverage_onsite"],
                "coverage_countries": machine["coverage_countries"],
            },
            "deltas_since_last_cycle": deltas,
            "last_cycle": last_cycle,
            "worker_status": machine["worker_status"],
            "discovery_monitoring": discovery_monitoring,
        }
    }


@router.get("/analytics/discovery")
def get_discovery_analytics(
    days: int = Query(default=DEFAULT_ANALYTICS_DAYS, ge=1, le=MAX_ANALYTICS_DAYS),
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    modifier = f"-{days - 1} days"
    series: dict[str, dict[str, Any]] = defaultdict(
        lambda: {
            "date": "",
            "candidates_discovered": 0,
            "candidates_promoted": 0,
            "openings_discovered": 0,
            "companies_created": 0,
        }
    )

    def merge_rows(query: str, field_name: str, params: tuple[object, ...]) -> None:
        rows = connection.execute(query, params).fetchall()
        for day, count in rows:
            entry = series[day]
            entry["date"] = day
            entry[field_name] = int(count)

    merge_rows(
        """
        SELECT substr(first_seen_at, 1, 10) AS day, COUNT(*)
        FROM source_candidates
        WHERE date(first_seen_at) >= date('now', ?)
        GROUP BY substr(first_seen_at, 1, 10)
        ORDER BY day ASC;
        """,
        "candidates_discovered",
        (modifier,),
    )
    merge_rows(
        """
        SELECT substr(updated_at, 1, 10) AS day, COUNT(*)
        FROM source_candidates
        WHERE promoted_source_id IS NOT NULL
          AND date(updated_at) >= date('now', ?)
        GROUP BY substr(updated_at, 1, 10)
        ORDER BY day ASC;
        """,
        "candidates_promoted",
        (modifier,),
    )
    merge_rows(
        """
        SELECT substr(created_at, 1, 10) AS day, COUNT(*)
        FROM job_openings
        WHERE date(created_at) >= date('now', ?)
        GROUP BY substr(created_at, 1, 10)
        ORDER BY day ASC;
        """,
        "openings_discovered",
        (modifier,),
    )
    merge_rows(
        """
        SELECT substr(created_at, 1, 10) AS day, COUNT(*)
        FROM companies
        WHERE date(created_at) >= date('now', ?)
        GROUP BY substr(created_at, 1, 10)
        ORDER BY day ASC;
        """,
        "companies_created",
        (modifier,),
    )

    ordered = [series[key] for key in sorted(series)]
    totals = {
        "candidates_discovered": sum(item["candidates_discovered"] for item in ordered),
        "candidates_promoted": sum(item["candidates_promoted"] for item in ordered),
        "openings_discovered": sum(item["openings_discovered"] for item in ordered),
        "companies_created": sum(item["companies_created"] for item in ordered),
    }
    return {"data": {"days": days, "series": ordered, "totals": totals}}


@router.get("/analytics/discovery-monitoring")
def get_discovery_monitoring_analytics(
    limit_sessions: int = Query(default=10, ge=1, le=100),
    stale_after_hours: int = Query(default=24, ge=1, le=24 * 30),
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    return {
        "data": build_discovery_monitoring_snapshot(
            connection,
            limit_sessions=limit_sessions,
            stale_after_hours=stale_after_hours,
        )
    }


@router.get("/analytics/pipeline")
def get_pipeline_analytics(
    days: int = Query(default=DEFAULT_ANALYTICS_DAYS, ge=1, le=MAX_ANALYTICS_DAYS),
    connection: sqlite3.Connection = Depends(get_db),
    current_user: AuthUser = Depends(get_current_user),
) -> dict[str, Any]:
    modifier = f"-{days - 1} days"
    total_runs_row = connection.execute(
        """
        SELECT COUNT(DISTINCT wr.id)
        FROM workflow_runs wr
        WHERE wr.user_id = ?
          AND date(wr.started_at) >= date('now', ?);
        """,
        (current_user.id, modifier),
    ).fetchone()
    rows = connection.execute(
        """
        SELECT
            wrs.step_name,
            COUNT(*) AS total_count,
            SUM(CASE WHEN wrs.status = 'ok' THEN 1 ELSE 0 END) AS ok_count,
            SUM(CASE WHEN wrs.status = 'error' THEN 1 ELSE 0 END) AS error_count,
            AVG(wrs.duration_seconds) AS avg_duration_seconds,
            MAX(wrs.duration_seconds) AS max_duration_seconds
        FROM workflow_run_steps wrs
        INNER JOIN workflow_runs wr ON wr.id = wrs.workflow_run_id
        WHERE wr.user_id = ?
          AND date(wr.started_at) >= date('now', ?)
        GROUP BY wrs.step_name
        ORDER BY avg_duration_seconds DESC, wrs.step_name ASC;
        """,
        (current_user.id, modifier),
    ).fetchall()

    steps = [
        {
            "step_name": row[0],
            "total_count": int(row[1]),
            "ok_count": int(row[2] or 0),
            "error_count": int(row[3] or 0),
            "avg_duration_seconds": round(float(row[4] or 0.0), 4),
            "max_duration_seconds": round(float(row[5] or 0.0), 4),
        }
        for row in rows
    ]
    return {
        "data": {
            "days": days,
            "workflow_runs": int(total_runs_row[0]) if total_runs_row is not None else 0,
            "steps": steps,
        }
    }


@router.get("/analytics/sources")
def get_sources_analytics(
    limit: int = Query(default=DEFAULT_SOURCES_LIMIT, ge=1, le=MAX_SOURCES_LIMIT),
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    rows = connection.execute(
        """
        SELECT
            s.id,
            s.source_name,
            s.source_type,
            s.status,
            s.access_mode,
            s.success_rate,
            s.openings_extracted_count,
            s.openings_relevant_count,
            s.yield_score,
            s.last_yield_computed_at,
            COUNT(jo.id) AS current_openings_count
        FROM sources_registry s
        LEFT JOIN job_openings jo ON jo.source_id = s.id
        GROUP BY s.id
        ORDER BY COALESCE(s.yield_score, -1) DESC, s.id ASC
        LIMIT ?;
        """,
        (limit,),
    ).fetchall()

    sources = [
        {
            "source_id": int(row[0]),
            "source_name": row[1],
            "source_type": row[2],
            "status": row[3],
            "access_mode": row[4],
            "success_rate": row[5],
            "openings_extracted_count": int(row[6] or 0),
            "openings_relevant_count": int(row[7] or 0),
            "yield_score": row[8],
            "last_yield_computed_at": row[9],
            "current_openings_count": int(row[10] or 0),
        }
        for row in rows
    ]

    summary_row = connection.execute(
        """
        SELECT
            COUNT(*),
            SUM(CASE WHEN status = 'active' THEN 1 ELSE 0 END),
            AVG(yield_score)
        FROM sources_registry;
        """
    ).fetchone()
    return {
        "data": {
            "sources": sources,
            "summary": {
                "total_sources": int(summary_row[0]) if summary_row is not None else 0,
                "active_sources": int(summary_row[1]) if summary_row is not None else 0,
                "average_yield_score": round(float(summary_row[2] or 0.0), 4),
            },
        }
    }


@router.get("/analytics/funnel")
def get_funnel_analytics(
    connection: sqlite3.Connection = Depends(get_db),
    current_user: AuthUser = Depends(get_current_user),
) -> dict[str, Any]:
    openings_total = _count_profiled_openings(
        connection,
        user_id=current_user.id,
        status=None,
    )
    qualified_openings = _count_profiled_openings(
        connection,
        user_id=current_user.id,
        status="qualified",
    )
    applications_total = _count_applications_started(connection, user_id=current_user.id)
    responses_total = _count_application_responses(connection, user_id=current_user.id)

    interview_row = connection.execute(
        """
        SELECT COUNT(*)
        FROM applications
        WHERE user_id = ? AND status = 'interview';
        """,
        (current_user.id,),
    ).fetchone()
    status_rows = connection.execute(
        """
        SELECT status, COUNT(*)
        FROM applications
        WHERE user_id = ?
        GROUP BY status
        ORDER BY COUNT(*) DESC, status ASC;
        """,
        (current_user.id,),
    ).fetchall()

    interviews_total = int(interview_row[0]) if interview_row is not None else 0

    return {
        "data": {
            "openings_total": openings_total,
            "qualified_openings": qualified_openings,
            "applications_total": applications_total,
            "responses_total": responses_total,
            "interviews_total": interviews_total,
            "by_status": [
                {"status": row[0], "count": int(row[1])}
                for row in status_rows
            ],
            "conversion_rates": {
                "qualification_rate": _safe_ratio(qualified_openings, openings_total),
                "application_rate": _safe_ratio(applications_total, qualified_openings),
                "response_rate": _safe_ratio(responses_total, applications_total),
                "interview_rate": _safe_ratio(interviews_total, applications_total),
            },
        }
    }


@router.get("/analytics/machine")
def get_machine_analytics(
    connection: sqlite3.Connection = Depends(get_db),
    runtime_config: Any = Depends(get_runtime_config),
    current_user: AuthUser = Depends(get_current_user),
) -> dict[str, Any]:
    machine = _build_machine_metrics(connection, runtime_config, user_id=current_user.id)
    sources_row = connection.execute("SELECT COUNT(*) FROM sources_registry;").fetchone()
    candidates_row = connection.execute("SELECT COUNT(*) FROM source_candidates;").fetchone()
    return {
        "data": {
            "state": machine["state"],
            "worker_status": machine["worker_status"],
            "auto_send_rate": machine["auto_send_rate"],
            "response_rate": machine["response_rate"],
            "coverage_remote": machine["coverage_remote"],
            "coverage_onsite": machine["coverage_onsite"],
            "coverage_countries": machine["coverage_countries"],
            "qualified_openings": machine["qualified_openings"],
            "applications_started": machine["applications_started"],
            "responses_total": machine["responses_total"],
            "sources_total": int(sources_row[0]) if sources_row is not None else 0,
            "candidates_total": int(candidates_row[0]) if candidates_row is not None else 0,
        }
    }
