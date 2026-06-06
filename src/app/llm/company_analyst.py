"""LLM-powered company analysis module (INIT-0062e).

Given a company record, its openings, and collected evidence, the LLM
produces a structured analysis that complements the deterministic
intelligence snapshot with reasoning that heuristics cannot capture.

All LLM calls are through a pluggable ``generate_fn`` for testability.
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass


@dataclass(slots=True)
class CompanyAnalysis:
    """Structured LLM analysis of a company."""

    summary_activity: str = ""
    summary_tech_stack: str = ""
    summary_culture: str = ""
    best_positioning_angle: str = ""
    fit_score: float = 0.0
    fit_reasoning: str = ""
    weak_signals: list[str] | None = None

    def to_dict(self) -> dict:
        d = asdict(self)
        if d["weak_signals"] is None:
            d["weak_signals"] = []
        return d


# Max chars of context to feed LLM
_MAX_CONTEXT_CHARS = 8_000


# ------------------------------------------------------------------
# Prompt building
# ------------------------------------------------------------------

_GENERIC_USER_PROFILE = (
    "The user is a job seeker. Their profile and preferences are defined "
    "in the active TargetProfile. Evaluate company fit based on the "
    "company data provided, without assuming any specific profession, "
    "location, or technology stack."
)


def _build_user_profile_text(target_profile: object | None = None) -> str:
    """Build a user-profile sentence for the LLM prompt from the active TargetProfile.

    Falls back to a generic neutral sentence when no profile is available.
    """
    if target_profile is None:
        return _GENERIC_USER_PROFILE

    roles = getattr(target_profile, "target_roles", ())
    locations = getattr(target_profile, "target_locations", ())
    remote_policy = getattr(target_profile, "remote_policy", "any")
    is_compat = getattr(target_profile, "is_compat_default", True)

    if is_compat or not (roles or locations):
        return _GENERIC_USER_PROFILE

    parts: list[str] = []
    if roles:
        roles_str = ", ".join(str(r) for r in roles[:3])
        parts.append(f"The user is looking for: {roles_str}.")
    if locations:
        locs_str = ", ".join(str(l) for l in locations[:3])
        parts.append(f"Target location(s): {locs_str}.")
    if remote_policy and remote_policy != "any":
        parts.append(f"Remote policy: {remote_policy}.")

    return " ".join(parts) if parts else _GENERIC_USER_PROFILE


def _build_company_context(
    company: dict,
    openings: list[dict],
    evidence: dict | None = None,
) -> str:
    """Build a compact text summary of known company data for the prompt."""
    parts: list[str] = []

    # Company basics
    name = company.get("canonical_name") or company.get("name", "unknown")
    parts.append(f"Company: {name}")
    if company.get("domain"):
        parts.append(f"Domain: {company['domain']}")
    if company.get("company_type"):
        parts.append(f"Type: {company['company_type']}")
    if company.get("sector"):
        parts.append(f"Sector: {company['sector']}")
    if company.get("size_band"):
        parts.append(f"Size: {company['size_band']}")
    if company.get("headquarters_city"):
        parts.append(f"HQ: {company['headquarters_city']}")
    if company.get("has_toulouse_presence"):
        parts.append("Has Toulouse presence: yes")
    if company.get("careers_url"):
        parts.append(f"Careers URL: {company['careers_url']}")
    if company.get("notes"):
        parts.append(f"Notes: {company['notes'][:500]}")

    # Openings
    if openings:
        parts.append(f"\nOpenings ({len(openings)} total):")
        for op in openings[:15]:  # cap at 15
            title = op.get("raw_title") or op.get("title", "untitled")
            loc = op.get("raw_location") or op.get("location", "")
            remote = op.get("remote_type") or op.get("remote", "")
            line = f"  - {title}"
            if loc:
                line += f" | {loc}"
            if remote:
                line += f" | remote={remote}"
            parts.append(line)

    # Evidence
    if evidence:
        if evidence.get("technical_signals"):
            parts.append(f"\nTechnical signals: {evidence['technical_signals'][:500]}")
        if evidence.get("ai_signals"):
            parts.append(f"AI signals: {evidence['ai_signals'][:300]}")
        if evidence.get("data_signals"):
            parts.append(f"Data signals: {evidence['data_signals'][:300]}")
        if evidence.get("software_signals"):
            parts.append(f"Software signals: {evidence['software_signals'][:300]}")
        if evidence.get("hiring_signals"):
            parts.append(f"Hiring signals: {evidence['hiring_signals'][:300]}")
        if evidence.get("local_presence_details"):
            parts.append(f"Local presence: {evidence['local_presence_details'][:300]}")

    text = "\n".join(parts)
    return text[:_MAX_CONTEXT_CHARS]


def _build_analysis_prompt(
    company_context: str,
    target_profile: object | None = None,
) -> str:
    """Build the LLM prompt for company analysis."""
    user_profile_text = _build_user_profile_text(target_profile)
    return f"""{user_profile_text}

Analyze the following company and produce a structured assessment:

{company_context}

Return a JSON object with exactly these keys:
- "summary_activity": What the company does (2-3 sentences)
- "summary_tech_stack": Technologies and tools identified or likely used
- "summary_culture": Work culture signals (remote policy, startup/corporate, growth stage)
- "best_positioning_angle": How the user should position their candidacy for this company (1-2 sentences)
- "fit_score": Float 0.0-1.0 indicating overall fit for the user profile
- "fit_reasoning": One sentence explaining the fit score
- "weak_signals": Array of strings — subtle signals regex can't catch (growth indicators, red flags, opportunities)

Be concise. If information is insufficient for a field, write "insufficient data".
Return ONLY the JSON object, no other text."""


# ------------------------------------------------------------------
# Response parsing
# ------------------------------------------------------------------

def _parse_analysis_response(text: str) -> CompanyAnalysis:
    """Parse the LLM JSON response into a CompanyAnalysis."""
    cleaned = text.strip()

    # Strip thinking tags
    if "<think>" in cleaned:
        idx = cleaned.rfind("</think>")
        if idx != -1:
            cleaned = cleaned[idx + len("</think>"):].strip()

    # Strip markdown code fences
    if cleaned.startswith("```"):
        lines = cleaned.split("\n")
        lines = [l for l in lines if not l.strip().startswith("```")]
        cleaned = "\n".join(lines).strip()

    # Try JSON parse
    try:
        data = json.loads(cleaned)
        if isinstance(data, dict):
            return _dict_to_analysis(data)
    except (json.JSONDecodeError, ValueError):
        pass

    # Fallback: try to extract JSON from the text
    match = re.search(r"\{[^{}]*\}", cleaned, re.DOTALL)
    if match:
        try:
            data = json.loads(match.group())
            if isinstance(data, dict):
                return _dict_to_analysis(data)
        except (json.JSONDecodeError, ValueError):
            pass

    # Last resort: return empty analysis
    return CompanyAnalysis()


def _dict_to_analysis(data: dict) -> CompanyAnalysis:
    """Convert a parsed dict to CompanyAnalysis with safe defaults."""
    fit = data.get("fit_score", 0.0)
    try:
        fit = float(fit)
        fit = max(0.0, min(1.0, fit))
    except (TypeError, ValueError):
        fit = 0.0

    weak = data.get("weak_signals")
    if isinstance(weak, list):
        weak = [str(s) for s in weak if s]
    else:
        weak = []

    return CompanyAnalysis(
        summary_activity=str(data.get("summary_activity", ""))[:1000],
        summary_tech_stack=str(data.get("summary_tech_stack", ""))[:1000],
        summary_culture=str(data.get("summary_culture", ""))[:1000],
        best_positioning_angle=str(data.get("best_positioning_angle", ""))[:1000],
        fit_score=fit,
        fit_reasoning=str(data.get("fit_reasoning", ""))[:500],
        weak_signals=weak,
    )


# ------------------------------------------------------------------
# Main entry point
# ------------------------------------------------------------------

def analyze_company(
    company: dict,
    openings: list[dict],
    *,
    evidence: dict | None = None,
    generate_fn=None,
    model: str = "qwen3:8b",
    target_profile: object | None = None,
) -> CompanyAnalysis:
    """Run LLM analysis on a company.

    Args:
        company: Company record as dict (from companies table row).
        openings: List of opening dicts for this company.
        evidence: Optional company_intelligence record as dict.
        generate_fn: Callable(prompt, model=...) -> str.
            Defaults to ``ollama_client.generate``.
        model: Ollama model name.
        target_profile: Active TargetProfile for the user.  When provided the
            LLM prompt includes the user's actual roles/locations instead of a
            hardcoded persona.  Pass the TargetProfile instance from the active
            session; None falls back to a generic neutral description.

    Returns:
        CompanyAnalysis with structured LLM assessment.
    """
    if generate_fn is None:
        from app.llm.ollama_client import generate
        generate_fn = generate

    context = _build_company_context(company, openings, evidence)
    prompt = _build_analysis_prompt(context, target_profile=target_profile)
    response = generate_fn(prompt, model=model)
    return _parse_analysis_response(response)
