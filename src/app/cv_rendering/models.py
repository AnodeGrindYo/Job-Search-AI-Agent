"""Structured CV rendering models."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Literal


RenderStatus = Literal["success", "success_with_warnings", "failed"]


@dataclass(frozen=True, slots=True)
class CVSection:
    title: str
    items: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class CVExperience:
    title: str
    company: str = ""
    period: str = ""
    location: str = ""
    bullets: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class CVProject:
    name: str
    summary: str = ""
    bullets: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class CVEducation:
    degree: str
    school: str = ""
    period: str = ""
    details: str = ""


@dataclass(frozen=True, slots=True)
class CVSkillGroup:
    label: str
    skills: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class StructuredCV:
    name: str
    title: str
    contact: tuple[str, ...] = ()
    summary: str = ""
    skills: tuple[CVSkillGroup, ...] = ()
    experiences: tuple[CVExperience, ...] = ()
    projects: tuple[CVProject, ...] = ()
    education: tuple[CVEducation, ...] = ()
    languages: tuple[str, ...] = ()
    certifications: tuple[str, ...] = ()
    sections: tuple[CVSection, ...] = ()
    locale: str = "fr"

    def with_updates(self, **changes: object) -> "StructuredCV":
        return replace(self, **changes)


@dataclass(frozen=True, slots=True)
class CVDesignProfile:
    profile_id: str
    label: str
    preferred_engine: str
    rendercv_theme: str
    margins: str
    font_size: float
    vertical_spacing: float
    bullet_style: str
    accent_color: str | None
    ats_compatibility: str
    priorities: tuple[str, ...]
    one_page_compatible: bool


@dataclass(frozen=True, slots=True)
class CVRenderOptions:
    output_dir: Path
    force_design_profile: str | None = None
    target_pages: int = 1
    allow_two_pages: bool = False
    ats_strictness: str = "standard"
    max_shrink_iterations: int = 4


@dataclass(frozen=True, slots=True)
class CVRenderRequest:
    structured_cv: StructuredCV
    user_id: str
    job_id: str
    seniority: str = ""
    target_role: str = ""
    locale: str = "fr"
    options: CVRenderOptions | None = None


@dataclass(frozen=True, slots=True)
class CVLayoutReport:
    page_count: int
    text_extractable: bool
    extracted_text_length: int
    essential_sections_present: bool
    ats_safe: bool
    warnings: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class RenderedCVResult:
    status: RenderStatus
    pdf_path: Path | None
    source_path: Path | None
    design_profile: CVDesignProfile
    engine: str
    layout_report: CVLayoutReport
    shrink_report: tuple[str, ...] = ()
    warnings: tuple[str, ...] = field(default_factory=tuple)
