"""Local structured PDF renderer used by the current FastJob runtime."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from app.cv_rendering.models import CVDesignProfile, StructuredCV
from app.cv_rendering.renderer import BaseCVRenderer, RenderOutput


def _safe_filename(value: str) -> str:
    base = re.sub(r"[^a-zA-Z0-9_.-]+", "-", value.strip().lower()).strip("-")
    return (base or "cv")[:96]


def _clip(text: str, limit: int) -> str:
    text = re.sub(r"\s+", " ", (text or "").strip())
    if len(text) <= limit:
        return text
    return text[: max(0, limit - 3)].rstrip(" ,;.-") + "..."


class LocalPDFCVRenderer(BaseCVRenderer):
    engine_name = "fastjob_pdf"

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
            json.dumps(_to_jsonable(structured_cv), ensure_ascii=False, indent=2),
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
        margin = 10 if design_profile.margins in {"compact", "dense"} else 14
        line_height = 4.1 if design_profile.margins == "dense" else 4.7
        pdf.set_margins(margin, margin, margin)
        pdf.set_auto_page_break(auto=True, margin=margin)
        pdf.add_page()

        def line(text: str, *, style: str = "", size: float | None = None) -> None:
            if not text:
                return
            pdf.set_font(font, style, size or design_profile.font_size)
            pdf.set_text_color(30, 30, 30)
            pdf.multi_cell(0, line_height, pdf._safe(text), new_x="LMARGIN", new_y="NEXT")

        def section(title: str) -> None:
            pdf.ln(1)
            pdf.set_font(font, "B", max(8.5, design_profile.font_size + 0.6))
            pdf.set_text_color(30, 70, 100)
            pdf.cell(0, 5, pdf._safe(title.upper()), new_x="LMARGIN", new_y="NEXT")

        pdf.set_font(font, "B", max(12, design_profile.font_size + 4))
        pdf.set_text_color(20, 60, 95)
        pdf.multi_cell(0, 6, pdf._safe(_clip(structured_cv.name, 90)), new_x="LMARGIN", new_y="NEXT")
        line(_clip(structured_cv.title, 120), size=design_profile.font_size)
        if structured_cv.contact:
            line(" | ".join(structured_cv.contact[:5]), size=max(7.0, design_profile.font_size - 1))

        if structured_cv.summary:
            section("Profil")
            line(_clip(structured_cv.summary, 360))
        if structured_cv.skills:
            section("Competences")
            line(" | ".join(_format_skill_group(group) for group in structured_cv.skills[:4]))
        for custom_section in structured_cv.sections[:3]:
            if not custom_section.items:
                continue
            section(custom_section.title)
            for item in custom_section.items[:5]:
                line(f"- {_clip(item, 170)}", size=max(7.0, design_profile.font_size - 1))
        if structured_cv.experiences:
            section("Experience")
            for experience in structured_cv.experiences[:4]:
                title = " - ".join(part for part in (experience.title, experience.company, experience.period) if part)
                line(title, style="B")
                for bullet in experience.bullets[:4]:
                    line(f"- {_clip(bullet, 170)}", size=max(7.0, design_profile.font_size - 1))
        if structured_cv.projects:
            section("Projets")
            for project in structured_cv.projects[:2]:
                line(project.name, style="B")
                if project.summary:
                    line(_clip(project.summary, 150), size=max(7.0, design_profile.font_size - 1))
        if structured_cv.education:
            section("Formation")
            for education in structured_cv.education[:2]:
                line(" - ".join(part for part in (education.degree, education.school, education.period) if part))
        if structured_cv.languages:
            section("Langues")
            line(" | ".join(structured_cv.languages[:4]))
        if structured_cv.certifications:
            section("Certifications")
            line(" | ".join(structured_cv.certifications[:3]))

        pdf_path = output_dir / f"{_safe_filename(structured_cv.name)}.pdf"
        pdf.output(str(pdf_path))
        return RenderOutput(pdf_path=pdf_path, source_path=source_path, engine=self.engine_name)


def _format_skill_group(group: Any) -> str:
    return f"{group.label}: {', '.join(group.skills[:10])}" if group.label else ", ".join(group.skills[:10])


def _to_jsonable(cv: StructuredCV) -> dict[str, Any]:
    return {
        "name": cv.name,
        "title": cv.title,
        "contact": list(cv.contact),
        "summary": cv.summary,
        "skills": [{"label": item.label, "skills": list(item.skills)} for item in cv.skills],
        "experiences": [
            {
                "title": item.title,
                "company": item.company,
                "period": item.period,
                "location": item.location,
                "bullets": list(item.bullets),
            }
            for item in cv.experiences
        ],
        "projects": [{"name": item.name, "summary": item.summary, "bullets": list(item.bullets)} for item in cv.projects],
        "education": [
            {"degree": item.degree, "school": item.school, "period": item.period, "details": item.details}
            for item in cv.education
        ],
        "languages": list(cv.languages),
        "certifications": list(cv.certifications),
        "sections": [{"title": item.title, "items": list(item.items)} for item in cv.sections],
        "locale": cv.locale,
    }
