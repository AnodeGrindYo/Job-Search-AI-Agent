"""Professional PDF rendering for persisted CV documents."""

from __future__ import annotations

import ast
import json
import tempfile
import re
from pathlib import Path
from typing import Any

from app.cv_rendering import (
    CVEducation,
    CVExperience,
    CVProject,
    CVRenderOptions,
    CVRenderRequest,
    CVSection,
    CVSkillGroup,
    CVRenderingPipeline,
    StructuredCV,
)
from app.db.persistence.cv_documents import CVDocumentRecord


_FILENAME_RE = re.compile(r"[^a-zA-Z0-9_.-]+")
_INTERNAL_HIGHLIGHT_MARKERS = (
    "ats matched",
    "ats score",
    "score ats",
    "target opening:",
    "template:",
    "skill pack:",
)


def _as_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    return str(value).strip()


def _list_of_text(value: Any) -> list[str]:
    if isinstance(value, str):
        raw = value.strip()
        if not raw:
            return []
        parsed: Any
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            try:
                parsed = ast.literal_eval(raw)
            except (SyntaxError, ValueError):
                return [raw]
        value = parsed
    if not isinstance(value, list):
        return []
    return [_as_text(item) for item in value if _as_text(item)]


def _clip_text(text: str, limit: int) -> str:
    text = re.sub(r"\s+", " ", _as_text(text))
    if len(text) <= limit:
        return text
    clipped = text[: max(0, limit - 3)].rstrip(" ,;.-")
    return clipped + "..."


def _visible_highlights(value: Any) -> list[str]:
    highlights = _list_of_text(value)
    visible: list[str] = []
    for highlight in highlights:
        lowered = highlight.lower()
        if any(marker in lowered for marker in _INTERNAL_HIGHLIGHT_MARKERS):
            continue
        visible.append(highlight)
    return visible


def _entries(value: Any, *, limit: int) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)][:limit]


def _tailored_bullet_text(entry: Any) -> str:
    if isinstance(entry, dict):
        text = _as_text(entry.get("text"))
    else:
        text = _as_text(entry)
    text = text.replace(", directly relevant to this requirement", "")
    text = text.replace("directly relevant to this requirement", "")
    if " — " in text:
        text = text.split(" — ", 1)[1]
    return _clip_text(text, 180)


def _first_text(mapping: dict[str, Any], keys: tuple[str, ...]) -> str:
    for key in keys:
        value = _as_text(mapping.get(key))
        if value:
            return value
    return ""


def _entry_title(entry: dict[str, Any]) -> str:
    title = _first_text(entry, ("title", "role", "degree", "name", "label"))
    company = _first_text(entry, ("company", "school", "organization", "issuer"))
    period = _first_text(entry, ("period", "dates", "date", "year"))
    parts = [part for part in (title, company, period) if part]
    return " - ".join(parts)


def _entry_body(entry: dict[str, Any]) -> str:
    body = _first_text(
        entry,
        (
            "summary",
            "description",
            "raw_notes",
            "notes",
            "details",
            "achievements",
        ),
    )
    if body:
        return body
    ignored = {
        "title",
        "role",
        "degree",
        "name",
        "label",
        "company",
        "school",
        "organization",
        "issuer",
        "period",
        "dates",
        "date",
        "year",
    }
    values = [_as_text(value) for key, value in entry.items() if key not in ignored]
    return "; ".join(value for value in values if value)


def cv_pdf_filename(document: CVDocumentRecord) -> str:
    """Return a stable, header-safe PDF filename for *document*."""
    opening = document.opening_snapshot
    role = _as_text(opening.get("normalized_title") or opening.get("raw_title") or "cv")
    base = f"cv-{document.id}-{document.template}-{document.language}-{role}".lower()
    return _FILENAME_RE.sub("-", base).strip("-")[:120] + ".pdf"


def _structured_cv_from_document(document: CVDocumentRecord) -> StructuredCV:
    content = document.content
    profile = document.profile_snapshot
    contact = []
    contact.extend(_list_of_text(content.get("contact")))
    for key in ("email", "phone", "location", "address", "linkedin_url", "github_url", "website"):
        value = _as_text(profile.get(key))
        if value:
            contact.append(value)
    github_username = _as_text(profile.get("github_username"))
    portfolio_url = _as_text(profile.get("portfolio_url"))
    if github_username:
        contact.append(f"https://github.com/{github_username}")
    if portfolio_url:
        contact.append(portfolio_url)
    contact = list(dict.fromkeys(contact))
    name = (
        _as_text(profile.get("display_name"))
        or _as_text(profile.get("full_name"))
        or _as_text(profile.get("name"))
        or _as_text(content.get("headline"))
        or "FastJob candidate"
    )
    skills = (CVSkillGroup(label="Core", skills=tuple(_list_of_text(content.get("skills"))[:24])),)
    tailored = tuple(
        _tailored_bullet_text(item)
        for item in (content.get("tailored_bullets") if isinstance(content.get("tailored_bullets"), list) else [])
        if _tailored_bullet_text(item)
    )
    sections = (CVSection(title="Realisations ciblees", items=tailored[:5]),) if tailored else ()
    return StructuredCV(
        name=name,
        title=_as_text(content.get("target_role")) or _as_text(content.get("headline")) or "Curriculum Vitae",
        contact=tuple(contact),
        summary=_clip_text(_as_text(content.get("summary")), 420),
        skills=skills,
        experiences=tuple(_structured_experience(item) for item in _entries(content.get("experiences"), limit=5)),
        projects=tuple(_structured_project(item) for item in _entries(content.get("projects"), limit=3)),
        education=tuple(_structured_education(item) for item in _entries(content.get("education_entries"), limit=3)),
        languages=tuple(_entry_title(item) or _entry_body(item) for item in _entries(content.get("languages"), limit=4)),
        certifications=tuple(_entry_title(item) or _entry_body(item) for item in _entries(content.get("certifications"), limit=3)),
        sections=sections,
        locale=document.language,
    )


def _structured_experience(entry: dict[str, Any]) -> CVExperience:
    body = _entry_body(entry)
    bullets = tuple(filter(None, (_clip_text(part, 170) for part in re.split(r"[.\n;]+", body)[:4])))
    return CVExperience(
        title=_first_text(entry, ("title", "role", "name", "label")),
        company=_first_text(entry, ("company", "organization")),
        period=_first_text(entry, ("period", "dates", "date", "year")),
        location=_first_text(entry, ("location", "city")),
        bullets=bullets or ((_clip_text(body, 170),) if body else ()),
    )


def _structured_project(entry: dict[str, Any]) -> CVProject:
    body = _entry_body(entry)
    if body.startswith(("[", "{")) or "github_repos" in body.lower():
        body = ""
    skills = _list_of_text(entry.get("skills"))
    url = _as_text(entry.get("url"))
    details = []
    if body:
        details.append(body)
    if skills:
        details.append("Stack: " + ", ".join(skills[:6]))
    if url:
        details.append(url)
    return CVProject(
        name=_first_text(entry, ("name", "title", "label")) or "Project",
        summary=_clip_text(" | ".join(details), 210),
    )


def _structured_education(entry: dict[str, Any]) -> CVEducation:
    skills = _list_of_text(entry.get("skills"))
    details = _entry_body(entry)
    if skills:
        details = "Programme: " + ", ".join(skills[:8])
    return CVEducation(
        degree=_first_text(entry, ("degree", "title", "name", "label")),
        school=_first_text(entry, ("school", "organization", "issuer")),
        period=_first_text(entry, ("period", "dates", "date", "year")),
        details=_clip_text(details, 190),
    )


def render_cv_pdf_bytes(document: CVDocumentRecord) -> bytes:
    """Render a persisted CV document as PDF bytes.

    Rendering consumes only the stored document payload. It does not mutate the
    database and does not call the CV generator. Final rendering is routed
    through the structured CV rendering pipeline.
    """
    structured_cv = _structured_cv_from_document(document)
    with tempfile.TemporaryDirectory(prefix="fastjob-cv-render-") as tmp:
        request = CVRenderRequest(
            structured_cv=structured_cv,
            user_id=str(document.user_id),
            job_id=str(document.opening_id),
            target_role=structured_cv.title,
            locale=document.language,
            options=CVRenderOptions(
                output_dir=Path(tmp),
                force_design_profile="dense_one_page" if document.template == "minimal" else None,
            ),
        )
        result = CVRenderingPipeline().render(request)
        if result.pdf_path is None:
            raise RuntimeError("CV rendering pipeline did not produce a PDF")
        return result.pdf_path.read_bytes()
