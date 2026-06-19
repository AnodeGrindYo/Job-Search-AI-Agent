"""Bounded structured CV shrink loop helpers."""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.cv_rendering.design_profiles import DENSE_ONE_PAGE, get_design_profile
from app.cv_rendering.models import CVDesignProfile, CVExperience, CVProject, StructuredCV


@dataclass(frozen=True, slots=True)
class ShrinkOutcome:
    structured_cv: StructuredCV
    design_profile: CVDesignProfile
    report: tuple[str, ...]


def shrink_structured_cv(
    structured_cv: StructuredCV,
    design_profile: CVDesignProfile,
    *,
    iteration: int,
) -> ShrinkOutcome:
    notes: list[str] = []
    next_design = design_profile
    if design_profile.profile_id != DENSE_ONE_PAGE:
        next_design = get_design_profile(DENSE_ONE_PAGE)
        notes.append("switched design profile to dense_one_page")

    summary = _shorten(structured_cv.summary, 260)
    experiences = tuple(_shrink_experience(item) for item in structured_cv.experiences[:3])
    projects = tuple(_shrink_project(item) for item in structured_cv.projects[:1])
    skills = structured_cv.skills[:3]
    if summary != structured_cv.summary:
        notes.append("compacted summary")
    if len(experiences) < len(structured_cv.experiences):
        notes.append("removed lower-priority experiences")
    if len(projects) < len(structured_cv.projects):
        notes.append("removed secondary projects")
    notes.append(f"shrink iteration {iteration} completed")
    return ShrinkOutcome(
        structured_cv=structured_cv.with_updates(
            summary=summary,
            skills=skills,
            experiences=experiences,
            projects=projects,
        ),
        design_profile=next_design,
        report=tuple(notes),
    )


def _shorten(text: str, limit: int) -> str:
    text = re.sub(r"\s+", " ", (text or "").strip())
    if len(text) <= limit:
        return text
    return text[: max(0, limit - 3)].rstrip(" ,;.-") + "..."


def _shrink_experience(experience: CVExperience) -> CVExperience:
    return CVExperience(
        title=experience.title,
        company=experience.company,
        period=experience.period,
        location=experience.location,
        bullets=tuple(_shorten(bullet, 145) for bullet in experience.bullets[:3]),
    )


def _shrink_project(project: CVProject) -> CVProject:
    return CVProject(
        name=project.name,
        summary=_shorten(project.summary, 130),
        bullets=tuple(_shorten(bullet, 120) for bullet in project.bullets[:2]),
    )
