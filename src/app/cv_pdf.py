"""Professional PDF rendering for persisted CV documents."""

from __future__ import annotations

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


_MARGIN_LEFT = 10
_MARGIN_RIGHT = 10
_MARGIN_TOP = 10
_MARGIN_BOTTOM = 10
_LINE_HEIGHT = 4.2
_BODY_SIZE = 8.2
_SMALL_SIZE = 7.2
_SECTION_SIZE = 8.8
_TITLE_SIZE = 13

_TEMPLATE_STYLES = {
    "modern": {
        "accent": (26, 90, 160),
        "muted": (95, 105, 120),
        "heading_fill": (235, 242, 250),
    },
    "classic": {
        "accent": (55, 55, 55),
        "muted": (95, 95, 95),
        "heading_fill": (242, 242, 242),
    },
    "minimal": {
        "accent": (30, 30, 30),
        "muted": (115, 115, 115),
        "heading_fill": (255, 255, 255),
    },
}

_LABELS = {
    "fr": {
        "target": "Cible",
        "summary": "Profil",
        "skills": "Competences",
        "experience": "Experience",
        "education": "Formation",
        "projects": "Projets",
        "certifications": "Certifications",
        "languages": "Langues",
        "ats": "Optimisation ATS",
        "keywords": "Mots-cles",
        "missing": "Mots-cles manquants",
        "score": "Score ATS",
    },
    "en": {
        "target": "Target",
        "summary": "Profile",
        "skills": "Skills",
        "experience": "Experience",
        "education": "Education",
        "projects": "Projects",
        "certifications": "Certifications",
        "languages": "Languages",
        "ats": "ATS optimization",
        "keywords": "Keywords",
        "missing": "Missing keywords",
        "score": "ATS score",
    },
    "es": {
        "target": "Objetivo",
        "summary": "Perfil",
        "skills": "Competencias",
        "experience": "Experiencia",
        "education": "Formacion",
        "projects": "Proyectos",
        "certifications": "Certificaciones",
        "languages": "Idiomas",
        "ats": "Optimizacion ATS",
        "keywords": "Palabras clave",
        "missing": "Palabras faltantes",
        "score": "Puntuacion ATS",
    },
}

_FILENAME_RE = re.compile(r"[^a-zA-Z0-9_.-]+")
_INTERNAL_HIGHLIGHT_MARKERS = (
    "ats matched",
    "ats score",
    "score ats",
    "target opening:",
    "template:",
    "skill pack:",
)


def _labels(language: str) -> dict[str, str]:
    return _LABELS.get((language or "").lower(), _LABELS["en"])


def _style(template: str) -> dict[str, tuple[int, int, int]]:
    return _TEMPLATE_STYLES.get((template or "").lower(), _TEMPLATE_STYLES["modern"])


def _as_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    return str(value).strip()


def _list_of_text(value: Any) -> list[str]:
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


def _set_text(pdf: Any, color: tuple[int, int, int] = (30, 30, 30)) -> None:
    pdf.set_text_color(*color)


def _write_line(pdf: Any, text: str, *, style: str = "", size: float = _BODY_SIZE) -> None:
    if not text:
        return
    pdf.set_font(pdf._font_family, style, size)
    _set_text(pdf)
    pdf.multi_cell(0, _LINE_HEIGHT, pdf._safe(text), new_x="LMARGIN", new_y="NEXT")


def _write_section(pdf: Any, title: str, style: dict[str, tuple[int, int, int]]) -> None:
    pdf.ln(1)
    accent = style["accent"]
    fill = style["heading_fill"]
    pdf.set_fill_color(*fill)
    pdf.set_text_color(*accent)
    pdf.set_font(pdf._font_family, "B", _SECTION_SIZE)
    if fill == (255, 255, 255):
        pdf.cell(0, 5, pdf._safe(title.upper()), new_x="LMARGIN", new_y="NEXT")
        y = pdf.get_y()
        pdf.set_draw_color(*accent)
        pdf.line(_MARGIN_LEFT, y, 210 - _MARGIN_RIGHT, y)
        pdf.ln(1)
    else:
        pdf.cell(0, 5, pdf._safe(title.upper()), fill=True, new_x="LMARGIN", new_y="NEXT")


def _write_tags(pdf: Any, values: list[str], style: dict[str, tuple[int, int, int]]) -> None:
    if not values:
        return
    accent = style["accent"]
    muted = style["muted"]
    line = "  |  ".join(values)
    pdf.set_font(pdf._font_family, "B", _BODY_SIZE)
    pdf.set_text_color(*accent)
    pdf.multi_cell(0, _LINE_HEIGHT, pdf._safe(line), new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(*muted)


def _write_entries(pdf: Any, entries: Any) -> None:
    if not isinstance(entries, list):
        return
    for entry in entries:
        if not isinstance(entry, dict):
            text = _as_text(entry)
            if text:
                _write_line(pdf, f"- {text}")
            continue
        title = _entry_title(entry)
        body = _entry_body(entry)
        if title:
            _write_line(pdf, title, style="B", size=_BODY_SIZE)
        if body:
            _write_line(pdf, _clip_text(body, 170), size=_SMALL_SIZE)


def _write_tailored_bullets(pdf: Any, bullets: Any) -> None:
    if not isinstance(bullets, list):
        return
    for bullet in bullets[:4]:
        text = _tailored_bullet_text(bullet)
        if text:
            _write_line(pdf, f"- {text}", size=_SMALL_SIZE)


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
    for key in ("email", "phone", "location", "address", "linkedin_url", "github_url", "website"):
        value = _as_text(profile.get(key))
        if value:
            contact.append(value)
    name = (
        _as_text(profile.get("display_name"))
        or _as_text(profile.get("full_name"))
        or _as_text(profile.get("name"))
        or _as_text(content.get("headline"))
        or "FastJob candidate"
    )
    skills = tuple(
        CVSkillGroup(label="Core", skills=tuple(_list_of_text(content.get("skills"))[:24]))
    )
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
    return CVProject(
        name=_first_text(entry, ("name", "title", "label")) or "Project",
        summary=_clip_text(body, 170),
    )


def _structured_education(entry: dict[str, Any]) -> CVEducation:
    return CVEducation(
        degree=_first_text(entry, ("degree", "title", "name", "label")),
        school=_first_text(entry, ("school", "organization", "issuer")),
        period=_first_text(entry, ("period", "dates", "date", "year")),
        details=_clip_text(_entry_body(entry), 160),
    )


def _create_pdf(document: CVDocumentRecord) -> tuple[Any, str]:
    """Create a PDF instance lazily so non-PDF CLI paths do not import fpdf."""
    from fpdf import FPDF

    from app.llm.letter_pdf import _normalize_pdf_text, _register_fonts

    class CVPDF(FPDF):
        def __init__(self, *, font_family: str, cv_document: CVDocumentRecord) -> None:
            super().__init__(format="A4")
            self._font_family = font_family
            self._document = cv_document

        def footer(self) -> None:  # noqa: D401
            self.set_y(-11)
            self.set_font(self._font_family, "", 7)
            self.set_text_color(150, 150, 150)
            footer = (
                f"CV #{self._document.id} - "
                f"{self._document.template}/{self._document.language}"
            )
            self.cell(0, 6, self._safe(footer), align="C")

        def _safe(self, value: Any) -> str:
            return _normalize_pdf_text(str(value), self._font_family)

    pdf = CVPDF(font_family="tmp", cv_document=document)
    return pdf, _register_fonts(pdf)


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


def _render_cv_pdf_bytes_legacy_disabled(document: CVDocumentRecord) -> bytes:
    """Deprecated compatibility copy of the pre-pipeline renderer.

    This function is intentionally private and not used by production routes.
    It remains temporarily as migration reference while tests lock the public
    entry point to the structured pipeline.
    """
    content = document.content
    labels = _labels(document.language)
    style = _style(document.template)
    headline = _as_text(content.get("headline")) or "Curriculum Vitae"
    target_role = _as_text(content.get("target_role"))
    summary = _as_text(content.get("summary"))
    skills = _list_of_text(content.get("skills"))[:22]
    highlights = _visible_highlights(content.get("highlights"))

    pdf, font = _create_pdf(document)
    pdf._font_family = font
    pdf.set_title(f"CV {document.id} - {headline}")
    pdf.set_author("FastJobCrawler")
    pdf.set_margins(_MARGIN_LEFT, _MARGIN_TOP, _MARGIN_RIGHT)
    pdf.set_auto_page_break(auto=True, margin=_MARGIN_BOTTOM)
    pdf.alias_nb_pages()
    pdf.add_page()

    accent = style["accent"]
    muted = style["muted"]
    pdf.set_font(font, "B", _TITLE_SIZE)
    pdf.set_text_color(*accent)
    pdf.multi_cell(0, 6, pdf._safe(_clip_text(headline, 90)), new_x="LMARGIN", new_y="NEXT")
    if target_role:
        pdf.set_font(font, "", 10)
        pdf.set_text_color(*muted)
        pdf.multi_cell(
            0,
            4.8,
            pdf._safe(f"{labels['target']}: {_clip_text(target_role, 100)}"),
            new_x="LMARGIN",
            new_y="NEXT",
        )
    pdf.ln(1)

    if summary:
        _write_section(pdf, labels["summary"], style)
        _write_line(pdf, _clip_text(summary, 360))

    if skills:
        _write_section(pdf, labels["skills"], style)
        _write_tags(pdf, skills, style)

    if content.get("tailored_bullets"):
        _write_section(pdf, "Realisations ciblees", style)
        _write_tailored_bullets(pdf, content.get("tailored_bullets"))

    if content.get("experiences"):
        _write_section(pdf, labels["experience"], style)
        _write_entries(pdf, _entries(content.get("experiences"), limit=3))

    if content.get("projects"):
        _write_section(pdf, labels["projects"], style)
        _write_entries(pdf, _entries(content.get("projects"), limit=2))

    if content.get("education_entries"):
        _write_section(pdf, labels["education"], style)
        _write_entries(pdf, _entries(content.get("education_entries"), limit=2))

    if content.get("certifications"):
        _write_section(pdf, labels["certifications"], style)
        _write_entries(pdf, _entries(content.get("certifications"), limit=1))

    if content.get("languages"):
        _write_section(pdf, labels["languages"], style)
        _write_entries(pdf, _entries(content.get("languages"), limit=3))

    if highlights:
        _write_line(pdf, "Points forts: " + " | ".join(highlights[:2]), size=_SMALL_SIZE)

    output = pdf.output()
    if isinstance(output, str):
        return output.encode("latin-1")
    return bytes(output)
