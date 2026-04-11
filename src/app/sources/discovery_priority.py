"""Deterministic priority scoring for discovery candidates.

This module turns already-persisted discovery signals into an explicit
priority score that can drive review and promotion ordering without
introducing hidden learned state.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from app.db.persistence import SourceCandidateRecord


@dataclass(frozen=True, slots=True)
class DiscoverySessionPriorityStats:
    discovery_session_id: str
    total_candidates: int
    promotable_candidates: int
    accepted_candidates: int
    rejected_candidates: int
    duplicate_candidates: int
    promoted_candidates: int
    session_quality_score: float


@dataclass(frozen=True, slots=True)
class DiscoveryCandidatePriority:
    candidate_id: int
    priority_score: float
    priority_band: str
    priority_reasons: tuple[str, ...]
    session_quality_score: float | None


def _clamp(value: float, *, lower: float = 0.0, upper: float = 1.0) -> float:
    return max(lower, min(upper, value))


def _priority_band(score: float) -> str:
    if score >= 0.75:
        return "high"
    if score >= 0.45:
        return "medium"
    return "low"


def _compute_session_quality_score(
    *,
    total_candidates: int,
    promotable_candidates: int,
    accepted_candidates: int,
    rejected_candidates: int,
    duplicate_candidates: int,
    promoted_candidates: int,
) -> float:
    if total_candidates <= 0:
        return 0.5

    total = float(total_candidates)
    score = 0.45
    score += 0.20 * (promoted_candidates / total)
    score += 0.15 * (accepted_candidates / total)
    score += 0.10 * (promotable_candidates / total)
    score -= 0.20 * (rejected_candidates / total)
    score -= 0.15 * (duplicate_candidates / total)
    return round(_clamp(score), 4)


def build_discovery_session_priority_stats(
    connection: sqlite3.Connection,
    *,
    discovery_session_ids: tuple[str, ...] | list[str] | set[str],
) -> dict[str, DiscoverySessionPriorityStats]:
    session_ids = tuple(
        sorted(
            {
                session_id
                for session_id in discovery_session_ids
                if isinstance(session_id, str) and session_id.strip()
            }
        )
    )
    if not session_ids:
        return {}

    placeholders = ", ".join("?" for _ in session_ids)
    rows = connection.execute(
        f"""
        SELECT
            discovery_session_id,
            COUNT(*) AS total_candidates,
            SUM(CASE WHEN is_promotable = 1 THEN 1 ELSE 0 END) AS promotable_candidates,
            SUM(CASE WHEN review_status = 'accepted' THEN 1 ELSE 0 END) AS accepted_candidates,
            SUM(CASE WHEN review_status = 'rejected' THEN 1 ELSE 0 END) AS rejected_candidates,
            SUM(
                CASE
                    WHEN duplicate_of_candidate_id IS NOT NULL OR duplicate_of_source_id IS NOT NULL
                    THEN 1 ELSE 0
                END
            ) AS duplicate_candidates,
            SUM(CASE WHEN promoted_source_id IS NOT NULL THEN 1 ELSE 0 END) AS promoted_candidates
        FROM source_candidates
        WHERE discovery_session_id IN ({placeholders})
        GROUP BY discovery_session_id;
        """,
        session_ids,
    ).fetchall()

    stats_by_session: dict[str, DiscoverySessionPriorityStats] = {}
    for row in rows:
        session_id = str(row[0])
        total_candidates = int(row[1] or 0)
        promotable_candidates = int(row[2] or 0)
        accepted_candidates = int(row[3] or 0)
        rejected_candidates = int(row[4] or 0)
        duplicate_candidates = int(row[5] or 0)
        promoted_candidates = int(row[6] or 0)
        stats_by_session[session_id] = DiscoverySessionPriorityStats(
            discovery_session_id=session_id,
            total_candidates=total_candidates,
            promotable_candidates=promotable_candidates,
            accepted_candidates=accepted_candidates,
            rejected_candidates=rejected_candidates,
            duplicate_candidates=duplicate_candidates,
            promoted_candidates=promoted_candidates,
            session_quality_score=_compute_session_quality_score(
                total_candidates=total_candidates,
                promotable_candidates=promotable_candidates,
                accepted_candidates=accepted_candidates,
                rejected_candidates=rejected_candidates,
                duplicate_candidates=duplicate_candidates,
                promoted_candidates=promoted_candidates,
            ),
        )
    return stats_by_session


def compute_discovery_candidate_priority(
    candidate: SourceCandidateRecord,
    *,
    session_stats: DiscoverySessionPriorityStats | None = None,
) -> DiscoveryCandidatePriority:
    from app.sources.discovery import compute_combined_score

    heuristic = float(candidate.confidence_score or 0.0)
    combined_score = compute_combined_score(heuristic, llm_score=candidate.llm_score)
    score = combined_score * 0.55
    reasons = [f"combined_confidence={combined_score:.4f}"]

    if candidate.is_promotable:
        score += 0.08
        reasons.append("promotable")
    else:
        score -= 0.08
        reasons.append("not_promotable")

    review_status = (candidate.review_status or "pending").strip().lower()
    if review_status == "accepted":
        score += 0.20
        reasons.append("review=accepted")
    elif review_status == "rejected":
        score -= 0.35
        reasons.append("review=rejected")
    else:
        reasons.append("review=pending")

    if candidate.duplicate_of_source_id is not None:
        score -= 0.25
        reasons.append("duplicate_of_source")
    elif candidate.duplicate_of_candidate_id is not None:
        score -= 0.18
        reasons.append("duplicate_of_candidate")
    else:
        score += 0.05
        reasons.append("non_duplicate")

    if candidate.promoted_source_id is not None:
        score -= 0.20
        reasons.append("already_promoted")

    candidate_type = (candidate.source_type_candidate or "unknown").strip().lower()
    if candidate_type in {"company_careers_hub", "careers_site", "company_careers", "ats_endpoint"}:
        score += 0.05
        reasons.append(f"type={candidate_type}:direct_hiring")
    elif candidate_type == "aggregator":
        score -= 0.05
        reasons.append("type=aggregator")
    else:
        reasons.append(f"type={candidate_type}")

    session_quality_score: float | None = None
    if session_stats is not None:
        session_quality_score = session_stats.session_quality_score
        score += session_quality_score * 0.20
        reasons.append(f"session_quality={session_quality_score:.4f}")

    final_score = round(_clamp(score), 4)
    return DiscoveryCandidatePriority(
        candidate_id=candidate.id,
        priority_score=final_score,
        priority_band=_priority_band(final_score),
        priority_reasons=tuple(reasons),
        session_quality_score=session_quality_score,
    )


def rank_source_candidates(
    connection: sqlite3.Connection,
    candidates: tuple[SourceCandidateRecord, ...] | list[SourceCandidateRecord],
) -> tuple[SourceCandidateRecord, ...]:
    priority_map = score_source_candidates(connection, candidates)
    return tuple(
        sorted(
            candidates,
            key=lambda candidate: (
                -(priority_map[candidate.id].priority_score),
                candidate.domain or "",
                candidate.discovered_url,
                candidate.id,
            ),
        )
    )


def score_source_candidates(
    connection: sqlite3.Connection,
    candidates: tuple[SourceCandidateRecord, ...] | list[SourceCandidateRecord],
) -> dict[int, DiscoveryCandidatePriority]:
    session_ids = {
        candidate.discovery_session_id
        for candidate in candidates
        if candidate.discovery_session_id
    }
    stats_by_session = build_discovery_session_priority_stats(
        connection,
        discovery_session_ids=session_ids,
    )

    scores: dict[int, DiscoveryCandidatePriority] = {}
    for candidate in candidates:
        session_stats = None
        if candidate.discovery_session_id is not None:
            session_stats = stats_by_session.get(candidate.discovery_session_id)
        scores[candidate.id] = compute_discovery_candidate_priority(
            candidate,
            session_stats=session_stats,
        )
    return scores
