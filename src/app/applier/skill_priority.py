"""Skill-based ordering for application generation and send queues.

The score produced here is only an ordering hint. It must never decide
eligibility, block generation, or block sending.
"""

from __future__ import annotations

import json
import re
import sqlite3
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class SkillSignal:
    skill: str
    weight: float
    source: str


@dataclass(frozen=True, slots=True)
class SkillPriority:
    score: float
    reasons: tuple[str, ...]
    matched_skills: tuple[str, ...]


def _clean(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _json_list(value: object) -> list[Any]:
    if not value:
        return []
    if isinstance(value, list):
        return value
    try:
        parsed = json.loads(str(value))
    except (TypeError, ValueError):
        return []
    return parsed if isinstance(parsed, list) else []


def _add_signal(
    signals: dict[str, SkillSignal],
    *,
    skill: object,
    weight: float,
    source: str,
) -> None:
    name = _clean(skill)
    if name is None:
        return
    key = name.casefold()
    existing = signals.get(key)
    if existing is None or weight > existing.weight:
        signals[key] = SkillSignal(skill=name, weight=max(weight, 0.0), source=source)


def collect_user_skill_signals(
    connection: sqlite3.Connection,
    *,
    user_id: int = 1,
) -> tuple[SkillSignal, ...]:
    """Collect available local skill signals from all implemented profile paths."""
    signals: dict[str, SkillSignal] = {}

    profile = connection.execute(
        "SELECT skills_required, skills_nice_to_have FROM user_profile WHERE user_id = ?;",
        (user_id,),
    ).fetchone()
    if profile is not None:
        for skill in _json_list(profile[0]):
            _add_signal(signals, skill=skill, weight=1.0, source="user_profile.required")
        for skill in _json_list(profile[1]):
            _add_signal(signals, skill=skill, weight=0.7, source="user_profile.nice_to_have")

    cv = connection.execute(
        "SELECT core_skills, target_roles FROM cv_profile WHERE user_id = ?;",
        (user_id,),
    ).fetchone()
    if cv is not None:
        for skill in _json_list(cv[0]):
            _add_signal(signals, skill=skill, weight=0.9, source="cv_profile.core_skills")
        for role in _json_list(cv[1]):
            _add_signal(signals, skill=role, weight=0.4, source="cv_profile.target_roles")

    for row in connection.execute(
        "SELECT skill, score FROM github_skills WHERE user_id = ? ORDER BY score DESC;",
        (user_id,),
    ).fetchall():
        _add_signal(
            signals,
            skill=row[0],
            weight=float(row[1] or 0.0),
            source="github_skills",
        )

    for row in connection.execute(
        "SELECT skill, confidence FROM user_skills ORDER BY confidence DESC, updated_at DESC;"
    ).fetchall():
        _add_signal(
            signals,
            skill=row[0],
            weight=float(row[1] or 0.0),
            source="user_skills",
        )

    return tuple(sorted(signals.values(), key=lambda item: (-item.weight, item.skill.casefold())))


def _opening_text(row: sqlite3.Row | tuple[object, ...]) -> str:
    return " ".join(str(value) for value in row if value is not None)


def _matches_skill(text: str, skill: str) -> bool:
    pattern = r"(?<![a-z0-9])" + re.escape(skill.casefold()) + r"(?![a-z0-9])"
    return re.search(pattern, text.casefold()) is not None


def score_opening_skill_priority(
    opening_text: str,
    skill_signals: tuple[SkillSignal, ...],
) -> SkillPriority:
    """Return an auditable priority score for ordering one opening."""
    if not skill_signals:
        return SkillPriority(
            score=0.0,
            reasons=("no_skill_signals_available",),
            matched_skills=(),
        )

    total_weight = sum(signal.weight for signal in skill_signals if signal.weight > 0.0)
    if total_weight <= 0.0:
        return SkillPriority(
            score=0.0,
            reasons=("skill_signals_have_zero_weight",),
            matched_skills=(),
        )

    matched = tuple(signal for signal in skill_signals if _matches_skill(opening_text, signal.skill))
    if not matched:
        return SkillPriority(
            score=0.0,
            reasons=("no_skill_match",),
            matched_skills=(),
        )

    matched_weight = sum(signal.weight for signal in matched if signal.weight > 0.0)
    score = min(max(matched_weight / total_weight, 0.0), 1.0)
    matched_names = tuple(signal.skill for signal in matched)
    sources = sorted({signal.source for signal in matched})
    return SkillPriority(
        score=round(score, 4),
        reasons=(
            f"matched_skills={', '.join(matched_names)}",
            f"skill_sources={', '.join(sources)}",
        ),
        matched_skills=matched_names,
    )


def get_opening_skill_priority(
    connection: sqlite3.Connection,
    opening_id: int | None,
    *,
    skill_signals: tuple[SkillSignal, ...] | None = None,
    user_id: int = 1,
) -> SkillPriority:
    """Score one opening for ordering; missing openings get a non-blocking reason."""
    if opening_id is None:
        return SkillPriority(
            score=0.0,
            reasons=("no_opening_for_skill_priority",),
            matched_skills=(),
        )

    row = connection.execute(
        """
        SELECT
            raw_title,
            normalized_title,
            raw_location,
            normalized_location,
            description_text,
            seniority_hint,
            relevance_reasons
        FROM job_openings
        WHERE id = ?;
        """,
        (opening_id,),
    ).fetchone()
    if row is None:
        return SkillPriority(
            score=0.0,
            reasons=("opening_not_found_for_skill_priority",),
            matched_skills=(),
        )

    signals = (
        skill_signals
        if skill_signals is not None
        else collect_user_skill_signals(connection, user_id=user_id)
    )
    return score_opening_skill_priority(_opening_text(row), signals)
