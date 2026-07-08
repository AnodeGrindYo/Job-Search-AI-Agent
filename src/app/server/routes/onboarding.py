"""Onboarding API routes."""

from __future__ import annotations

import sqlite3
from dataclasses import asdict
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.cv_profile import CVProfileRecord, get_cv_profile, upsert_cv_profile
from app.llm.onboarding_reformulator import (
    SUPPORTED_LANGUAGES,
    build_accumulated_profile,
    reformulate_step,
)
from app.auth.session import AuthUser, get_current_user
from app.onboarding.wizard import save_profile_step
from app.qualification.profile import UserProfileRecord, get_profile, upsert_profile
from app.server.dependencies import get_db, get_runtime_config

router = APIRouter(tags=["onboarding"], dependencies=[Depends(get_current_user)])

ONBOARDING_TOTAL_STEPS = 5
ONBOARDING_GUIDED_KEY = "onboarding"


class OnboardingStepRequest(BaseModel):
    language: str = Field(default="fr", pattern="^(fr|en|es)$")
    answers: dict[str, str] = Field(default_factory=dict)
    complete: bool = False


class OnboardingStepResponse(BaseModel):
    step: int
    language: str
    structured: dict[str, Any]
    completed_steps: list[int]
    current_step: int
    profile_complete: bool


class OnboardingProgressResponse(BaseModel):
    completed_steps: list[int]
    current_step: int
    profile_complete: bool
    language: str | None = None
    profile: dict[str, Any]


class OnboardingCompleteRequest(BaseModel):
    language: str = Field(default="fr", pattern="^(fr|en|es)$")


class OnboardingCompleteResponse(BaseModel):
    profile: dict[str, Any]
    message: str


def _default_cv_profile(*, user_id: int = 1) -> CVProfileRecord:
    return CVProfileRecord(user_id=user_id)


def _default_user_profile(*, user_id: int = 1) -> UserProfileRecord:
    return UserProfileRecord(user_id=user_id)


def _profile_to_dict(
    profile: UserProfileRecord | None,
    *,
    user_id: int = 1,
) -> dict[str, Any]:
    if profile is not None:
        return asdict(profile)
    return asdict(_default_user_profile(user_id=user_id))


def _cv_profile_to_dict(
    profile: CVProfileRecord | None,
    *,
    user_id: int = 1,
) -> dict[str, Any]:
    if profile is not None:
        return asdict(profile)
    return asdict(_default_cv_profile(user_id=user_id))


def _onboarding_state(profile: CVProfileRecord | None) -> dict[str, Any]:
    guided_answers = dict((profile or _default_cv_profile()).guided_answers)
    state = guided_answers.get(ONBOARDING_GUIDED_KEY)
    return dict(state) if isinstance(state, dict) else {}


def _completed_steps(state: dict[str, Any]) -> list[int]:
    raw_steps = state.get("completed_steps", [])
    if not isinstance(raw_steps, list):
        return []
    steps = []
    for item in raw_steps:
        try:
            step = int(item)
        except (TypeError, ValueError):
            continue
        if 1 <= step <= ONBOARDING_TOTAL_STEPS and step not in steps:
            steps.append(step)
    return sorted(steps)


def _current_step(completed_steps: list[int]) -> int:
    return next(
        (
            step
            for step in range(1, ONBOARDING_TOTAL_STEPS + 1)
            if step not in completed_steps
        ),
        ONBOARDING_TOTAL_STEPS + 1,
    )


def _profile_complete(completed_steps: list[int]) -> bool:
    return len(set(completed_steps)) == ONBOARDING_TOTAL_STEPS


def _list_strings(value: Any) -> list[str] | None:
    if not isinstance(value, list):
        return None
    return [str(item).strip() for item in value if str(item).strip()]


def _list_dicts(value: Any, *, fallback_key: str = "raw_text") -> list[dict[str, Any]] | None:
    if not isinstance(value, list):
        return None
    records: list[dict[str, Any]] = []
    for item in value:
        if isinstance(item, dict):
            records.append(dict(item))
        elif str(item).strip():
            records.append({fallback_key: str(item).strip()})
    return records


def _non_empty_strings(value: Any) -> list[str] | None:
    values = _list_strings(value)
    return values or None


def _non_empty_dicts(value: Any, *, fallback_key: str = "raw_text") -> list[dict[str, Any]] | None:
    values = _list_dicts(value, fallback_key=fallback_key)
    return values or None


def _number(value: Any) -> float | None:
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value.replace(" ", "").replace(",", "."))
        except ValueError:
            return None
    return None


def _text(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _persist_structured_profile(
    connection: sqlite3.Connection,
    structured: dict[str, Any],
    *,
    user_id: int = 1,
) -> None:
    upsert_profile(
        connection,
        user_id=user_id,
        onsite_zones=_list_strings(structured.get("onsite_zones")),
        remote_level=_text(structured.get("remote_level")),
        min_salary=_number(structured.get("min_salary")),
        max_salary=_number(structured.get("max_salary")),
        salary_currency=_text(structured.get("salary_currency")),
        skills_required=_list_strings(structured.get("skills_required")),
        skills_nice_to_have=_list_strings(structured.get("skills_nice_to_have")),
        blacklisted_companies=_list_strings(structured.get("blacklisted_companies")),
        blacklisted_sectors=_list_strings(structured.get("blacklisted_sectors")),
        blacklisted_keywords=_list_strings(structured.get("blacklisted_keywords")),
        portfolio_url=_text(structured.get("portfolio_url")),
        linkedin_url=_text(structured.get("linkedin_url")),
    )

    upsert_cv_profile(
        connection,
        user_id=user_id,
        headline=_text(structured.get("headline")),
        summary=_text(structured.get("summary")),
        target_roles=_non_empty_strings(structured.get("target_roles")),
        core_skills=_non_empty_strings(structured.get("core_skills")),
        experiences=_non_empty_dicts(structured.get("experiences")),
        education_entries=_non_empty_dicts(structured.get("education_entries")),
        languages=_non_empty_dicts(structured.get("languages"), fallback_key="language"),
        certifications=_non_empty_dicts(structured.get("certifications"), fallback_key="name"),
        projects=_non_empty_dicts(structured.get("projects"), fallback_key="name"),
    )


def _merge_strings(left: Any, right: Any) -> list[str]:
    merged: list[str] = []
    for value in [*(_list_strings(left) or []), *(_list_strings(right) or [])]:
        if value not in merged:
            merged.append(value)
    return merged


def _merge_dict_list(left: Any, right: Any) -> list[dict[str, Any]]:
    merged: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in [*(_list_dicts(left) or []), *(_list_dicts(right) or [])]:
        marker = str(sorted(item.items()))
        if marker in seen:
            continue
        seen.add(marker)
        merged.append(item)
    return merged


def _merge_structured_step(
    previous: dict[str, Any],
    current: dict[str, Any],
) -> dict[str, Any]:
    merged = {**previous, **current}
    for key in [
        "skills_required",
        "skills_nice_to_have",
        "core_skills",
        "target_roles",
        "onsite_zones",
        "blacklisted_companies",
        "blacklisted_sectors",
        "blacklisted_keywords",
    ]:
        values = _merge_strings(previous.get(key), current.get(key))
        if values:
            merged[key] = values
    for key in [
        "experiences",
        "education_entries",
        "languages",
        "certifications",
        "projects",
    ]:
        values = _merge_dict_list(previous.get(key), current.get(key))
        if values:
            merged[key] = values
    return merged


def _mission_profile_from_accumulated(
    accumulated: dict[str, Any],
    *,
    display_name: str,
) -> dict[str, Any] | None:
    target_roles = _list_strings(accumulated.get("target_roles")) or []
    target_locations = _list_strings(accumulated.get("onsite_zones")) or []
    if not (target_roles or target_locations):
        return None
    remote_level = _text(accumulated.get("remote_level"))
    return {
        "display_name": display_name or (target_roles[0] if target_roles else "Profil"),
        "target_roles": target_roles,
        "required_skills": _list_strings(accumulated.get("core_skills"))
        or _list_strings(accumulated.get("skills_required"))
        or [],
        "target_locations": target_locations,
        "remote_policy": remote_level or "any",
        "min_salary": _number(accumulated.get("min_salary")),
        "salary_currency": _text(accumulated.get("salary_currency")) or "EUR",
    }


def _mark_guided_profile_ready_if_possible(
    connection: sqlite3.Connection,
    *,
    user_id: int,
    completed: list[int],
    accumulated: dict[str, Any],
) -> None:
    if not _profile_complete(completed):
        return
    mission_profile = _mission_profile_from_accumulated(
        accumulated,
        display_name=_text(accumulated.get("headline")) or "",
    )
    if mission_profile is None:
        return
    try:
        save_profile_step(connection, user_id, mission_profile)
    except ValueError:
        return
    connection.commit()


def _persist_onboarding_state(
    connection: sqlite3.Connection,
    *,
    user_id: int = 1,
    existing_cv_profile: CVProfileRecord | None,
    step: int,
    language: str,
    answers: dict[str, str],
    structured: dict[str, Any],
    complete: bool,
) -> list[int]:
    current = (
        get_cv_profile(connection, user_id=user_id)
        or existing_cv_profile
        or _default_cv_profile(user_id=user_id)
    )
    guided_answers = dict(current.guided_answers)
    state = _onboarding_state(current)
    completed = _completed_steps(state)
    if complete and step not in completed:
        completed.append(step)
        completed.sort()

    step_results = dict(state.get("step_results") or {})
    existing_step = step_results.get(str(step))
    merged_structured = _merge_structured_step(
        existing_step if isinstance(existing_step, dict) else {},
        structured,
    )
    step_results[str(step)] = merged_structured
    raw_answers = dict(state.get("raw_answers") or {})
    existing_answers = raw_answers.get(str(step))
    raw_answers[str(step)] = {
        **(existing_answers if isinstance(existing_answers, dict) else {}),
        **answers,
    }
    guided_answers[ONBOARDING_GUIDED_KEY] = {
        "language": language,
        "completed_steps": completed,
        "step_results": step_results,
        "raw_answers": raw_answers,
    }
    accumulated = build_accumulated_profile(step_results)
    _persist_structured_profile(connection, accumulated, user_id=user_id)
    upsert_cv_profile(connection, user_id=user_id, guided_answers=guided_answers)
    _mark_guided_profile_ready_if_possible(
        connection,
        user_id=user_id,
        completed=completed,
        accumulated=accumulated,
    )
    return completed


def _combined_profile(
    profile: UserProfileRecord | None,
    cv_profile: CVProfileRecord | None,
    *,
    user_id: int = 1,
) -> dict[str, Any]:
    payload = _profile_to_dict(profile, user_id=user_id)
    payload["cv"] = _cv_profile_to_dict(cv_profile, user_id=user_id)
    return payload


@router.post("/onboarding/step/{step}", response_model=OnboardingStepResponse)
def post_onboarding_step(
    step: int,
    payload: OnboardingStepRequest,
    connection: sqlite3.Connection = Depends(get_db),
    config=Depends(get_runtime_config),
    current_user: AuthUser = Depends(get_current_user),
) -> OnboardingStepResponse:
    if step < 1 or step > ONBOARDING_TOTAL_STEPS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid onboarding step: {step}",
        )
    if payload.language not in SUPPORTED_LANGUAGES:
        raise HTTPException(status_code=400, detail="Unsupported onboarding language")

    existing_cv_profile = get_cv_profile(connection, user_id=current_user.id)
    state = _onboarding_state(existing_cv_profile)
    step_results = {
        key: value
        for key, value in dict(state.get("step_results") or {}).items()
        if isinstance(value, dict)
    }
    structured = reformulate_step(
        step,
        payload.answers,
        language=payload.language,
        accumulated=build_accumulated_profile(step_results),
        model=config.llm.primary_model,
    )
    if structured is None:
        raise HTTPException(status_code=502, detail="Onboarding reformulation failed")

    _persist_structured_profile(connection, structured, user_id=current_user.id)
    completed = _persist_onboarding_state(
        connection,
        user_id=current_user.id,
        existing_cv_profile=existing_cv_profile,
        step=step,
        language=payload.language,
        answers=payload.answers,
        structured=structured,
        complete=payload.complete,
    )

    return OnboardingStepResponse(
        step=step,
        language=payload.language,
        structured=structured,
        completed_steps=completed,
        current_step=_current_step(completed),
        profile_complete=_profile_complete(completed),
    )


@router.get("/onboarding/progress", response_model=OnboardingProgressResponse)
def get_onboarding_progress(
    connection: sqlite3.Connection = Depends(get_db),
    current_user: AuthUser = Depends(get_current_user),
) -> OnboardingProgressResponse:
    profile = get_profile(connection, user_id=current_user.id)
    cv_profile = get_cv_profile(connection, user_id=current_user.id)
    state = _onboarding_state(cv_profile)
    completed = _completed_steps(state)
    language = state.get("language") if isinstance(state.get("language"), str) else None

    return OnboardingProgressResponse(
        completed_steps=completed,
        current_step=_current_step(completed),
        profile_complete=_profile_complete(completed),
        language=language,
        profile=_combined_profile(profile, cv_profile, user_id=current_user.id),
    )


@router.put("/onboarding/complete", response_model=OnboardingCompleteResponse)
def put_onboarding_complete(
    payload: OnboardingCompleteRequest,
    connection: sqlite3.Connection = Depends(get_db),
    current_user: AuthUser = Depends(get_current_user),
) -> OnboardingCompleteResponse:
    del payload
    profile = get_profile(connection, user_id=current_user.id)
    cv_profile = get_cv_profile(connection, user_id=current_user.id)
    completed = _completed_steps(_onboarding_state(cv_profile))
    if not _profile_complete(completed):
        raise HTTPException(status_code=400, detail="Onboarding is not complete")

    return OnboardingCompleteResponse(
        profile=_combined_profile(profile, cv_profile, user_id=current_user.id),
        message="Onboarding complete.",
    )
