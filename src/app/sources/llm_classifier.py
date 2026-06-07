"""LLM-based source classification for job site discovery.

Uses a local Ollama model to semantically evaluate whether a web page
is a useful job-hunting source (job board, careers page, aggregator, etc.)
for job searching across any profession, sector, geography, or remote
arrangement — the assessment must not assume a tech/developer/Toulouse focus.
"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass

from app.llm.ollama_client import generate

logger = logging.getLogger(__name__)

_CLASSIFICATION_SYSTEM = (
    "You are a precise web analyst that classifies websites for job searching. "
    "You always respond with valid JSON and nothing else."
)

_CLASSIFICATION_PROMPT = """\
Analyze this web page and determine if it is useful for job searching.

URL: {url}
Link text (if any): {link_text}
Page content (first {max_chars} chars):
---
{content}
---

Respond with ONLY a JSON object (no markdown, no explanation) with these fields:
{{
  "site_type": one of "job_board", "company_careers", "aggregator", "staffing_agency", "news", "unrelated",
  "relevance_score": float from 0.0 to 1.0 (1.0 = a genuinely useful job-search resource for any profession),
  "geography": one of "toulouse", "france", "europe", "global", "other",
  "job_domain": one of "tech", "ai_ml", "general", "niche_other",
  "estimated_volume": one of "high", "medium", "low", "unknown",
  "has_developer_jobs": true or false,
  "reasoning": "Brief one-sentence explanation"
}}

Focus: Is this site a genuine job-search resource (job board, careers page,
aggregator, staffing agency) — for ANY profession, sector, or location, not
limited to tech, developer, AI, or any specific city or region?
"""

# Maximum characters of page content to send to the LLM
MAX_CONTENT_CHARS = 3000

# Valid values for structured fields
_VALID_SITE_TYPES = frozenset({
    "job_board", "company_careers", "aggregator",
    "staffing_agency", "news", "unrelated",
})
_VALID_GEOGRAPHIES = frozenset({
    "toulouse", "france", "europe", "global", "other",
})
_VALID_JOB_DOMAINS = frozenset({
    "tech", "ai_ml", "general", "niche_other",
})
_VALID_VOLUMES = frozenset({
    "high", "medium", "low", "unknown",
})


@dataclass(frozen=True, slots=True)
class LLMSourceClassification:
    """Result of LLM-based source classification."""
    site_type: str
    relevance_score: float
    geography: str
    job_domain: str
    estimated_volume: str
    has_developer_jobs: bool
    reasoning: str


def _clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def _parse_classification_response(raw: str) -> LLMSourceClassification:
    """Parse LLM JSON response into a validated LLMSourceClassification.

    Applies defensive normalization: unknown values are replaced with safe
    defaults rather than raising.
    """
    # Strip markdown code fences if present
    text = raw.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        lines = [l for l in lines if not l.strip().startswith("```")]
        text = "\n".join(lines).strip()

    data = json.loads(text)

    site_type = str(data.get("site_type", "unrelated")).lower().strip()
    if site_type not in _VALID_SITE_TYPES:
        site_type = "unrelated"

    try:
        relevance_score = float(data.get("relevance_score", 0.0))
    except (TypeError, ValueError):
        relevance_score = 0.0
    relevance_score = _clamp(relevance_score, 0.0, 1.0)

    geography = str(data.get("geography", "other")).lower().strip()
    if geography not in _VALID_GEOGRAPHIES:
        geography = "other"

    job_domain = str(data.get("job_domain", "general")).lower().strip()
    if job_domain not in _VALID_JOB_DOMAINS:
        job_domain = "general"

    estimated_volume = str(data.get("estimated_volume", "unknown")).lower().strip()
    if estimated_volume not in _VALID_VOLUMES:
        estimated_volume = "unknown"

    has_developer_jobs = bool(data.get("has_developer_jobs", False))
    reasoning = str(data.get("reasoning", "")).strip()

    return LLMSourceClassification(
        site_type=site_type,
        relevance_score=round(relevance_score, 2),
        geography=geography,
        job_domain=job_domain,
        estimated_volume=estimated_volume,
        has_developer_jobs=has_developer_jobs,
        reasoning=reasoning,
    )


def classify_source_with_llm(
    url: str,
    *,
    page_content: str = "",
    link_text: str = "",
    model: str = "qwen3:8b",
    max_content_chars: int = MAX_CONTENT_CHARS,
) -> LLMSourceClassification:
    """Classify a web source using the local Ollama LLM.

    Returns an LLMSourceClassification with the model's assessment.
    On LLM failure, returns a conservative fallback classification.
    """
    truncated = page_content[:max_content_chars] if page_content else "(no content available)"

    prompt = _CLASSIFICATION_PROMPT.format(
        url=url,
        link_text=link_text or "(none)",
        max_chars=max_content_chars,
        content=truncated,
    )

    try:
        raw = generate(
            prompt,
            model=model,
            system=_CLASSIFICATION_SYSTEM,
            temperature=0.1,
        )
        return _parse_classification_response(raw)
    except json.JSONDecodeError:
        logger.warning("LLM returned invalid JSON for %s, using fallback", url)
        return _fallback_classification(url)
    except Exception:
        logger.warning("LLM classification failed for %s, using fallback", url, exc_info=True)
        return _fallback_classification(url)


def _fallback_classification(url: str) -> LLMSourceClassification:
    """Return a conservative fallback when LLM is unavailable or fails."""
    return LLMSourceClassification(
        site_type="unrelated",
        relevance_score=0.0,
        geography="other",
        job_domain="general",
        estimated_volume="unknown",
        has_developer_jobs=False,
        reasoning=f"LLM classification failed for {url}; fallback to conservative default",
    )
