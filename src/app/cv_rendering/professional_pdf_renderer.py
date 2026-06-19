"""Professional local PDF renderer for final FastJobCrawler CV artifacts."""

from __future__ import annotations

import json
import re
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any

from app.cv_rendering.models import CVDesignProfile, StructuredCV
from app.cv_rendering.renderer import BaseCVRenderer, RenderOutput


PAGE_WIDTH_MM = 210
SECTION_LABELS = {
    "fr": {
        "profile": "Profil",
        "skills": "Competences",
        "experience": "Experience",
        "projects": "Projets",
        "education": "Formation",
        "languages": "Langues",
        "certifications": "Certifications",
    },
    "en": {
        "profile": "Profile",
        "skills": "Skills",
        "experience": "Experience",
        "projects": "Projects",
        "education": "Education",
        "languages": "Languages",
        "certifications": "Certifications",
    },
    "es": {
        "profile": "Perfil",
        "skills": "Competencias",
        "experience": "Experiencia",
        "projects": "Proyectos",
        "education": "Formacion",
        "languages": "Idiomas",
        "certifications": "Certificaciones",
    },
}


def _safe_filename(value: str) -> str:
    base = re.sub(r"[^a-zA-Z0-9_.-]+", "-", value.strip().lower()).strip("-")
    return (base or "cv")[:96]


def _clip(text: str, limit: int) -> str:
    text = re.sub(r"\s+", " ", (text or "").strip())
    if len(text) <= limit:
        return text
    return text[: max(0, limit - 3)].rstrip(" ,;.-") + "..."


def _labels(locale: str) -> dict[str, str]:
    return SECTION_LABELS.get((locale or "").lower(), SECTION_LABELS["en"])


def _accent_rgb(profile: CVDesignProfile) -> tuple[int, int, int]:
    if not profile.accent_color:
        return (42, 42, 42)
    value = profile.accent_color.lstrip("#")
    if len(value) != 6:
        return (42, 42, 42)
    try:
        return tuple(int(value[index : index + 2], 16) for index in (0, 2, 4))  # type: ignore[return-value]
    except ValueError:
        return (42, 42, 42)


def _theme(profile: CVDesignProfile) -> dict[str, Any]:
    accent = _accent_rgb(profile)
    if profile.profile_id == "ats_minimal":
        return {
            "accent": (42, 42, 42),
            "muted": (95, 95, 95),
            "rule": (200, 200, 200),
            "fill": (255, 255, 255),
            "header": "plain",
            "section": "rule",
        }
    if profile.profile_id == "elegant_professional":
        return {
            "accent": accent,
            "muted": (92, 92, 92),
            "rule": (176, 176, 176),
            "fill": (247, 247, 247),
            "header": "quiet_band",
            "section": "letterspaced",
        }
    if profile.profile_id == "modern_engineering":
        return {
            "accent": accent,
            "muted": (79, 91, 105),
            "rule": (190, 214, 226),
            "fill": (235, 244, 247),
            "header": "accent_band",
            "section": "accent_rule",
        }
    if profile.profile_id == "compact_technical":
        return {
            "accent": accent,
            "muted": (76, 86, 99),
            "rule": (188, 207, 231),
            "fill": (240, 246, 252),
            "header": "left_bar",
            "section": "accent_rule",
        }
    return {
        "accent": accent,
        "muted": (92, 92, 92),
        "rule": (205, 205, 205),
        "fill": (250, 250, 250),
        "header": "plain",
        "section": "rule",
    }


class ProfessionalPDFCVRenderer(BaseCVRenderer):
    """Render final CVs with controlled, professional, ATS-safe visual profiles."""

    engine_name = "fastjobcrawler_cv_renderer"

    def render(
        self,
        structured_cv: StructuredCV,
        design_profile: CVDesignProfile,
        output_dir: Path,
    ) -> RenderOutput:
        from fpdf import FPDF

        from app.llm.letter_pdf import _normalize_pdf_text, _register_fonts

        output_dir.mkdir(parents=True, exist_ok=True)
        source_path = output_dir / f"{_safe_filename(structured_cv.name)}.structured.json"
        source_path.write_text(
            json.dumps(
                {
                    "renderer": self.engine_name,
                    "design_profile": design_profile.profile_id,
                    "structured_cv": _to_jsonable(structured_cv),
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

        class CVPDF(FPDF):
            def __init__(self) -> None:
                super().__init__(format="A4")
                self._font_family = "tmp"

            def _safe(self, value: Any) -> str:
                return _normalize_pdf_text(str(value), self._font_family)

        pdf = CVPDF()
        font = _register_fonts(pdf)
        pdf._font_family = font
        pdf.set_title(f"CV - {structured_cv.name}")
        pdf.set_author("FastJobCrawler")

        dense = design_profile.profile_id == "dense_one_page"
        compact = dense
        margin_x = 9 if compact else 13
        margin_top = 8 if compact else 11
        margin_bottom = 8 if compact else 10
        body_size = max(7.2, design_profile.font_size if compact else design_profile.font_size + 0.45)
        small_size = max(6.7, body_size - 0.8)
        line_height = max(3.55 if compact else 4.35, 4.3 * design_profile.vertical_spacing)
        theme = _theme(design_profile)
        labels = _labels(structured_cv.locale)

        pdf.set_margins(margin_x, margin_top, margin_x)
        pdf.set_auto_page_break(auto=True, margin=margin_bottom)
        pdf.add_page()

        _draw_header(
            pdf,
            font=font,
            cv=structured_cv,
            profile=design_profile,
            theme=theme,
            margin_x=margin_x,
            body_size=body_size,
        )

        if structured_cv.summary:
            _section(pdf, labels["profile"], font, theme, design_profile, body_size)
            _text(pdf, _clip(structured_cv.summary, 330 if compact else 390), font, body_size, line_height)

        if structured_cv.skills:
            _section(pdf, labels["skills"], font, theme, design_profile, body_size)
            _skills(pdf, structured_cv, font, theme, small_size, line_height)

        for custom_section in structured_cv.sections[:2]:
            if not custom_section.items:
                continue
            _section(pdf, custom_section.title, font, theme, design_profile, body_size)
            for item in custom_section.items[:4 if compact else 5]:
                _bullet(pdf, _clip(item, 150 if compact else 175), font, small_size, line_height)

        if structured_cv.experiences:
            _section(pdf, labels["experience"], font, theme, design_profile, body_size)
            for experience in structured_cv.experiences[:3 if compact else 4]:
                title = " - ".join(part for part in (experience.title, experience.company, experience.period) if part)
                _entry_title(pdf, title, font, theme, body_size, line_height)
                for bullet in experience.bullets[:3 if compact else 3]:
                    _bullet(pdf, _clip(bullet, 145 if compact else 170), font, small_size, line_height)

        if structured_cv.projects and not dense:
            _section(pdf, labels["projects"], font, theme, design_profile, body_size)
            for project in structured_cv.projects[:2]:
                _entry_title(pdf, project.name, font, theme, body_size, line_height)
                if project.summary:
                    _text(pdf, _clip(project.summary, 145), font, small_size, line_height)

        if structured_cv.education:
            _section(pdf, labels["education"], font, theme, design_profile, body_size)
            for education in structured_cv.education[:2]:
                title = " - ".join(part for part in (education.degree, education.school, education.period) if part)
                _text(pdf, _clip(title, 150), font, small_size, line_height)
                if education.details:
                    _text(pdf, _clip(education.details, 170), font, small_size, line_height)

        tail: list[tuple[str, tuple[str, ...]]] = []
        if structured_cv.languages:
            tail.append((labels["languages"], structured_cv.languages[:4]))
        if structured_cv.certifications and not dense:
            tail.append((labels["certifications"], structured_cv.certifications[:3]))
        for title, values in tail:
            _section(pdf, title, font, theme, design_profile, body_size)
            _text(pdf, "  |  ".join(_clip(value, 60) for value in values), font, small_size, line_height)

        pdf_path = output_dir / f"{_safe_filename(structured_cv.name)}.pdf"
        pdf.output(str(pdf_path))
        return RenderOutput(pdf_path=pdf_path, source_path=source_path, engine=self.engine_name)


def _draw_header(
    pdf: Any,
    *,
    font: str,
    cv: StructuredCV,
    profile: CVDesignProfile,
    theme: dict[str, Any],
    margin_x: float,
    body_size: float,
) -> None:
    accent = theme["accent"]
    muted = theme["muted"]
    if theme["header"] == "accent_band":
        pdf.set_fill_color(*theme["fill"])
        pdf.rect(0, 0, PAGE_WIDTH_MM, 27, style="F")
    elif theme["header"] == "quiet_band":
        pdf.set_fill_color(*theme["fill"])
        pdf.rect(margin_x, pdf.get_y(), PAGE_WIDTH_MM - 2 * margin_x, 20, style="F")
        pdf.ln(1)
    elif theme["header"] == "left_bar":
        y = pdf.get_y()
        pdf.set_draw_color(*accent)
        pdf.set_line_width(1.1)
        pdf.line(margin_x, y, margin_x, y + 20)
        pdf.set_x(margin_x + 3)

    pdf.set_font(font, "B", max(13.0, body_size + 4.8))
    pdf.set_text_color(*accent)
    pdf.multi_cell(0, 5.8, pdf._safe(_clip(cv.name, 80)), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font(font, "", max(8.8, body_size + 0.4))
    pdf.set_text_color(36, 42, 48)
    pdf.multi_cell(0, 4.5, pdf._safe(_clip(cv.title, 110)), new_x="LMARGIN", new_y="NEXT")
    if cv.contact:
        pdf.set_font(font, "", max(6.8, body_size - 1.2))
        pdf.set_text_color(*muted)
        pdf.multi_cell(0, 3.8, pdf._safe("  |  ".join(cv.contact[:5])), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1)
    pdf.set_draw_color(*theme["rule"])
    pdf.set_line_width(0.25)
    pdf.line(margin_x, pdf.get_y(), PAGE_WIDTH_MM - margin_x, pdf.get_y())
    pdf.ln(2.6 if profile.profile_id != "dense_one_page" else 1)


def _section(
    pdf: Any,
    title: str,
    font: str,
    theme: dict[str, Any],
    profile: CVDesignProfile,
    body_size: float,
) -> None:
    pdf.ln(0.8 if profile.profile_id == "dense_one_page" else 1.8)
    pdf.set_font(font, "B", max(7.6, body_size + 0.2))
    pdf.set_text_color(*theme["accent"])
    if theme["section"] == "letterspaced":
        label = " ".join(title.upper())
    else:
        label = title.upper()
    pdf.cell(0, 4.0, pdf._safe(label), new_x="LMARGIN", new_y="NEXT")
    pdf.set_draw_color(*theme["rule"])
    pdf.set_line_width(0.2)
    y = pdf.get_y()
    pdf.line(pdf.l_margin, y, PAGE_WIDTH_MM - pdf.r_margin, y)
    pdf.ln(0.8)


def _text(pdf: Any, text: str, font: str, size: float, line_height: float) -> None:
    if not text:
        return
    pdf.set_font(font, "", size)
    pdf.set_text_color(33, 37, 41)
    pdf.multi_cell(0, line_height, pdf._safe(text), new_x="LMARGIN", new_y="NEXT")


def _entry_title(
    pdf: Any,
    text: str,
    font: str,
    theme: dict[str, Any],
    size: float,
    line_height: float,
) -> None:
    if not text:
        return
    pdf.set_font(font, "B", size)
    pdf.set_text_color(28, 32, 36)
    pdf.multi_cell(0, line_height, pdf._safe(_clip(text, 140)), new_x="LMARGIN", new_y="NEXT")


def _bullet(pdf: Any, text: str, font: str, size: float, line_height: float) -> None:
    if not text:
        return
    pdf.set_font(font, "", size)
    pdf.set_text_color(33, 37, 41)
    pdf.multi_cell(0, line_height, pdf._safe(f"- {text}"), new_x="LMARGIN", new_y="NEXT")


def _skills(
    pdf: Any,
    cv: StructuredCV,
    font: str,
    theme: dict[str, Any],
    size: float,
    line_height: float,
) -> None:
    values: list[str] = []
    for group in cv.skills[:4]:
        skills = ", ".join(group.skills[:8])
        values.append(f"{group.label}: {skills}" if group.label else skills)
    pdf.set_font(font, "B", size)
    pdf.set_text_color(*theme["accent"])
    pdf.multi_cell(0, line_height, pdf._safe("  |  ".join(values)), new_x="LMARGIN", new_y="NEXT")


def _to_jsonable(value: Any) -> Any:
    if is_dataclass(value):
        return {key: _to_jsonable(item) for key, item in asdict(value).items()}
    if isinstance(value, tuple):
        return [_to_jsonable(item) for item in value]
    return value
