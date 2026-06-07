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
  "geographic_scope": one of "global", "remote", "country", "region", "city", "unknown" — how broad or narrow is the site's geographic coverage?,
  "geographic_focus": the specific place name if geographic_scope is "country", "region", or "city" (e.g. "France", "Europe", "Toulouse", "Lyon"), otherwise null — do not privilege any single place,
  "resource_focus": one of "multi_profession" (covers many different professions/sectors), "profession_specific" (dedicated to one profession or role, e.g. nurses, chefs, developers, accountants), "sector_specific" (dedicated to one industry across several roles, e.g. healthcare, hospitality, construction, tech), "general_job_board" (broad horizontal aggregator with no particular focus), "niche_other" (some other narrow focus), "unknown",
  "estimated_volume": one of "high", "medium", "low", "unknown",
  "has_relevant_job_listings": true or false (does this site actually list job openings, for any profession — not specifically developer/tech roles?),
  "reasoning": "Brief one-sentence explanation"
}}

Focus: Is this site a genuine job-search resource (job board, careers page,
aggregator, staffing agency) — for ANY profession, sector, or location, not
limited to tech, developer, AI, or any specific city or region? A site that is
explicitly about one profession or one place (e.g. nursing jobs, or jobs in
Toulouse) is just as valid a resource as a generic one — describe it through
"resource_focus"/"geographic_focus", do not treat tech/developer/Toulouse as a
universal default or privileged category.
"""

# Maximum characters of page content to send to the LLM
MAX_CONTENT_CHARS = 3000

# Valid values for structured fields
_VALID_SITE_TYPES = frozenset({
    "job_board", "company_careers", "aggregator",
    "staffing_agency", "news", "unrelated",
})
_VALID_GEOGRAPHIC_SCOPES = frozenset({
    "global", "remote", "country", "region", "city", "unknown",
})
_VALID_RESOURCE_FOCUSES = frozenset({
    "multi_profession", "profession_specific", "sector_specific",
    "general_job_board", "niche_other", "unknown",
})
_VALID_VOLUMES = frozenset({
    "high", "medium", "low", "unknown",
})


@dataclass(frozen=True, slots=True)
class LLMSourceClassification:
    """Result of LLM-based source classification.

    The structured fields are deliberately profession- and geography-neutral:
    no profession (e.g. "developer"), sector (e.g. "tech"/"ai_ml"), or place
    (e.g. "Toulouse") is a privileged built-in category. A source about one
    specific profession or place is represented as ordinary data via
    `resource_focus`/`geographic_focus`, on equal footing with any other.
    """
    site_type: str
    relevance_score: float
    geographic_scope: str
    geographic_focus: str | None
    resource_focus: str
    estimated_volume: str
    has_relevant_job_listings: bool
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

    geographic_scope = str(data.get("geographic_scope", "unknown")).lower().strip()
    if geographic_scope not in _VALID_GEOGRAPHIC_SCOPES:
        geographic_scope = "unknown"

    geographic_focus_raw = data.get("geographic_focus")
    geographic_focus = str(geographic_focus_raw).strip() if geographic_focus_raw else None
    if not geographic_focus:
        geographic_focus = None

    resource_focus = str(data.get("resource_focus", "unknown")).lower().strip()
    if resource_focus not in _VALID_RESOURCE_FOCUSES:
        resource_focus = "unknown"

    estimated_volume = str(data.get("estimated_volume", "unknown")).lower().strip()
    if estimated_volume not in _VALID_VOLUMES:
        estimated_volume = "unknown"

    has_relevant_job_listings = bool(data.get("has_relevant_job_listings", False))
    reasoning = str(data.get("reasoning", "")).strip()

    return LLMSourceClassification(
        site_type=site_type,
        relevance_score=round(relevance_score, 2),
        geographic_scope=geographic_scope,
        geographic_focus=geographic_focus,
        resource_focus=resource_focus,
        estimated_volume=estimated_volume,
        has_relevant_job_listings=has_relevant_job_listings,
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
        geographic_scope="unknown",
        geographic_focus=None,
        resource_focus="unknown",
        estimated_volume="unknown",
        has_relevant_job_listings=False,
        reasoning=f"LLM classification failed for {url}; fallback to conservative default",
    )
