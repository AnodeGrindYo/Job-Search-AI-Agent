"""Generic LLM-based job extractor for any web page.

Unlike ``llm_careers.py`` which targets company careers pages specifically,
this module handles **any** page type: job board listings, single job
postings, career hubs, aggregator pages, etc.

The extraction works in two phases:
1. **Classify** the page type (listing, single-job, careers-hub, irrelevant).
2. **Extract** structured job data using a prompt tailored to the page type.

Returns ``List[Dict]`` compatible with the existing parser pipeline.
"""
from __future__ import annotations

import json
import re
from typing import Any

from .llm_careers import simplify_html_for_llm, _parse_llm_json

# -- Page classification ----------------------------------------------------

_CLASSIFY_SYSTEM = (
    "You are a web page classifier. You classify job-related web pages. "
    "You ONLY output valid JSON — no markdown fences, no explanation."
)

_CLASSIFY_PROMPT = """\
Classify this web page into one of these categories:
- "job_listing": a page listing multiple job openings (job board, search results)
- "single_job": a page describing a single specific job posting
- "careers_hub": a company careers/jobs overview page with links to positions
- "irrelevant": not a job-related page, or no useful job data

Return a JSON object with:
- "page_type": one of the four categories above
- "confidence": a number between 0 and 1

Output ONLY the JSON object, nothing else.

Page content (first 2000 chars):
{content_preview}"""

# -- Extraction prompts per page type ----------------------------------------

_EXTRACT_SYSTEM = (
    "You are a structured data extraction assistant. You extract job "
    "openings from web pages. You ONLY output valid JSON "
    "— no markdown fences, no explanation, no commentary."
)

_EXTRACT_LISTING_PROMPT = """\
Extract all job openings from this job board / listing page.

Return a JSON array of objects. Each object MUST have these keys:
- "title": job title (string, required)
- "url": direct link to the job posting if available (string or null)
- "company": company name (string or null)
- "location": job location (string or null)
- "remote": remote work info like "remote", "hybrid", "on-site" (string or null)
- "salary": salary info if mentioned (string or null)
- "contract_type": "CDI", "CDD", "freelance", "internship", etc. (string or null)
- "stack": technologies/tools mentioned (string or null)
- "published": publication date if visible (string or null)
- "snippet": short description or first sentence (string or null)
- "description": best available role description text visible on the page (string or null)

Rules:
- Only include actual job postings, not navigation links or ads.
- If no job openings are found, return an empty array: []
- Output ONLY the JSON array, nothing else.

Source: {source_name}
Page content:
{content}"""

_EXTRACT_SINGLE_PROMPT = """\
Extract the job posting details from this single job page.

Return a JSON array with exactly ONE object having these keys:
- "title": job title (string, required)
- "url": canonical URL of this posting if visible (string or null)
- "company": company name (string, required)
- "location": job location (string or null)
- "remote": remote work info like "remote", "hybrid", "on-site" (string or null)
- "salary": salary info if mentioned (string or null)
- "contract_type": "CDI", "CDD", "freelance", "internship", etc. (string or null)
- "stack": technologies/tools mentioned (string or null)
- "published": publication date if visible (string or null)
- "snippet": short description, first 1-2 sentences of the job (string or null)
- "description": the best available job description text, preserving responsibilities/requirements when visible (string or null)

Rules:
- If this is not actually a job posting, return an empty array: []
- Output ONLY the JSON array, nothing else.

Source: {source_name}
Page content:
{content}"""

_EXTRACT_HUB_PROMPT = """\
Extract all job openings from this company careers/jobs page.

Return a JSON array of objects. Each object MUST have these keys:
- "title": job title (string, required)
- "url": direct link to the job posting if available (string or null)
- "company": company name (string or null)
- "location": job location (string or null)
- "remote": remote work info like "remote", "hybrid", "on-site" (string or null)
- "salary": salary info if mentioned (string or null)
- "contract_type": "CDI", "CDD", "freelance", "internship", etc. (string or null)
- "stack": technologies/tools mentioned (string or null)
- "published": publication date if visible (string or null)
- "snippet": short description or first sentence (string or null)
- "description": best available role description text visible on the page (string or null)

Rules:
- Only include actual job postings, not general company information.
- If no job openings are found, return an empty array: []
- Output ONLY the JSON array, nothing else.

Source: {source_name}
Page content:
{content}"""

_PROMPTS_BY_TYPE = {
    "job_listing": _EXTRACT_LISTING_PROMPT,
    "single_job": _EXTRACT_SINGLE_PROMPT,
    "careers_hub": _EXTRACT_HUB_PROMPT,
}

# Max chars for content fed to the extraction LLM call.
_MAX_CONTENT_CHARS = 12_000
# Max chars for the classification preview.
_MAX_PREVIEW_CHARS = 2_000


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def classify_page(
    content: str,
    *,
    generate_fn: Any | None = None,
    model: str = "qwen3:8b",
    base_url: str = "http://localhost:11434",
) -> dict[str, Any]:
    """Classify a page as job_listing, single_job, careers_hub, or irrelevant.

    Args:
        content: Simplified text of the page (output of simplify_html_for_llm).
        generate_fn: Optional callable(prompt, model, system, base_url,
            temperature) -> str.  Defaults to ollama_client.generate.
        model: Ollama model name.
        base_url: Ollama API base URL.

    Returns:
        Dict with "page_type" and "confidence" keys.
    """
    if not content or not content.strip():
        return {"page_type": "irrelevant", "confidence": 1.0}

    preview = content[:_MAX_PREVIEW_CHARS]
    prompt = _CLASSIFY_PROMPT.format(content_preview=preview)

    gen = generate_fn or _default_generate_fn()

    try:
        raw = gen(
            prompt,
            model=model,
            system=_CLASSIFY_SYSTEM,
            base_url=base_url,
            temperature=0.1,
        )
    except Exception:
        return {"page_type": "irrelevant", "confidence": 0.0}

    return _parse_classification(raw)


def extract_jobs(
    html: str,
    source_name: str,
    *,
    generate_fn: Any | None = None,
    model: str = "qwen3:8b",
    base_url: str = "http://localhost:11434",
    page_type: str | None = None,
) -> list[dict[str, Any]]:
    """Extract job openings from any web page using a local LLM.

    This is the main entry point.  If *page_type* is not provided, the
    page is classified first.  Pages classified as ``"irrelevant"`` are
    skipped (returns ``[]``).

    Args:
        html: Raw HTML of the page.
        source_name: Human label for the source (used in the prompt).
        generate_fn: Optional callable for LLM generation.
        model: Ollama model name.
        base_url: Ollama API base URL.
        page_type: Override automatic classification.

    Returns:
        List of job dicts with keys: title, company, url, location, remote,
        salary, contract_type, stack, published, snippet, description.
    """
    if not html or not html.strip():
        return []

    content = simplify_html_for_llm(html)
    if not content.strip():
        return []

    gen = generate_fn or _default_generate_fn()

    # Phase 1: classify (unless overridden)
    if page_type is None:
        classification = classify_page(
            content, generate_fn=gen, model=model, base_url=base_url,
        )
        page_type = classification.get("page_type", "irrelevant")

    if page_type == "irrelevant":
        return []

    # Phase 2: extract using type-specific prompt
    prompt_template = _PROMPTS_BY_TYPE.get(page_type, _EXTRACT_LISTING_PROMPT)

    truncated = content[:_MAX_CONTENT_CHARS]
    if len(content) > _MAX_CONTENT_CHARS:
        truncated += "\n[... page truncated ...]"

    prompt = prompt_template.format(
        source_name=source_name,
        content=truncated,
    )

    try:
        raw = gen(
            prompt,
            model=model,
            system=_EXTRACT_SYSTEM,
            base_url=base_url,
            temperature=0.1,
        )
    except Exception:
        return []

    jobs = _parse_llm_json(raw)
    return _normalize_jobs(jobs, source_name, page_type=page_type)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _default_generate_fn():
    """Lazy import of ollama_client.generate."""
    from app.llm.ollama_client import generate
    return generate


def _parse_classification(text: str) -> dict[str, Any]:
    """Parse page classification JSON from LLM output."""
    # Strip qwen3 thinking tags
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    text = text.strip()

    # Strip markdown code fences
    text = re.sub(r"^```(?:json)?\s*\n?", "", text)
    text = re.sub(r"\n?```\s*$", "", text)
    text = text.strip()

    valid_types = {"job_listing", "single_job", "careers_hub", "irrelevant"}

    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            pt = parsed.get("page_type", "irrelevant")
            if pt not in valid_types:
                pt = "irrelevant"
            conf = parsed.get("confidence", 0.5)
            try:
                conf = float(conf)
            except (TypeError, ValueError):
                conf = 0.5
            return {"page_type": pt, "confidence": max(0.0, min(1.0, conf))}
    except json.JSONDecodeError:
        pass

    # Fallback: look for a known type string in the raw text
    text_lower = text.lower()
    for pt in ("job_listing", "single_job", "careers_hub"):
        if pt in text_lower:
            return {"page_type": pt, "confidence": 0.3}

    return {"page_type": "irrelevant", "confidence": 0.0}


def _normalize_jobs(
    raw_jobs: list[dict], source_name: str, *, page_type: str | None = None,
) -> list[dict[str, Any]]:
    """Ensure all required keys exist and filter out garbage entries."""
    if page_type == "single_job":
        description_source = "single_job_llm"
    elif page_type == "careers_hub":
        description_source = "careers_hub_llm"
    else:
        description_source = "listing_page_llm"

    result: list[dict[str, Any]] = []
    for job in raw_jobs:
        title = _safe_str(job.get("title"))
        if not title:
            continue
        description = _safe_str(job.get("description")) or None
        result.append({
            "title": title,
            "company": _safe_str(job.get("company")) or source_name,
            "url": _safe_str(job.get("url")) or None,
            "location": _safe_str(job.get("location")) or None,
            "remote": _safe_str(job.get("remote")) or None,
            "salary": _safe_str(job.get("salary")) or None,
            "contract_type": _safe_str(job.get("contract_type")) or None,
            "stack": _safe_str(job.get("stack")) or None,
            "published": _safe_str(job.get("published")) or None,
            "snippet": _safe_str(job.get("snippet")) or None,
            "description": description,
            "description_source": description_source if description else None,
        })
    return result


def _safe_str(value: Any) -> str:
    """Coerce a value to a stripped string, returning '' for None/non-str."""
    if value is None:
        return ""
    if not isinstance(value, str):
        return str(value).strip()
    return value.strip()
