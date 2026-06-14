"""Deterministic relevance scoring for raw job opening data.

Returns a (score, reasons, rejections) triple where:
  score      -- float in [0.0, 1.0]
  reasons    -- list of human-readable strings explaining positive signals
  rejections -- list of human-readable strings explaining negative signals

Profile-driven mode
-------------------
Pass ``target_locations`` and/or ``target_roles`` to enable profile-driven
scoring.  Without these parameters the scorer operates in generic mode:
positive signals may fire for any role that matches well-known categories,
but no role category is rejected by default.

Commercial callers should always pass the active TargetProfile fields so that
scoring reflects the user's actual search preferences.
"""

from __future__ import annotations

import re

from app.scoring.normalizer import infer_remote_type


# ---------------------------------------------------------------------------
# Static keyword patterns — broad generic signals, no role-type rejections
# ---------------------------------------------------------------------------

# Positive signals for well-known role categories.  These add score in generic
# mode (no target_roles); they do NOT reject any role category by default.
# Profile-driven callers use _build_role_patterns(target_roles) instead.
_POSITIVE_TITLE_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b(python)\b", re.IGNORECASE), "Python developer"),
    (re.compile(r"\b(data\s+engineer|data engineer)\b", re.IGNORECASE), "Data Engineer"),
    (re.compile(r"\b(data\s+scientist|data scientist)\b", re.IGNORECASE), "Data Scientist"),
    (re.compile(r"\b(machine\s+learning|ML\s+engineer)\b", re.IGNORECASE), "ML Engineer"),
    (re.compile(r"\b(backend|back[- ]end)\b", re.IGNORECASE), "Backend"),
    (re.compile(r"\b(fullstack|full[- ]stack)\b", re.IGNORECASE), "Full-stack"),
    (re.compile(r"\b(devops|platform\s+engineer|SRE)\b", re.IGNORECASE), "DevOps/Platform"),
    (re.compile(r"\b(software\s+engineer|développeur|developpeur)\b", re.IGNORECASE), "Software Engineer"),
    (re.compile(r"\b(architect[e]?)\b", re.IGNORECASE), "Architect"),
]

# No static negative patterns: when no TargetProfile is provided the scorer
# must not reject any role category (Sales, HR, Marketing, etc.) by default.
# Rejection only happens when target_roles is provided and a profile-level
# exclusion list is configured by the caller.

# Positive location patterns — no hardcoded city; only transport/remote signals.
_POSITIVE_LOCATION_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b(full[- ]?remote|remote\s+ok|100\s*%\s*remote|télétravail\s+complet)\b", re.IGNORECASE), "Full remote"),
]

_NEGATIVE_LOCATION_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b(non[- ]?remote|présentiel\s+obligatoire|no\s+remote)\b", re.IGNORECASE), "No remote"),
]

# Toulouse metropolitan area — used when "toulouse" appears in target_locations.
_TOULOUSE_AREA_ALIASES: frozenset[str] = frozenset({
    "toulouse", "labège", "labege", "balma", "blagnac", "colomiers",
    "ramonville", "tournefeuille", "cugnaux", "basso cambo", "castanet",
    "saint-orens", "aucamville", "fenouillet", "l'union", "launaguet",
    "muret", "portet", "haute-garonne", "occitanie",
})

# Score weights
_WEIGHT_POSITIVE_TITLE = 0.35
_WEIGHT_POSITIVE_LOCATION = 0.20
_WEIGHT_NO_REJECTION = 0.45  # awarded when no rejection signal fires

# Maximum additive bonus from GitHub skill overlap
_MAX_SKILL_OVERLAP_BONUS = 0.15


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _build_target_area_pattern(target_locations: tuple[str, ...]) -> re.Pattern[str] | None:
    """Build a location-match pattern from the user's target locations.

    When "toulouse" is in target_locations the pattern is automatically
    expanded to cover the full Toulouse metropolitan area.
    """
    if not target_locations:
        return None
    expanded: set[str] = set()
    for loc in target_locations:
        lower = loc.strip().lower()
        expanded.add(lower)
        if lower in ("toulouse", "haute-garonne", "occitanie"):
            expanded.update(_TOULOUSE_AREA_ALIASES)
    if not expanded:
        return None
    parts = sorted(expanded, key=len, reverse=True)
    escaped = [re.escape(p) for p in parts]
    return re.compile(r"\b(" + "|".join(escaped) + r")\b", re.IGNORECASE)


def _build_role_patterns(target_roles: tuple[str, ...]) -> list[tuple[re.Pattern[str], str]]:
    """Build word-boundary title patterns from target_roles strings."""
    patterns = []
    for role in target_roles:
        role_stripped = role.strip()
        if not role_stripped:
            continue
        escaped = re.escape(role_stripped)
        pat = re.compile(r"\b" + escaped + r"\b", re.IGNORECASE)
        patterns.append((pat, role_stripped))
    return patterns


def _skill_overlap_score(combined_text: str, user_skills: list[dict]) -> float:
    """Return an additive overlap bonus in [0.0, 0.15].

    Checks which of the user's GitHub skills appear by name (word-boundary
    match) in *combined_text* (title + location).  The bonus is proportional
    to the confidence (score) of matched skills relative to the total score
    across all known skills, capped at _MAX_SKILL_OVERLAP_BONUS.

    Returns 0.0 when *user_skills* is empty (graceful degradation — no error).
    """
    if not user_skills:
        return 0.0
    total_score = sum(s.get("score", 0.0) for s in user_skills)
    if total_score == 0.0:
        return 0.0
    text_lower = combined_text.lower()
    matched_score = 0.0
    for s in user_skills:
        skill_name = s.get("skill", "").lower()
        if not skill_name:
            continue
        if re.search(r"\b" + re.escape(skill_name) + r"\b", text_lower):
            matched_score += s.get("score", 0.0)
    return min(matched_score / total_score * _MAX_SKILL_OVERLAP_BONUS, _MAX_SKILL_OVERLAP_BONUS)


# ---------------------------------------------------------------------------
# Main scoring function
# ---------------------------------------------------------------------------

def score_job_opening(
    raw_title: str,
    raw_location: str | None,
    user_skills: list[dict] | None = None,
    target_locations: tuple[str, ...] | None = None,
    target_roles: tuple[str, ...] | None = None,
    profile=None,
) -> tuple[float, list[str], list[str]]:
    """Return (relevance_score, reasons, rejections) for a job opening.

    All inputs are treated as read-only text; no DB access.

    Parameters
    ----------
    raw_title, raw_location:
        Raw text from the crawled job listing.
    user_skills:
        Optional list of dicts with at least ``skill`` (str) and ``score``
        (float) keys from ``app.github_skills.persistence.get_github_skills()``.
        Adds a skill-overlap bonus of up to +0.15.  Passing ``None`` or ``[]``
        is a no-op (graceful degradation).
    target_locations:
        Locations from the active TargetProfile (e.g. ``("toulouse",)``).
        When provided:
          - adds a positive signal when the job location matches.
          - rejects onsite/hybrid jobs outside the target area.
        When None: no location-based positive or rejection (generic mode).
    target_roles:
        Target role strings from the active TargetProfile.
        When provided: only these roles produce positive title signals.
        When None: broad static patterns fire as positive signals; no role
        category is rejected (generic mode, no profile assumptions).
    """
    reasons: list[str] = []
    rejections: list[str] = []

    location_text = raw_location or ""
    combined = f"{raw_title} {location_text}"
    profile_target_pattern = None

    if profile is not None:
        from app.profile.target_profile import location_area_regex

        target_locations = profile.target_locations
        target_roles = profile.target_roles
        profile_target_pattern = location_area_regex(profile)

    # --- title signals --------------------------------------------------------
    title_hits: list[str] = []

    if profile is not None:
        title_lower = raw_title.lower()
        for excluded in profile.excluded_roles:
            if excluded and excluded in title_lower:
                rejections.append(f"Excluded role match: {excluded}")

    if target_roles is not None:
        # Profile-driven: match only the user's target roles.
        for pat, label in _build_role_patterns(target_roles):
            if pat.search(raw_title):
                title_hits.append(label)
    else:
        # Generic mode: apply broad positive patterns; no role-category rejections.
        for pattern, label in _POSITIVE_TITLE_PATTERNS:
            if pattern.search(raw_title):
                title_hits.append(label)

    reasons.extend(title_hits)

    # --- positive location signals --------------------------------------------
    location_hits: list[str] = []
    for pattern, label in _POSITIVE_LOCATION_PATTERNS:
        if pattern.search(combined):
            location_hits.append(label)

    if target_locations:
        target_area_pattern = profile_target_pattern or _build_target_area_pattern(target_locations)
        if target_area_pattern and target_area_pattern.search(combined):
            location_hits.append("Target location match")

    reasons.extend(location_hits)

    # --- negative location signals --------------------------------------------
    for pattern, label in _NEGATIVE_LOCATION_PATTERNS:
        if pattern.search(combined):
            rejections.append(label)

    # --- location relevance: onsite/hybrid must match target area ------------
    remote_type = infer_remote_type(raw_title, location_text)
    if profile is not None and remote_type == "full" and profile.remote_policy == "no_remote":
        rejections.append("Full remote excluded by target profile")
    if remote_type != "full" and location_text:
        if target_locations:
            target_area_pattern = profile_target_pattern or _build_target_area_pattern(target_locations)
            if target_area_pattern and not target_area_pattern.search(location_text):
                if profile is not None and profile.is_compat_default and "toulouse" in profile.target_locations:
                    rejections.append("Onsite/hybrid outside Toulouse area")
                else:
                    rejections.append("Onsite/hybrid outside target area")
        # When target_locations is None: no location rejection (generic behavior).

    # --- score calculation -----------------------------------------------
    if rejections:
        # Any rejection hard-caps at low score
        score = 0.05 * len(title_hits)  # tiny residual for partial credit
        score = min(score, 0.25)
    else:
        title_score = _WEIGHT_POSITIVE_TITLE if title_hits else 0.0
        location_score = _WEIGHT_POSITIVE_LOCATION if location_hits else 0.0
        base_score = _WEIGHT_NO_REJECTION + title_score + location_score
        # Clamp to [0, 1]
        score = min(max(base_score, 0.0), 1.0)

        # --- optional GitHub skill overlap bonus --------------------------
        if user_skills:
            overlap = _skill_overlap_score(combined, user_skills)
            if overlap > 0.0:
                matched_skills = [
                    s["skill"]
                    for s in user_skills
                    if s.get("skill")
                    and re.search(
                        r"\b" + re.escape(s["skill"].lower()) + r"\b",
                        combined.lower(),
                    )
                ]
                reasons.append(
                    f"GitHub skill overlap ({len(matched_skills)} skill(s) matched)"
                )
                score = min(score + overlap, 1.0)

    return round(score, 4), reasons, rejections
