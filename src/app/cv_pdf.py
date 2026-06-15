"""Professional PDF rendering for persisted CV documents."""

from __future__ import annotations

import re
from typing import Any

from app.db.persistence.cv_documents import CVDocumentRecord


_MARGIN_LEFT = 16
_MARGIN_RIGHT = 16
_MARGIN_TOP = 16
_MARGIN_BOTTOM = 16
_LINE_HEIGHT = 5.6
_BODY_SIZE = 9.5
_SMALL_SIZE = 8
_SECTION_SIZE = 11
_TITLE_SIZE = 17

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
    pdf.ln(2)
    accent = style["accent"]
    fill = style["heading_fill"]
    pdf.set_fill_color(*fill)
    pdf.set_text_color(*accent)
    pdf.set_font(pdf._font_family, "B", _SECTION_SIZE)
    if fill == (255, 255, 255):
        pdf.cell(0, 7, pdf._safe(title.upper()), new_x="LMARGIN", new_y="NEXT")
        y = pdf.get_y()
        pdf.set_draw_color(*accent)
        pdf.line(_MARGIN_LEFT, y, 210 - _MARGIN_RIGHT, y)
        pdf.ln(2)
    else:
        pdf.cell(0, 7, pdf._safe(title.upper()), fill=True, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(1)


def _write_tags(pdf: Any, values: list[str], style: dict[str, tuple[int, int, int]]) -> None:
    if not values:
        return
    accent = style["accent"]
    muted = style["muted"]
    line = "   ".join(values)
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
            _write_line(pdf, body, size=_SMALL_SIZE)
        pdf.ln(1)


def cv_pdf_filename(document: CVDocumentRecord) -> str:
    """Return a stable, header-safe PDF filename for *document*."""
    opening = document.opening_snapshot
    role = _as_text(opening.get("normalized_title") or opening.get("raw_title") or "cv")
    base = f"cv-{document.id}-{document.template}-{document.language}-{role}".lower()
    return _FILENAME_RE.sub("-", base).strip("-")[:120] + ".pdf"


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
    database and does not call the CV generator.
    """
    content = document.content
    labels = _labels(document.language)
    style = _style(document.template)
    headline = _as_text(content.get("headline")) or "Curriculum Vitae"
    target_role = _as_text(content.get("target_role"))
    summary = _as_text(content.get("summary"))
    skills = _list_of_text(content.get("skills"))
    highlights = _list_of_text(content.get("highlights"))
    content_ats = content.get("ats") if isinstance(content.get("ats"), dict) else {}
    ats_keywords = _list_of_text(content_ats.get("keywords")) or document.ats_keywords
    missing_keywords = (
        _list_of_text(content_ats.get("missing_keywords"))
        or document.ats_missing_keywords
    )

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
    pdf.multi_cell(0, 8, pdf._safe(headline), new_x="LMARGIN", new_y="NEXT")
    if target_role:
        pdf.set_font(font, "", 10)
        pdf.set_text_color(*muted)
        pdf.multi_cell(
            0,
            6,
            pdf._safe(f"{labels['target']}: {target_role}"),
            new_x="LMARGIN",
            new_y="NEXT",
        )
    pdf.ln(2)

    if summary:
        _write_section(pdf, labels["summary"], style)
        _write_line(pdf, summary)

    if skills:
        _write_section(pdf, labels["skills"], style)
        _write_tags(pdf, skills, style)

    if content.get("experiences"):
        _write_section(pdf, labels["experience"], style)
        _write_entries(pdf, content.get("experiences"))

    if content.get("projects"):
        _write_section(pdf, labels["projects"], style)
        _write_entries(pdf, content.get("projects"))

    if content.get("education_entries"):
        _write_section(pdf, labels["education"], style)
        _write_entries(pdf, content.get("education_entries"))

    if content.get("certifications"):
        _write_section(pdf, labels["certifications"], style)
        _write_entries(pdf, content.get("certifications"))

    if content.get("languages"):
        _write_section(pdf, labels["languages"], style)
        _write_entries(pdf, content.get("languages"))

    # The ATS section only makes sense for a document tailored to an opening.
    # A reference CV (opening_id == 0) is not optimised for any offer, so a
    # "Score ATS: 0.0/100" line would be misleading.
    if document.opening_id:
        _write_section(pdf, labels["ats"], style)
        _write_line(pdf, f"{labels['score']}: {document.ats_score:.1f}/100", style="B")
        if ats_keywords:
            _write_line(pdf, f"{labels['keywords']}: {', '.join(ats_keywords)}", size=_SMALL_SIZE)
        if missing_keywords:
            _write_line(pdf, f"{labels['missing']}: {', '.join(missing_keywords)}", size=_SMALL_SIZE)
        if highlights:
            _write_line(pdf, "Highlights: " + " | ".join(highlights), size=_SMALL_SIZE)

    output = pdf.output()
    if isinstance(output, str):
        return output.encode("latin-1")
    return bytes(output)


def build_reference_cv_document(
    profile: dict[str, Any],
    *,
    template: str = "modern",
    language: str = "fr",
) -> CVDocumentRecord:
    """Build an in-memory CV document from the reference profile, for PDF render.

    This is the reference CV (no opening tailoring): it maps the stored profile
    fields straight onto the render content schema. ``opening_id`` stays 0 so the
    renderer skips the offer-specific ATS section.
    """
    target_roles = _list_of_text(profile.get("target_roles"))
    content = {
        "headline": _as_text(profile.get("headline")) or "Curriculum Vitae",
        "target_role": " / ".join(target_roles),
        "summary": _as_text(profile.get("summary")),
        "skills": _list_of_text(profile.get("core_skills")),
        "experiences": profile.get("experiences") or [],
        "projects": profile.get("projects") or [],
        "education_entries": profile.get("education_entries") or [],
        "certifications": profile.get("certifications") or [],
        "languages": profile.get("languages") or [],
    }
    return CVDocumentRecord(
        id=0,
        opening_id=0,
        template=template or "modern",
        language=language or "fr",
        profile_snapshot=dict(profile),
        content=content,
        status="reference",
    )
