"""Deterministic, profession-neutral job-offer analysis.

Extracts structured requirements and ATS-style keywords from a raw job-offer
dict so the matching/planning layers have something stable to work against.
No network or LLM calls — purely local text analysis, same spirit as
:mod:`app.cv_generation`.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

_WORD_RE = re.compile(r"[a-zà-öø-ÿ][a-zà-öø-ÿ0-9+#.-]{1,}")

# Generic French/English filler words excluded from keyword extraction. Kept
# intentionally short and language-agnostic-ish — this is a coarse signal,
# not a linguistic pipeline.
_STOPWORDS = frozenset(
    {
        "the", "and", "for", "with", "you", "your", "our", "are", "have",
        "this", "that", "from", "will", "able", "team", "work", "job",
        "les", "des", "une", "un", "et", "de", "la", "le", "du", "en",
        "vous", "nous", "pour", "dans", "votre", "notre", "est", "sur",
        "au", "aux", "ce", "cette", "ces", "qui", "que", "avec", "plus",
    }
)

_MUST_HAVE_MARKERS = (
    "required", "must", "essential", "indispensable", "exigé", "exige",
    "obligatoire", "requis", "impératif",
)
_NICE_TO_HAVE_MARKERS = (
    "preferred", "nice to have", "bonus", "plus", "souhaité", "souhaite",
    "apprécié", "apprecie", "idéalement", "idealement", "atout",
)


@dataclass(frozen=True)
class JobRequirement:
    """A single requirement line extracted from a job offer."""

    id: str
    text: str
    keywords: tuple[str, ...]
    requirement_type: str = "must_have"  # must_have | nice_to_have


@dataclass(frozen=True)
class JobAnalysis:
    """Structured, inspectable view of a job offer."""

    title: str
    company: str | None
    requirements: tuple[JobRequirement, ...]
    ats_keywords: tuple[str, ...]


def _extract_keywords(text: str, *, limit: int = 40) -> tuple[str, ...]:
    seen: list[str] = []
    for match in _WORD_RE.finditer(text.lower()):
        word = match.group(0)
        if len(word) < 3 or word in _STOPWORDS:
            continue
        if word not in seen:
            seen.append(word)
        if len(seen) >= limit:
            break
    return tuple(seen)


def _classify_requirement_type(text: str) -> str:
    lowered = text.lower()
    if any(marker in lowered for marker in _NICE_TO_HAVE_MARKERS):
        return "nice_to_have"
    if any(marker in lowered for marker in _MUST_HAVE_MARKERS):
        return "must_have"
    return "must_have"


def _split_requirement_lines(text: str) -> list[str]:
    lines: list[str] = []
    for raw_line in re.split(r"[\n\r]+|[•▪●·]|(?<=[.;])\s{2,}", text):
        candidate = raw_line.strip(" \t-•▪●·*")
        if len(candidate) >= 8:
            lines.append(candidate)
    return lines


def analyze_job_offer(job_offer: dict[str, Any]) -> JobAnalysis:
    """Build a :class:`JobAnalysis` from a raw job-offer dict.

    Expected (all-optional) keys: ``title``, ``company``, ``description``,
    ``requirements`` (list of strings), ``responsibilities`` (list of
    strings). Missing fields degrade gracefully — this never raises on a
    sparse offer, it simply produces a sparser analysis.
    """
    title = str(job_offer.get("title") or "").strip()
    company = (str(job_offer.get("company")).strip() or None) if job_offer.get("company") else None
    description = str(job_offer.get("description") or "").strip()

    requirement_lines: list[str] = []
    raw_requirements = job_offer.get("requirements")
    if isinstance(raw_requirements, list):
        requirement_lines.extend(str(item).strip() for item in raw_requirements if str(item).strip())
    if description:
        requirement_lines.extend(_split_requirement_lines(description))

    requirements: list[JobRequirement] = []
    seen_text: set[str] = set()
    for index, line in enumerate(requirement_lines):
        normalized = line.strip().lower()
        if not normalized or normalized in seen_text:
            continue
        seen_text.add(normalized)
        requirements.append(
            JobRequirement(
                id=f"req-{index + 1}",
                text=line.strip(),
                keywords=_extract_keywords(line, limit=12),
                requirement_type=_classify_requirement_type(line),
            )
        )

    combined_text = " ".join(filter(None, [title, description, " ".join(requirement_lines)]))
    ats_keywords = _extract_keywords(combined_text, limit=40)

    return JobAnalysis(
        title=title,
        company=company,
        requirements=tuple(requirements),
        ats_keywords=ats_keywords,
    )
