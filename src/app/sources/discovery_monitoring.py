"""Read-only monitoring and alerting for discovery sessions.

This module reuses persisted discovery traces, candidate review state,
duplicate metadata, and deterministic priority scores to produce
auditable monitoring snapshots without introducing a second control plane.
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

from app.db.persistence.source_candidates import list_source_candidates
from app.sources.discovery_priority import (
    build_discovery_session_priority_stats,
    score_source_candidates,
)


DISCOVERY_RUN_TYPES = (
    "sources_discover_candidates",
    "sources_harvest_discovery",
    "sources_discover_active",
)

HIGH_PRIORITY_THRESHOLD = 0.75


@dataclass(frozen=True, slots=True)
class DiscoveryAlert:
    alert_code: str
    severity: str
    message: str
    discovery_session_id: str | None = None
    metrics: dict[str, float | int | str | None] | None = None


@dataclass(frozen=True, slots=True)
class DiscoverySessionMonitoring:
    discovery_session_id: str
    run_type: str
    started_at: str
    finished_at: str | None
    status: str
    errors_count: int
    sources_checked: int
    candidates_logged: int
    total_candidates: int
    promotable_candidates: int
    accepted_candidates: int
    rejected_candidates: int
    duplicate_candidates: int
    promoted_candidates: int
    high_priority_pending_candidates: int
    average_priority_score: float
    session_quality_score: float


def _safe_json_dict(value: str | None) -> dict[str, Any]:
    if not value:
        return {}
    try:
        loaded = json.loads(value)
    except json.JSONDecodeError:
        return {}
    return loaded if isinstance(loaded, dict) else {}


def _parse_timestamp(value: str | None) -> datetime | None:
    if not value or not isinstance(value, str):
        return None
    normalized = value.strip()
    if not normalized:
        return None
    if normalized.endswith("Z"):
        normalized = normalized[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _candidate_priority_summary(
    connection: sqlite3.Connection,
    *,
    discovery_session_id: str,
) -> tuple[int, float]:
    candidates = list_source_candidates(
        connection,
        discovery_session_id=discovery_session_id,
    )
    if not candidates:
        return (0, 0.0)

    priority_map = score_source_candidates(connection, candidates)
    high_priority_pending = 0
    total_priority = 0.0
    for candidate in candidates:
        priority = priority_map[candidate.id]
        total_priority += priority.priority_score
        if (
            candidate.review_status == "pending"
            and candidate.promoted_source_id is None
            and priority.priority_score >= HIGH_PRIORITY_THRESHOLD
        ):
            high_priority_pending += 1
    average_priority = round(total_priority / len(candidates), 4)
    return (high_priority_pending, average_priority)


def build_discovery_monitoring_snapshot(
    connection: sqlite3.Connection,
    *,
    limit_sessions: int = 10,
    stale_after_hours: int = 24,
) -> dict[str, object]:
    placeholders = ", ".join("?" for _ in DISCOVERY_RUN_TYPES)
    rows = connection.execute(
        f"""
        SELECT id, run_type, started_at, finished_at, sources_checked, errors_count, summary, status
        FROM execution_logs
        WHERE run_type IN ({placeholders})
        ORDER BY started_at DESC, id DESC
        LIMIT ?;
        """,
        (*DISCOVERY_RUN_TYPES, int(limit_sessions)),
    ).fetchall()

    session_ids: list[str] = []
    log_payloads: list[tuple[int, str, str, str | None, int, int, dict[str, Any], str]] = []
    for row in rows:
        summary = _safe_json_dict(row[6])
        discovery_session_id = summary.get("discovery_session_id")
        if isinstance(discovery_session_id, str) and discovery_session_id.strip():
            session_ids.append(discovery_session_id)
            log_payloads.append(
                (
                    int(row[0]),
                    str(row[1]),
                    str(row[2]),
                    str(row[3]) if row[3] is not None else None,
                    int(row[4] or 0),
                    int(row[5] or 0),
                    summary,
                    str(row[7]),
                )
            )

    stats_by_session = build_discovery_session_priority_stats(
        connection,
        discovery_session_ids=session_ids,
    )

    sessions: list[DiscoverySessionMonitoring] = []
    alerts: list[DiscoveryAlert] = []

    for _, run_type, started_at, finished_at, sources_checked, errors_count, summary, status in log_payloads:
        discovery_session_id = str(summary["discovery_session_id"])
        stats = stats_by_session.get(discovery_session_id)
        high_priority_pending, average_priority = _candidate_priority_summary(
            connection,
            discovery_session_id=discovery_session_id,
        )
        candidates_logged = int(
            summary.get(
                "candidates_discovered",
                summary.get("candidates_persisted", 0),
            ) or 0
        )
        total_candidates = stats.total_candidates if stats is not None else 0
        promotable_candidates = stats.promotable_candidates if stats is not None else 0
        accepted_candidates = stats.accepted_candidates if stats is not None else 0
        rejected_candidates = stats.rejected_candidates if stats is not None else 0
        duplicate_candidates = stats.duplicate_candidates if stats is not None else 0
        promoted_candidates = stats.promoted_candidates if stats is not None else 0
        session_quality_score = stats.session_quality_score if stats is not None else 0.0

        session = DiscoverySessionMonitoring(
            discovery_session_id=discovery_session_id,
            run_type=run_type,
            started_at=started_at,
            finished_at=finished_at,
            status=status,
            errors_count=errors_count,
            sources_checked=sources_checked,
            candidates_logged=candidates_logged,
            total_candidates=total_candidates,
            promotable_candidates=promotable_candidates,
            accepted_candidates=accepted_candidates,
            rejected_candidates=rejected_candidates,
            duplicate_candidates=duplicate_candidates,
            promoted_candidates=promoted_candidates,
            high_priority_pending_candidates=high_priority_pending,
            average_priority_score=average_priority,
            session_quality_score=session_quality_score,
        )
        sessions.append(session)

        if status != "ok" or errors_count > 0:
            alerts.append(
                DiscoveryAlert(
                    alert_code="discovery_run_partial",
                    severity="warning",
                    message=(
                        f"Discovery session {discovery_session_id} ended with status "
                        f"{status} and {errors_count} logged errors."
                    ),
                    discovery_session_id=discovery_session_id,
                    metrics={"errors_count": errors_count, "status": status},
                )
            )

        if total_candidates > 0:
            duplicate_rate = duplicate_candidates / total_candidates
            if duplicate_rate >= 0.5:
                alerts.append(
                    DiscoveryAlert(
                        alert_code="duplicate_spike",
                        severity="warning",
                        message=(
                            f"Discovery session {discovery_session_id} produced a high duplicate rate."
                        ),
                        discovery_session_id=discovery_session_id,
                        metrics={
                            "duplicate_rate": round(duplicate_rate, 4),
                            "duplicate_candidates": duplicate_candidates,
                            "total_candidates": total_candidates,
                        },
                    )
                )

            reviewed_total = accepted_candidates + rejected_candidates
            if reviewed_total >= 3:
                rejection_rate = rejected_candidates / reviewed_total
                if rejection_rate >= 0.6:
                    alerts.append(
                        DiscoveryAlert(
                            alert_code="review_rejection_spike",
                            severity="warning",
                            message=(
                                f"Discovery session {discovery_session_id} has a high manual rejection rate."
                            ),
                            discovery_session_id=discovery_session_id,
                            metrics={
                                "rejection_rate": round(rejection_rate, 4),
                                "rejected_candidates": rejected_candidates,
                                "reviewed_candidates": reviewed_total,
                            },
                        )
                    )

        if session_quality_score < 0.35 and total_candidates > 0:
            alerts.append(
                DiscoveryAlert(
                    alert_code="low_session_quality",
                    severity="warning",
                    message=(
                        f"Discovery session {discovery_session_id} has low observed quality."
                    ),
                    discovery_session_id=discovery_session_id,
                    metrics={"session_quality_score": session_quality_score},
                )
            )

        if high_priority_pending >= 3:
            alerts.append(
                DiscoveryAlert(
                    alert_code="high_priority_review_backlog",
                    severity="warning",
                    message=(
                        f"Discovery session {discovery_session_id} has a pending high-priority review backlog."
                    ),
                    discovery_session_id=discovery_session_id,
                    metrics={"high_priority_pending_candidates": high_priority_pending},
                )
            )

    latest_started_at = sessions[0].started_at if sessions else None
    latest_started_dt = _parse_timestamp(latest_started_at)
    if latest_started_dt is None:
        alerts.append(
            DiscoveryAlert(
                alert_code="no_recent_discovery",
                severity="warning",
                message="No recent discovery session is available in execution logs.",
                metrics={"stale_after_hours": stale_after_hours},
            )
        )
    else:
        now = datetime.now(timezone.utc)
        if latest_started_dt < now - timedelta(hours=stale_after_hours):
            alerts.append(
                DiscoveryAlert(
                    alert_code="stale_discovery",
                    severity="warning",
                    message="Discovery pipeline has not produced a recent session.",
                    discovery_session_id=sessions[0].discovery_session_id if sessions else None,
                    metrics={
                        "latest_started_at": latest_started_at,
                        "stale_after_hours": stale_after_hours,
                    },
                )
            )

    backlog_candidates = list_source_candidates(connection)
    backlog_priority_map = score_source_candidates(connection, backlog_candidates)
    high_priority_backlog = 0
    for candidate in backlog_candidates:
        priority = backlog_priority_map[candidate.id]
        if (
            candidate.promoted_source_id is None
            and candidate.review_status == "pending"
            and priority.priority_score >= HIGH_PRIORITY_THRESHOLD
        ):
            high_priority_backlog += 1

    if high_priority_backlog >= 5:
        alerts.append(
            DiscoveryAlert(
                alert_code="global_high_priority_backlog",
                severity="critical",
                message="Global discovery backlog contains too many pending high-priority candidates.",
                metrics={"high_priority_backlog": high_priority_backlog},
            )
        )

    average_session_quality = 0.0
    if sessions:
        average_session_quality = round(
            sum(session.session_quality_score for session in sessions) / len(sessions),
            4,
        )

    alerts.sort(
        key=lambda alert: (
            {"critical": 0, "warning": 1, "info": 2}.get(alert.severity, 9),
            alert.alert_code,
            alert.discovery_session_id or "",
        )
    )

    return {
        "summary": {
            "recent_sessions": len(sessions),
            "latest_session_id": sessions[0].discovery_session_id if sessions else None,
            "latest_started_at": latest_started_at,
            "average_session_quality_score": average_session_quality,
            "high_priority_backlog": high_priority_backlog,
            "alerts_total": len(alerts),
        },
        "alerts": [asdict(alert) for alert in alerts],
        "sessions": [asdict(session) for session in sessions],
    }
