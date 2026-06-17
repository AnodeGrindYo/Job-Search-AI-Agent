"""Import a local CV document into the local user and CV profiles."""

from __future__ import annotations

import json
import re
import sqlite3
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from app.cv_profile import get_cv_profile, upsert_cv_profile
from app.qualification.profile import get_profile, upsert_profile

LLMFn = Callable[[str], str]
ConverterFn = Callable[[Path], str]

CV_EXTRACTION_SYSTEM_PROMPT = (
    "You are a strict JSON API for CV profile extraction. "
    "Reply with exactly one valid JSON object only. "
    "Do not include markdown, explanations, recommendations, analysis, or prose. "
    "The first character of your answer must be { and the last character must be }."
)


@dataclass(frozen=True)
class ImportResult:
    fields_updated: list[str] = field(default_factory=list)
    skills_found: int = 0
    warnings: list[str] = field(default_factory=list)


def convert_cv_to_markdown(file_path: Path) -> str:
    """Convert a local CV file to Markdown using MarkItDown.

    MarkItDown is the primary converter, but some PDF files with a valid text
    layer can still come back empty depending on their producer. In that case
    use PDF-specific text extractors before declaring the file unreadable.
    """
    path = Path(file_path).expanduser().resolve()
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(f"CV file not found: {path}")

    MarkItDown = _load_markitdown_class()
    result = MarkItDown().convert(str(path))
    markdown = getattr(result, "text_content", "")
    text = str(markdown or "").strip()
    if text:
        return text
    if path.suffix.casefold() == ".pdf":
        return _convert_pdf_text_fallback(path)
    return ""


def _load_markitdown_class() -> type[Any]:
    try:
        from markitdown import MarkItDown
    except ImportError as exc:
        raise RuntimeError("MarkItDown is not installed. Run `python dev.py install`.") from exc
    return MarkItDown


_CV_IMAGE_SUFFIXES = {
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
    ".bmp",
    ".tif",
    ".tiff",
    ".heic",
}
_CV_TRY_ALTERNATIVE = (
    " Essayez un autre fichier (PDF texte ou DOCX) ou collez le texte de votre CV."
)


def classify_cv_conversion_failure(
    filename: str,
    *,
    empty: bool,
    error: BaseException | None = None,
) -> tuple[str, str]:
    """Return a stable user-facing code/message for CV file read failures."""
    suffix = Path(filename or "").suffix.casefold()
    if empty:
        if suffix in _CV_IMAGE_SUFFIXES:
            return (
                "CV_FILE_IS_IMAGE",
                "Ce fichier est une image : FastJob ne peut pas en lire le texte."
                + _CV_TRY_ALTERNATIVE,
            )
        if suffix == ".pdf":
            return (
                "CV_FILE_NO_TEXT_LAYER",
                "Ce PDF ne contient pas de texte selectionnable, souvent parce "
                "que c'est un scan ou une image." + _CV_TRY_ALTERNATIVE,
            )
        return (
            "CV_FILE_CONVERSION_EMPTY",
            "Je n'ai pas reussi a extraire de texte exploitable de ce fichier."
            + _CV_TRY_ALTERNATIVE,
        )

    message = str(error or "")
    if isinstance(error, ImportError) or "not installed" in message:
        return (
            "CV_FILE_DEPENDENCY_MISSING",
            "Un composant necessaire pour lire ce type de fichier n'est pas "
            "disponible sur cette machine." + _CV_TRY_ALTERNATIVE,
        )
    return (
        "CV_FILE_CONVERSION_FAILED",
        "Je n'ai pas reussi a lire ce fichier, probablement parce que le format "
        "n'est pas pris en charge ou que le fichier est abime." + _CV_TRY_ALTERNATIVE,
    )


def _convert_pdf_text_fallback(path: Path) -> str:
    """Best-effort text extraction for PDF files when MarkItDown returns empty."""
    extractors: list[Callable[[Path], str]] = [
        _convert_pdf_with_pdfplumber,
        _convert_pdf_with_pymupdf,
        _convert_pdf_with_rapidocr,
    ]
    for extractor in extractors:
        try:
            text = extractor(path).strip()
        except Exception:  # noqa: BLE001 - try the next local extractor
            continue
        if text:
            return text
    return ""


def _convert_pdf_with_pdfplumber(path: Path) -> str:
    import pdfplumber

    chunks: list[str] = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            text = page.extract_text() or ""
            if text.strip():
                chunks.append(text.strip())
    return "\n\n".join(chunks)


def _convert_pdf_with_pymupdf(path: Path) -> str:
    import fitz

    chunks: list[str] = []
    with fitz.open(path) as document:
        for page in document:
            text = page.get_text("text") or ""
            if text.strip():
                chunks.append(text.strip())
    return "\n\n".join(chunks)


def _convert_pdf_with_rapidocr(path: Path) -> str:
    """OCR image-only PDFs locally with RapidOCR.

    This runs only after MarkItDown and text-layer PDF extractors returned
    nothing. It avoids external services and recovers scanned/image CVs.
    """
    import fitz
    from rapidocr_onnxruntime import RapidOCR

    engine = RapidOCR()
    chunks: list[str] = []
    with tempfile.TemporaryDirectory(prefix="fastjob_ocr_") as temp_dir:
        temp_root = Path(temp_dir)
        with fitz.open(path) as document:
            for page_number, page in enumerate(document, start=1):
                pixmap = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
                image_path = temp_root / f"page_{page_number}.png"
                pixmap.save(image_path)
                result, _ = engine(str(image_path))
                lines = _rapidocr_lines(result)
                if lines:
                    chunks.append("\n".join(lines))
    return "\n\n".join(chunks)


def _rapidocr_lines(result: Any) -> list[str]:
    if not isinstance(result, list):
        return []
    rows: list[tuple[float, float, str]] = []
    for item in result:
        if not isinstance(item, list) or len(item) < 2:
            continue
        box = item[0]
        text = _clean_string(item[1])
        if not text:
            continue
        try:
            y = float(min(point[1] for point in box))
            x = float(min(point[0] for point in box))
        except Exception:  # noqa: BLE001 - keep OCR robust to shape changes
            y = float(len(rows))
            x = 0.0
        rows.append((y, x, text))
    rows.sort(key=lambda row: (row[0], row[1]))
    return [text for _, _, text in rows]


def extract_profile_fields(markdown_text: str, llm_fn: LLMFn) -> dict[str, Any]:
    """Extract structured profile fields from CV Markdown through a caller-supplied LLM."""
    text = markdown_text.strip()
    if not text:
        return {}

    response = llm_fn(_build_extraction_prompt(text))
    payload = _parse_json_object(response)
    return _normalize_extracted_fields(payload)


# ---------------------------------------------------------------------------
# Degraded extraction (no local model required)
# ---------------------------------------------------------------------------

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
_PHONE_RE = re.compile(
    r"(?:(?:\+|00)\d{1,3}[\s.\-]?)?(?:\(?\d{1,4}\)?[\s.\-]?){2,6}\d{2,4}"
)
_NAME_TOKEN_RE = re.compile(r"^[A-ZÀ-ÖØ-Þ][A-Za-zÀ-ÿ'’\-]+$")
_SKILLS_HEADING_RE = re.compile(
    r"(?i)^\s*#*\s*(?:comp[ée]tences?(?:\s+techniques?)?|skills|technical skills|"
    r"hard skills|technologies)\b\s*[:\-]?\s*(.*)$"
)
_NAME_STOPWORDS = ("curriculum", "vitae", "resume", "résumé", "profil", "profile")


def extract_profile_fields_basic(markdown_text: str) -> dict[str, Any]:
    """Deterministic, model-free extraction of the fields we can read reliably
    from raw CV text: email, phone, a best-effort name and a labelled skills
    list.

    Used as the degraded path when the local model is unavailable, so a user is
    never left empty-handed after handing over their CV.
    """
    text = markdown_text.strip()
    if not text:
        return {}

    fields: dict[str, Any] = {}

    email_match = _EMAIL_RE.search(text)
    if email_match:
        fields["email"] = email_match.group(0)

    phone = _guess_phone(text)
    if phone:
        fields["phone"] = phone

    first, last = _guess_name(text)
    if first:
        fields["first_name"] = first
    if last:
        fields["last_name"] = last

    skills = _guess_skills(text)
    if skills:
        fields["skills"] = skills

    return _normalize_extracted_fields(fields)


def describe_extraction_error(exc: BaseException) -> tuple[str, str]:
    """Map an extraction exception to a (code, human French message) pair so the
    API never leaks a raw HTTP 500 into the user-facing path."""
    import urllib.error

    if isinstance(exc, urllib.error.HTTPError):
        if exc.code == 404:
            return (
                "LOCAL_MODEL_UNAVAILABLE",
                "Le modèle d'IA local n'est pas disponible. "
                "Il n'est probablement pas encore installé sur cette machine.",
            )
        return (
            "LOCAL_MODEL_ERROR",
            f"Le service d'IA local a renvoyé une erreur ({exc.code}).",
        )
    if isinstance(exc, urllib.error.URLError):
        return (
            "LOCAL_MODEL_OFFLINE",
            "Le service d'IA local ne répond pas. "
            "Il n'est probablement pas démarré.",
        )
    if isinstance(exc, TimeoutError) or exc.__class__.__name__ == "timeout":
        return (
            "LOCAL_MODEL_TIMEOUT",
            "Le modèle d'IA local a mis trop de temps à répondre.",
        )
    return (
        "CV_EXTRACTION_FAILED",
        "FastJob n'a pas réussi à analyser ce CV automatiquement.",
    )


def _guess_phone(text: str) -> str | None:
    best: str | None = None
    best_len = 0
    for candidate in _PHONE_RE.findall(text):
        candidate = candidate.strip()
        digit_count = len(re.sub(r"\D", "", candidate))
        if not (8 <= digit_count <= 15):
            continue
        if digit_count > best_len:
            best, best_len = candidate, digit_count
    return best


def _guess_name(text: str) -> tuple[str | None, str | None]:
    for line in text.splitlines()[:12]:
        candidate = line.strip().lstrip("#").strip().rstrip("*").strip("*").strip()
        if not candidate or "@" in candidate:
            continue
        if any(ch.isdigit() for ch in candidate):
            continue
        lowered = candidate.casefold()
        if any(word in lowered for word in _NAME_STOPWORDS):
            continue
        tokens = candidate.split()
        if not (2 <= len(tokens) <= 4):
            continue
        if not all(_NAME_TOKEN_RE.match(token) for token in tokens):
            continue
        return tokens[0], " ".join(tokens[1:])
    return None, None


def _guess_skills(text: str) -> list[str]:
    lines = text.splitlines()
    skills: list[str] = []
    for idx, line in enumerate(lines):
        match = _SKILLS_HEADING_RE.match(line)
        if not match:
            continue
        chunks: list[str] = []
        inline = match.group(1).strip()
        if inline:
            chunks.append(inline)
        else:
            for following in lines[idx + 1 : idx + 6]:
                stripped = following.strip()
                if not stripped or stripped.startswith("#"):
                    break
                chunks.append(stripped)
        for chunk in chunks:
            cleaned = chunk.lstrip("-*•·").strip()
            for part in re.split(r"[,;•·|/]|•", cleaned):
                token = part.strip(" .\t-")
                if token and 1 < len(token) <= 40:
                    skills.append(token)
        if skills:
            break
    return _dedupe_strings(skills)


_MAX_SKILL_CHARS = 48
_MAX_SKILL_WORDS = 7
_MAX_SKILLS = 80


def _is_plausible_skill(text: str) -> bool:
    """Return whether text looks like a skill, not a sentence or CV bullet."""
    if len(text) < 2 or len(text) > _MAX_SKILL_CHARS:
        return False
    if len(text.split()) > _MAX_SKILL_WORDS:
        return False
    if ". " in text or "; " in text:
        return False
    return True


def _sanitize_skills(values: Any) -> list[str]:
    """Keep only plausible, deduplicated skills, capped to a sane number."""
    if not isinstance(values, (list, tuple)):
        return []
    cleaned: list[str] = []
    for value in values:
        text = str(value).strip().lstrip("-*•·").strip()
        if text and text[-1] in ".,;:":
            text = text[:-1].strip()
        if _is_plausible_skill(text):
            cleaned.append(text)
    return _dedupe_strings(cleaned)[:_MAX_SKILLS]


def import_cv_to_profile(
    file_path: Path,
    connection: sqlite3.Connection,
    llm_fn: LLMFn,
    *,
    overwrite: bool = False,
    converter_fn: ConverterFn | None = None,
    user_id: int = 1,
) -> ImportResult:
    """Convert, extract, and persist CV fields into the local profile tables."""
    converter = converter_fn or convert_cv_to_markdown
    warnings: list[str] = []
    try:
        markdown = converter(Path(file_path))
    except Exception as exc:
        return ImportResult(warnings=[f"cv_conversion_failed: {exc}"])

    if not markdown.strip():
        return ImportResult(warnings=["cv_conversion_empty"])

    try:
        fields = extract_profile_fields(markdown, llm_fn)
    except Exception as exc:
        return ImportResult(warnings=[f"cv_extraction_failed: {exc}"])

    if not fields:
        warnings.append("cv_no_profile_fields_extracted")

    result = apply_extracted_profile_fields(
        connection,
        fields,
        overwrite=overwrite,
        user_id=user_id,
    )
    return ImportResult(
        fields_updated=result.fields_updated,
        skills_found=result.skills_found,
        warnings=warnings + result.warnings,
    )


def apply_extracted_profile_fields(
    connection: sqlite3.Connection,
    extracted_fields: dict[str, Any],
    *,
    overwrite: bool = False,
    user_id: int = 1,
) -> ImportResult:
    """Persist normalized extracted fields while protecting existing profile values."""
    fields = _normalize_extracted_fields(extracted_fields)
    current_profile = get_profile(connection, user_id=user_id)
    current_cv = get_cv_profile(connection, user_id=user_id)

    user_updates: dict[str, Any] = {}
    for field_name in ("first_name", "last_name", "email", "phone", "address"):
        value = fields.get(field_name)
        if not value:
            continue
        current_value = getattr(current_profile, field_name, None) if current_profile else None
        if overwrite or not _has_value(current_value):
            user_updates[field_name] = value

    skills = _dedupe_strings(fields.get("skills", []))
    existing_required = current_profile.skills_required if current_profile else []
    merged_required = _merge_unique(existing_required, skills)
    if skills and (overwrite or merged_required != existing_required):
        user_updates["skills_required"] = merged_required if not overwrite else skills

    cv_updates: dict[str, Any] = {}
    scalar_fields = ("headline", "summary")
    for field_name in scalar_fields:
        value = fields.get(field_name)
        if not value:
            continue
        current_value = getattr(current_cv, field_name, None) if current_cv else None
        if overwrite or not _has_value(current_value):
            cv_updates[field_name] = value

    target_roles = _dedupe_strings(fields.get("target_roles", []))
    current_roles = current_cv.target_roles if current_cv else []
    merged_roles = _merge_unique(current_roles, target_roles)
    if target_roles and (overwrite or merged_roles != current_roles):
        cv_updates["target_roles"] = target_roles if overwrite else merged_roles

    current_core_skills = current_cv.core_skills if current_cv else []
    merged_core_skills = _merge_unique(current_core_skills, skills)
    if skills and (overwrite or merged_core_skills != current_core_skills):
        cv_updates["core_skills"] = skills if overwrite else merged_core_skills

    list_fields = {
        "experiences": "work_history",
        "education_entries": "education",
        "languages": "languages",
        "certifications": "certifications",
        "projects": "projects",
    }
    for target_field, extracted_field in list_fields.items():
        values = fields.get(extracted_field, [])
        if not values:
            continue
        current_value = getattr(current_cv, target_field, []) if current_cv else []
        if overwrite or not _has_value(current_value):
            cv_updates[target_field] = values

    updated: list[str] = []
    if user_updates:
        upsert_profile(connection, **user_updates, user_id=user_id)
        updated.extend(f"user_profile.{name}" for name in sorted(user_updates))
    if cv_updates:
        upsert_cv_profile(connection, **cv_updates, user_id=user_id)
        updated.extend(f"cv_profile.{name}" for name in sorted(cv_updates))

    return ImportResult(fields_updated=sorted(updated), skills_found=len(skills), warnings=[])


def build_import_preview(extracted_fields: dict[str, Any]) -> dict[str, Any]:
    """Return a stable, normalized preview payload for CLI output."""
    fields = _normalize_extracted_fields(extracted_fields)
    return {
        "identity": {
            key: fields.get(key)
            for key in ("first_name", "last_name", "email", "phone", "address")
            if fields.get(key)
        },
        "headline": fields.get("headline"),
        "summary": fields.get("summary"),
        "target_roles": fields.get("target_roles", []),
        "skills": fields.get("skills", []),
        "work_history": fields.get("work_history", []),
        "education": fields.get("education", []),
        "languages": fields.get("languages", []),
        "certifications": fields.get("certifications", []),
        "projects": fields.get("projects", []),
    }


def _build_extraction_prompt(markdown_text: str) -> str:
    return (
        "Extract local job-search profile data from this CV Markdown.\n"
        "Return exactly one JSON object only, without commentary or Markdown fences.\n"
        "Do not explain how to write a CV. Do not summarize the document. "
        "If the document is a guide containing example CVs, extract the concrete "
        "example candidate profile from the CV text.\n"
        "Use these keys when present: first_name, last_name, email, phone, address, "
        "headline, summary, target_roles, skills, work_history, education, languages, "
        "certifications, projects.\n"
        "skills and target_roles must be arrays of strings. work_history, education, "
        "languages, certifications, and projects must be arrays of objects. "
        "Do not invent facts that are not supported by the CV text.\n\n"
        f"CV Markdown:\n{markdown_text[:20000]}"
    )


def _parse_json_object(text: str) -> dict[str, Any]:
    cleaned = text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, flags=re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1)
    else:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end != -1 and end > start:
            cleaned = cleaned[start : end + 1]

    parsed = json.loads(cleaned)
    if not isinstance(parsed, dict):
        raise ValueError("LLM extraction did not return a JSON object.")
    return parsed


def _normalize_extracted_fields(fields: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(fields, dict):
        return {}

    normalized: dict[str, Any] = {}
    for key in ("first_name", "last_name", "email", "phone", "address", "headline", "summary"):
        value = _clean_string(fields.get(key))
        if value:
            normalized[key] = value

    normalized["target_roles"] = _dedupe_strings(fields.get("target_roles", []))
    normalized["skills"] = _sanitize_skills(fields.get("skills", []))

    for key in ("work_history", "education", "languages", "certifications", "projects"):
        normalized[key] = _normalize_object_list(fields.get(key, []))

    return normalized


def _clean_string(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _dedupe_strings(values: Any) -> list[str]:
    if isinstance(values, str):
        raw_values = [values]
    elif isinstance(values, list):
        raw_values = values
    else:
        raw_values = []

    result: list[str] = []
    seen: set[str] = set()
    for value in raw_values:
        text = _clean_string(value)
        if not text:
            continue
        key = text.casefold()
        if key not in seen:
            seen.add(key)
            result.append(text)
    return result


def _normalize_object_list(values: Any) -> list[dict[str, Any]]:
    if not isinstance(values, list):
        return []
    result: list[dict[str, Any]] = []
    for item in values:
        if isinstance(item, str):
            text = _clean_string(item)
            if text:
                result.append({"value": text})
            continue
        if not isinstance(item, dict):
            continue
        cleaned = {
            str(key): value
            for key, value in item.items()
            if _has_value(value)
        }
        if cleaned:
            result.append(cleaned)
    return result


def _merge_unique(existing: list[str], incoming: list[str]) -> list[str]:
    result = list(existing)
    seen = {item.casefold() for item in result}
    for item in incoming:
        if item.casefold() not in seen:
            seen.add(item.casefold())
            result.append(item)
    return result


def _has_value(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, dict, tuple, set)):
        return bool(value)
    return True
