"""Deterministic professional CV design profile selection."""

from __future__ import annotations

import hashlib

from app.cv_rendering.errors import CVTemplateError
from app.cv_rendering.models import CVDesignProfile


ATS_MINIMAL = "ats_minimal"
COMPACT_TECHNICAL = "compact_technical"
MODERN_ENGINEERING = "modern_engineering"
ELEGANT_PROFESSIONAL = "elegant_professional"
DENSE_ONE_PAGE = "dense_one_page"


DESIGN_PROFILES: dict[str, CVDesignProfile] = {
    ATS_MINIMAL: CVDesignProfile(
        profile_id=ATS_MINIMAL,
        label="ATS minimal",
        preferred_engine="fastjobcrawler_cv_renderer",
        rendercv_theme="classic",
        margins="normal",
        font_size=9.5,
        vertical_spacing=1.0,
        bullet_style="-",
        accent_color=None,
        ats_compatibility="high",
        priorities=("sobriety", "ats", "readability"),
        one_page_compatible=True,
    ),
    COMPACT_TECHNICAL: CVDesignProfile(
        profile_id=COMPACT_TECHNICAL,
        label="Compact technical",
        preferred_engine="fastjobcrawler_cv_renderer",
        rendercv_theme="classic",
        margins="compact",
        font_size=8.8,
        vertical_spacing=0.85,
        bullet_style="-",
        accent_color="#1a5aa0",
        ats_compatibility="high",
        priorities=("density", "technical_clarity", "ats"),
        one_page_compatible=True,
    ),
    MODERN_ENGINEERING: CVDesignProfile(
        profile_id=MODERN_ENGINEERING,
        label="Modern engineering",
        preferred_engine="fastjobcrawler_cv_renderer",
        rendercv_theme="moderncv",
        margins="balanced",
        font_size=9.2,
        vertical_spacing=0.95,
        bullet_style="-",
        accent_color="#245c7c",
        ats_compatibility="high",
        priorities=("modernity", "readability", "controlled_creativity"),
        one_page_compatible=True,
    ),
    ELEGANT_PROFESSIONAL: CVDesignProfile(
        profile_id=ELEGANT_PROFESSIONAL,
        label="Elegant professional",
        preferred_engine="fastjobcrawler_cv_renderer",
        rendercv_theme="sb2nov",
        margins="balanced",
        font_size=9.4,
        vertical_spacing=1.0,
        bullet_style="-",
        accent_color="#4a4a4a",
        ats_compatibility="high",
        priorities=("elegance", "seniority", "readability"),
        one_page_compatible=True,
    ),
    DENSE_ONE_PAGE: CVDesignProfile(
        profile_id=DENSE_ONE_PAGE,
        label="Dense one page",
        preferred_engine="fastjobcrawler_cv_renderer",
        rendercv_theme="classic",
        margins="dense",
        font_size=8.2,
        vertical_spacing=0.75,
        bullet_style="-",
        accent_color=None,
        ats_compatibility="high",
        priorities=("density", "one_page", "ats"),
        one_page_compatible=True,
    ),
}


def get_design_profile(profile_id: str) -> CVDesignProfile:
    try:
        return DESIGN_PROFILES[profile_id]
    except KeyError as exc:
        raise CVTemplateError(f"unknown CV design profile: {profile_id}") from exc


def select_design_profile(
    user_id: str | int,
    job_id: str | int,
    seniority: str = "",
    target_role: str = "",
    locale: str = "fr",
    ats_strictness: str = "standard",
    force_design_profile: str | None = None,
) -> CVDesignProfile:
    if force_design_profile:
        return get_design_profile(force_design_profile)

    normalized_ats = (ats_strictness or "").lower()
    normalized_seniority = (seniority or "").lower()
    normalized_role = (target_role or "").lower()
    if normalized_ats in {"strict", "high", "ats"}:
        return DESIGN_PROFILES[ATS_MINIMAL]
    if "dense" in normalized_role:
        return DESIGN_PROFILES[DENSE_ONE_PAGE]

    technical = any(
        term in normalized_role
        for term in ("engineer", "developer", "data", "software", "devops", "tech")
    )
    senior = any(term in normalized_seniority for term in ("senior", "lead", "principal"))
    pool = (
        (ELEGANT_PROFESSIONAL, MODERN_ENGINEERING, ATS_MINIMAL)
        if senior
        else (COMPACT_TECHNICAL, ATS_MINIMAL, MODERN_ENGINEERING)
        if technical
        else (ATS_MINIMAL, ELEGANT_PROFESSIONAL, MODERN_ENGINEERING)
    )
    seed = f"{user_id}|{job_id}|{normalized_role}|{locale}|{normalized_seniority}"
    digest = hashlib.sha256(seed.encode("utf-8")).hexdigest()
    return DESIGN_PROFILES[pool[int(digest[:8], 16) % len(pool)]]
