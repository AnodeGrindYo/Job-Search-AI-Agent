"""PDF layout inspection for generated CV artifacts."""

from __future__ import annotations

import re
from pathlib import Path

from app.cv_rendering.models import CVLayoutReport, StructuredCV


def inspect_pdf_layout(pdf_path: Path, structured_cv: StructuredCV) -> CVLayoutReport:
    warnings: list[str] = []
    page_count = 0
    extracted_text = ""

    try:
        import fitz  # type: ignore
    except ImportError:
        warnings.append("PyMuPDF unavailable; page count and text extraction are approximated")
        raw = pdf_path.read_bytes() if pdf_path.exists() else b""
        page_count = max(1, len(re.findall(rb"/Type\s*/Page\b(?!s)", raw)))
        extracted_text = ""
    else:
        doc = fitz.open(pdf_path)
        try:
            page_count = doc.page_count
            extracted_text = "\n".join(page.get_text() for page in doc)
        finally:
            doc.close()

    text_extractable = bool(extracted_text.strip())
    if not text_extractable:
        warnings.append("generated PDF has no extractable text")
    essential = all(
        value.lower() in extracted_text.lower()
        for value in (structured_cv.name, structured_cv.title)
        if value
    )
    if not essential:
        warnings.append("essential identity/title text was not found in extracted PDF text")
    ats_safe = text_extractable and essential and page_count > 0
    return CVLayoutReport(
        page_count=page_count,
        text_extractable=text_extractable,
        extracted_text_length=len(extracted_text),
        essential_sections_present=essential,
        ats_safe=ats_safe,
        warnings=tuple(warnings),
    )
