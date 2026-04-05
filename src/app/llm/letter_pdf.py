"""Convert motivation-letter Markdown files to professionally formatted PDFs.

Each ``.md`` file produced by :mod:`app.llm.motivation_writer` has a known
structure::

    # Candidature — Company — Title   (or English variant)

    ## Lettre de motivation            (or "Cover Letter")

    <body>

    ---

    ## Email de candidature            (or "Application Email")

    <body>

This module parses that structure and renders a clean A4 PDF with:

* a header page for the cover letter
* a second section (new page) for the application email
* professional typography using Calibri (or Helvetica fallback)
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from fpdf import FPDF


# ---------------------------------------------------------------------------
# Font helpers
# ---------------------------------------------------------------------------

_WINDOWS_FONTS = Path("C:/Windows/Fonts")

_FONT_FAMILIES = [
    # (family_name, regular, bold, italic, bold-italic)
    ("Calibri", "calibri.ttf", "calibrib.ttf", "calibrii.ttf", "calibriz.ttf"),
    ("Arial", "arial.ttf", "arialbd.ttf", "ariali.ttf", "arialbi.ttf"),
]


def _register_fonts(pdf: FPDF) -> str:
    """Register a TrueType font family and return its name.

    Falls back to built-in ``Helvetica`` when no TTF is found.
    """
    for family, regular, bold, italic, bold_italic in _FONT_FAMILIES:
        base = _WINDOWS_FONTS
        if (base / regular).exists():
            pdf.add_font(family, "", str(base / regular))
            pdf.add_font(family, "B", str(base / bold))
            pdf.add_font(family, "I", str(base / italic))
            pdf.add_font(family, "BI", str(base / bold_italic))
            return family
    return "Helvetica"


# ---------------------------------------------------------------------------
# Markdown parser (limited to the known letter structure)
# ---------------------------------------------------------------------------

_H1_RE = re.compile(r"^#\s+(.+)$")
_H2_RE = re.compile(r"^##\s+(.+)$")
_HR_RE = re.compile(r"^---+\s*$")


def _parse_letter_md(text: str) -> dict[str, Any]:
    """Parse the known letter Markdown structure.

    Returns a dict with keys:
    * ``title`` – the H1 text
    * ``sections`` – list of ``{"heading": str, "body": str}``
    """
    lines = text.splitlines()
    title = ""
    sections: list[dict[str, str]] = []
    current_heading = ""
    current_body_lines: list[str] = []

    def _flush() -> None:
        nonlocal current_heading, current_body_lines
        if current_heading:
            sections.append({
                "heading": current_heading,
                "body": "\n".join(current_body_lines).strip(),
            })
        current_heading = ""
        current_body_lines = []

    for line in lines:
        h1 = _H1_RE.match(line)
        if h1:
            title = h1.group(1).strip()
            continue
        hr = _HR_RE.match(line)
        if hr:
            _flush()
            continue
        h2 = _H2_RE.match(line)
        if h2:
            _flush()
            current_heading = h2.group(1).strip()
            continue
        current_body_lines.append(line)

    _flush()
    return {"title": title, "sections": sections}


# ---------------------------------------------------------------------------
# PDF renderer
# ---------------------------------------------------------------------------

# Layout constants (mm)
_MARGIN_LEFT = 25
_MARGIN_RIGHT = 25
_MARGIN_TOP = 25
_MARGIN_BOTTOM = 25
_BODY_FONT_SIZE = 11
_HEADING_FONT_SIZE = 14
_TITLE_FONT_SIZE = 13
_LINE_HEIGHT = 6


class _LetterPDF(FPDF):
    """Custom FPDF subclass with footer page numbering."""

    def __init__(self, font_family: str, title_text: str) -> None:
        super().__init__(format="A4")
        self._font_family = font_family
        self._title_text = title_text

    def footer(self) -> None:  # noqa: D401
        self.set_y(-15)
        self.set_font(self._font_family, "I", 8)
        self.set_text_color(150, 150, 150)
        self.cell(0, 10, f"{self.page_no()}/{{nb}}", align="C")


def _render_body(pdf: _LetterPDF, font: str, body: str) -> None:
    """Render a body block with paragraph handling."""
    pdf.set_font(font, "", _BODY_FONT_SIZE)
    pdf.set_text_color(30, 30, 30)

    paragraphs = re.split(r"\n{2,}", body.strip())
    for i, para in enumerate(paragraphs):
        # Collapse single newlines within a paragraph
        text = para.replace("\n", " ").strip()
        if not text:
            continue
        # Handle bold segments **text**
        _write_rich_paragraph(pdf, font, text)
        if i < len(paragraphs) - 1:
            pdf.ln(_LINE_HEIGHT)


def _write_rich_paragraph(pdf: _LetterPDF, font: str, text: str) -> None:
    """Write a paragraph handling **bold** and *italic* inline markup."""
    # Split on bold markers first
    parts = re.split(r"(\*\*[^*]+\*\*)", text)
    for part in parts:
        if part.startswith("**") and part.endswith("**"):
            pdf.set_font(font, "B", _BODY_FONT_SIZE)
            pdf.write(_LINE_HEIGHT, part[2:-2])
            pdf.set_font(font, "", _BODY_FONT_SIZE)
        else:
            # Handle italic *text*
            sub_parts = re.split(r"(\*[^*]+\*)", part)
            for sp in sub_parts:
                if sp.startswith("*") and sp.endswith("*") and not sp.startswith("**"):
                    pdf.set_font(font, "I", _BODY_FONT_SIZE)
                    pdf.write(_LINE_HEIGHT, sp[1:-1])
                    pdf.set_font(font, "", _BODY_FONT_SIZE)
                else:
                    pdf.write(_LINE_HEIGHT, sp)
    pdf.ln(_LINE_HEIGHT)


def render_letter_pdf(md_text: str, output_path: Path) -> Path:
    """Render a motivation-letter Markdown string to a PDF file.

    Parameters
    ----------
    md_text:
        The full Markdown content (as produced by the pipeline).
    output_path:
        Destination ``.pdf`` path. Parent directory is created if needed.

    Returns
    -------
    Path
        The *output_path* for convenience.
    """
    parsed = _parse_letter_md(md_text)
    title = parsed["title"] or "Application"
    sections = parsed["sections"]

    pdf = _LetterPDF("tmp", title)
    font = _register_fonts(pdf)
    pdf._font_family = font
    pdf.set_auto_page_break(auto=True, margin=_MARGIN_BOTTOM)
    pdf.set_margins(_MARGIN_LEFT, _MARGIN_TOP, _MARGIN_RIGHT)
    pdf.alias_nb_pages()

    for idx, section in enumerate(sections):
        pdf.add_page()

        # Title (only on first page)
        if idx == 0 and title:
            pdf.set_font(font, "B", _TITLE_FONT_SIZE)
            pdf.set_text_color(50, 50, 50)
            pdf.multi_cell(0, 8, title, align="C")
            pdf.ln(4)
            # Thin separator line
            y = pdf.get_y()
            pdf.set_draw_color(180, 180, 180)
            pdf.line(_MARGIN_LEFT, y, 210 - _MARGIN_RIGHT, y)
            pdf.ln(8)

        # Section heading
        pdf.set_font(font, "B", _HEADING_FONT_SIZE)
        pdf.set_text_color(40, 40, 40)
        pdf.cell(0, 10, section["heading"], new_x="LMARGIN", new_y="NEXT")
        pdf.ln(4)

        # Section body
        _render_body(pdf, font, section["body"])

    output_path.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(output_path))
    return output_path


# ---------------------------------------------------------------------------
# Batch converter
# ---------------------------------------------------------------------------

def convert_letters_dir(
    letters_dir: Path,
    *,
    on_progress: Any = None,
) -> dict[str, Any]:
    """Convert all ``.md`` files under *letters_dir* to PDF.

    Skips files that already have a corresponding ``.pdf`` sibling.

    Parameters
    ----------
    letters_dir:
        Root directory containing company subdirectories with ``.md`` files.
    on_progress:
        Optional callback ``(current, total, name, status)`` for progress.

    Returns
    -------
    dict
        Summary with ``converted``, ``skipped``, ``errors`` counts.
    """
    md_files = sorted(letters_dir.rglob("*.md"))
    pending: list[tuple[Path, Path]] = []
    for md_path in md_files:
        pdf_path = md_path.with_suffix(".pdf")
        if pdf_path.exists():
            continue
        pending.append((md_path, pdf_path))

    if on_progress:
        on_progress(0, len(pending), "", "start")

    converted = 0
    errors = 0
    for idx, (md_path, pdf_path) in enumerate(pending, 1):
        name = f"{md_path.parent.name}/{md_path.stem}"
        try:
            md_text = md_path.read_text(encoding="utf-8")
            render_letter_pdf(md_text, pdf_path)
            converted += 1
            status = "ok"
        except Exception:
            errors += 1
            status = "error"
        if on_progress:
            on_progress(idx, len(pending), name, status)

    return {
        "status": "ok",
        "total_md": len(md_files),
        "already_converted": len(md_files) - len(pending),
        "converted": converted,
        "errors": errors,
    }
