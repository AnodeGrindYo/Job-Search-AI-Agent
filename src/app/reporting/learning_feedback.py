"""Deterministic reporting for application outcome feedback."""

from __future__ import annotations

import sqlite3
from collections import defaultdict
from typing import Any

from app.db.persistence import (
    LearningFeedbackValidationError,
    VALID_FEEDBACK_OUTCOMES,
    VALID_FEEDBACK_SOURCES,
)


OUTCOME_ORDER = ("reply", "interview", "offer", "refusal", "silence", "withdrawn", "unknown")
POSITIVE_OUTCOMES = frozenset({"reply", "interview", "offer"})
NEGATIVE_OUTCOMES = frozenset({"refusal", "withdrawn"})
DIMENSION_FIELDS = ("channel", "template", "cv_version", "message_version", "contact_used")
DEFAULT_MIN_FEEDBACK = 5
DEFAULT_MIN_GROUP_SIZE = 3
DEFAULT_DIMENSION_LIMIT = 5


def _safe_rate(numerator: int, denominator: int) -> float:
    if denominator <= 0:
        return 0.0
    return round(numerator / denominator, 4)


def _build_filter_clause(
    *,
    user_id: int | None,
    application_id: int | None,
    company_id: int | None,
    job_opening_id: int | None,
    cv_document_id: int | None,
    source: str | None,
) -> tuple[str, list[object], dict[str, object]]:
    filters: list[str] = []
    params: list[object] = []
    applied: dict[str, object] = {}

    if application_id is not None:
        filters.append("application_id = ?")
        params.append(application_id)
        applied["application_id"] = application_id
    if user_id is not None:
        filters.append("user_id = ?")
        params.append(user_id)
    if company_id is not None:
        filters.append("company_id = ?")
        params.append(company_id)
        applied["company_id"] = company_id
    if job_opening_id is not None:
        filters.append("job_opening_id = ?")
        params.append(job_opening_id)
        applied["opening_id"] = job_opening_id
    if cv_document_id is not None:
        filters.append("cv_document_id = ?")
        params.append(cv_document_id)
        applied["cv_document_id"] = cv_document_id
    if source is not None:
        if source not in VALID_FEEDBACK_SOURCES:
            allowed = ", ".join(sorted(VALID_FEEDBACK_SOURCES))
            raise LearningFeedbackValidationError(
                f"unsupported feedback source {source!r}; expected one of: {allowed}"
            )
        filters.append("source = ?")
        params.append(source)
        applied["source"] = source

    where_clause = f" WHERE {' AND '.join(filters)}" if filters else ""
    return where_clause, params, applied


def _empty_outcome_counts() -> dict[str, int]:
    return {outcome: 0 for outcome in OUTCOME_ORDER}


def _build_rates(outcomes: dict[str, int], total: int) -> dict[str, float]:
    response_count = sum(outcomes[outcome] for outcome in POSITIVE_OUTCOMES)
    return {
        "response_rate": _safe_rate(response_count, total),
        "reply_rate": _safe_rate(outcomes["reply"], total),
        "interview_rate": _safe_rate(outcomes["interview"], total),
        "offer_rate": _safe_rate(outcomes["offer"], total),
        "refusal_rate": _safe_rate(outcomes["refusal"], total),
        "silence_rate": _safe_rate(outcomes["silence"], total),
        "withdrawn_rate": _safe_rate(outcomes["withdrawn"], total),
        "unknown_rate": _safe_rate(outcomes["unknown"], total),
    }


def _dimension_rows(
    connection: sqlite3.Connection,
    *,
    field_name: str,
    where_clause: str,
    params: list[object],
    min_group_size: int,
    limit: int,
) -> list[dict[str, Any]]:
    if field_name not in DIMENSION_FIELDS:
        raise ValueError(f"unsupported feedback dimension: {field_name}")

    rows = connection.execute(
        f"""
        SELECT
            COALESCE(NULLIF(TRIM({field_name}), ''), '(missing)') AS value,
            outcome,
            COUNT(*) AS total
        FROM learning_feedback
        {where_clause}
        GROUP BY value, outcome;
        """,
        params,
    ).fetchall()

    grouped: dict[str, dict[str, Any]] = defaultdict(
        lambda: {"value": "", "total": 0, "outcomes": _empty_outcome_counts()}
    )
    for value, outcome, count in rows:
        outcome_key = str(outcome)
        if outcome_key not in VALID_FEEDBACK_OUTCOMES:
            continue
        item = grouped[str(value)]
        item["value"] = str(value)
        item["total"] += int(count)
        item["outcomes"][outcome_key] = int(count)

    dimension_items: list[dict[str, Any]] = []
    for item in grouped.values():
        total = int(item["total"])
        response_count = sum(item["outcomes"][outcome] for outcome in POSITIVE_OUTCOMES)
        negative_count = sum(item["outcomes"][outcome] for outcome in NEGATIVE_OUTCOMES)
        dimension_items.append(
            {
                "value": item["value"],
                "total": total,
                "meets_sample_floor": total >= min_group_size,
                "response_count": response_count,
                "negative_count": negative_count,
                "outcomes": item["outcomes"],
                "rates": {
                    "response_rate": _safe_rate(response_count, total),
                    "negative_rate": _safe_rate(negative_count, total),
                    "silence_rate": _safe_rate(item["outcomes"]["silence"], total),
                },
            }
        )

    dimension_items.sort(
        key=lambda item: (
            -int(item["total"]),
            -int(item["response_count"]),
            str(item["value"]),
        )
    )
    return dimension_items[:limit]


def _build_dimension_summaries(
    connection: sqlite3.Connection,
    *,
    where_clause: str,
    params: list[object],
    min_group_size: int,
    limit: int,
) -> dict[str, list[dict[str, Any]]]:
    return {
        field_name: _dimension_rows(
            connection,
            field_name=field_name,
            where_clause=where_clause,
            params=params,
            min_group_size=min_group_size,
            limit=limit,
        )
        for field_name in DIMENSION_FIELDS
    }


def _leading_sampled_group(groups: list[dict[str, Any]]) -> dict[str, Any] | None:
    sampled = [group for group in groups if group["meets_sample_floor"]]
    if not sampled:
        return None
    sampled.sort(
        key=lambda item: (
            -float(item["rates"]["response_rate"]),
            -int(item["response_count"]),
            -int(item["total"]),
            str(item["value"]),
        )
    )
    return sampled[0]


def _lowest_sampled_group(groups: list[dict[str, Any]]) -> dict[str, Any] | None:
    sampled = [group for group in groups if group["meets_sample_floor"]]
    if not sampled:
        return None
    sampled.sort(
        key=lambda item: (
            float(item["rates"]["response_rate"]),
            -int(item["negative_count"]),
            -int(item["total"]),
            str(item["value"]),
        )
    )
    return sampled[0]


def _build_recommendations(
    *,
    total_feedback: int,
    outcomes: dict[str, int],
    rates: dict[str, float],
    dimensions: dict[str, list[dict[str, Any]]],
    min_feedback: int,
    min_group_size: int,
) -> list[dict[str, Any]]:
    if total_feedback == 0:
        return [
            {
                "code": "NO_FEEDBACK_RECORDED",
                "title": "No explicit feedback recorded",
                "recommendation": "Record explicit application outcomes before deriving learning signals.",
                "evidence": {"total_feedback": 0},
            }
        ]

    if total_feedback < min_feedback:
        return [
            {
                "code": "INSUFFICIENT_FEEDBACK_VOLUME",
                "title": "Insufficient feedback volume",
                "recommendation": "Continue recording explicit outcomes before changing prospecting behavior.",
                "evidence": {
                    "total_feedback": total_feedback,
                    "minimum_feedback": min_feedback,
                },
            }
        ]

    recommendations: list[dict[str, Any]] = []
    if outcomes["silence"] >= min_group_size and rates["silence_rate"] >= 0.5:
        recommendations.append(
            {
                "code": "REVIEW_EXPLICIT_SILENCE_PATTERN",
                "title": "Explicit silence feedback is high",
                "recommendation": "Review targeting, message clarity, and follow-up timing for applications with recorded silence outcomes.",
                "evidence": {
                    "silence_count": outcomes["silence"],
                    "silence_rate": rates["silence_rate"],
                    "total_feedback": total_feedback,
                },
            }
        )

    baseline_response_rate = rates["response_rate"]
    for dimension_name in ("channel", "template"):
        leading = _leading_sampled_group(dimensions[dimension_name])
        if leading is not None and leading["rates"]["response_rate"] >= baseline_response_rate + 0.15:
            recommendations.append(
                {
                    "code": f"TEST_MORE_{dimension_name.upper()}",
                    "title": f"Observed higher response rate for {dimension_name}",
                    "recommendation": "Use this as a test candidate, not as a proven winner, and keep collecting outcomes.",
                    "evidence": {
                        "dimension": dimension_name,
                        "value": leading["value"],
                        "group_feedback": leading["total"],
                        "group_response_rate": leading["rates"]["response_rate"],
                        "baseline_response_rate": baseline_response_rate,
                    },
                }
            )

        lowest = _lowest_sampled_group(dimensions[dimension_name])
        if lowest is not None and lowest["rates"]["response_rate"] <= max(0.0, baseline_response_rate - 0.15):
            recommendations.append(
                {
                    "code": f"REVIEW_LOW_SIGNAL_{dimension_name.upper()}",
                    "title": f"Observed lower response rate for {dimension_name}",
                    "recommendation": "Review this segment before increasing volume; the signal is aggregate feedback, not causal proof.",
                    "evidence": {
                        "dimension": dimension_name,
                        "value": lowest["value"],
                        "group_feedback": lowest["total"],
                        "group_response_rate": lowest["rates"]["response_rate"],
                        "baseline_response_rate": baseline_response_rate,
                    },
                }
            )

    if not recommendations:
        recommendations.append(
            {
                "code": "NO_STRONG_DETERMINISTIC_SIGNAL",
                "title": "No strong deterministic signal",
                "recommendation": "Keep recording explicit outcomes and avoid behavior changes until a clearer aggregate signal appears.",
                "evidence": {
                    "total_feedback": total_feedback,
                    "response_rate": baseline_response_rate,
                    "minimum_group_size": min_group_size,
                },
            }
        )

    return recommendations


def build_learning_feedback_summary(
    connection: sqlite3.Connection,
    *,
    user_id: int | None = None,
    application_id: int | None = None,
    company_id: int | None = None,
    job_opening_id: int | None = None,
    cv_document_id: int | None = None,
    source: str | None = None,
    min_feedback: int = DEFAULT_MIN_FEEDBACK,
    min_group_size: int = DEFAULT_MIN_GROUP_SIZE,
    dimension_limit: int = DEFAULT_DIMENSION_LIMIT,
) -> dict[str, Any]:
    where_clause, params, filters_applied = _build_filter_clause(
        user_id=user_id,
        application_id=application_id,
        company_id=company_id,
        job_opening_id=job_opening_id,
        cv_document_id=cv_document_id,
        source=source,
    )

    rows = connection.execute(
        f"""
        SELECT outcome, COUNT(*) AS total
        FROM learning_feedback
        {where_clause}
        GROUP BY outcome;
        """,
        params,
    ).fetchall()

    outcomes = _empty_outcome_counts()
    for outcome, count in rows:
        outcome_key = str(outcome)
        if outcome_key in outcomes:
            outcomes[outcome_key] = int(count)

    total_feedback = sum(outcomes.values())
    rates = _build_rates(outcomes, total_feedback)
    dimensions = _build_dimension_summaries(
        connection,
        where_clause=where_clause,
        params=params,
        min_group_size=min_group_size,
        limit=dimension_limit,
    )
    recommendations = _build_recommendations(
        total_feedback=total_feedback,
        outcomes=outcomes,
        rates=rates,
        dimensions=dimensions,
        min_feedback=min_feedback,
        min_group_size=min_group_size,
    )

    return {
        "total_feedback": total_feedback,
        "filters_applied": filters_applied,
        "outcomes": outcomes,
        "rates": rates,
        "dimensions": dimensions,
        "recommendations": recommendations,
        "limits": {
            "uses_explicit_feedback_only": True,
            "silence_is_not_inferred": True,
            "minimum_feedback_for_recommendations": min_feedback,
            "minimum_group_size": min_group_size,
            "dimension_limit": dimension_limit,
        },
    }
