"""Deterministic relevance scoring for raw job opening data.

Returns a (score, reasons, rejections) triple where:
  score      -- float in [0.0, 1.0]
  reasons    -- list of human-readable strings explaining positive signals
  rejections -- list of human-readable strings explaining negative signals

When called without a TargetProfile the function falls back to
COMPATIBILITY_DEFAULT (Toulouse / AI / Data / DevOps hardcoded behaviour).
Pass an explicit TargetProfile to get profile-driven scoring for any user.
"""

from __future__ import annotations

import re

from app.scoring.normalizer import infer_remote_type


# ---------------------------------------------------------------------------
# Compat-only hardcoded patterns (INIT-0125 shim)
# Used ONLY when no TargetProfile is provided (i.e. COMPATIBILITY_DEFAULT path).
# These constants must not be referenced outside _score_compat().
# ---------------------------------------------------------------------------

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

_NEGATIVE_TITLE_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b(commercial|sales|account\s+manager)\b", re.IGNORECASE), "Sales role"),
    (re.compile(r"\b(comptable|finance|comptabilité|accounting)\b", re.IGNORECASE), "Finance role"),
    (re.compile(r"\b(RH|ressources\s+humaines|HR\b|recruteur)\b", re.IGNORECASE), "HR role"),
    (re.compile(r"\b(marketing|SEO|SEA|growth)\b", re.IGNORECASE), "Marketing role"),
    (re.compile(r"\b(designer|UX|UI\b|graphiste)\b", re.IGNORECASE), "Design role (non-dev)"),
    (re.compile(r"\b(chef\s+de\s+projet|project\s+manager|PO\b|product\s+owner)\b", re.IGNORECASE), "PM/PO role"),
    (re.compile(r"\b(support|helpdesk|technicien|hotline)\b", re.IGNORECASE), "Support/Helpdesk role"),
    (re.compile(r"\b(stagiaire|stage\b|alternant|alternance|apprenti)\b", re.IGNORECASE), "Internship/Apprenticeship"),
]

_POSITIVE_LOCATION_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\btoulouse\b", re.IGNORECASE), "Toulouse location"),
    (re.compile(r"\b(full[- ]?remote|remote\s+ok|100\s*%\s*remote|télétravail\s+complet)\b", re.IGNORECASE), "Full remote"),
]

_NEGATIVE_LOCATION_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b(non[- ]?remote|présentiel\s+obligatoire|no\s+remote)\b", re.IGNORECASE), "No remote"),
]

# Toulouse area geo gate — compat path only
_TOULOUSE_AREA_PATTERN = re.compile(
    r"\b(toulouse|labège|labege|balma|blagnac|colomiers|ramonville"
    r"|tournefeuille|cugnaux|basso\s*cambo|castanet|saint[- ]orens"
    r"|aucamville|fenouillet|l['’]union|launaguet|muret|portet"
    r"|haute[- ]garonne|occitanie|31\d{3})\b",
    re.IGNORECASE,
)

# Universal "no remote" signal shared by both paths
_NO_REMOTE_RE = re.compile(
    r"\b(non[- ]?remote|présentiel\s+obligatoire|no\s+remote)\b",
    re.IGNORECASE,
)

# Remote-positive signal (used by profile path to detect full-remote jobs)
_FULL_REMOTE_RE = re.compile(
    r"\b(full[- ]?remote|remote\s+ok|100\s*%\s*remote|télétravail\s+complet"
    r"|remote\b)",
    re.IGNORECASE,
)

# Score weights (shared defaults)
_WEIGHT_POSITIVE_TITLE = 0.35
_WEIGHT_POSITIVE_LOCATION = 0.20
_WEIGHT_NO_REJECTION = 0.45

# Maximum additive bonus from GitHub skill overlap
_MAX_SKILL_OVERLAP_BONUS = 0.15


# ---------------------------------------------------------------------------
# GitHub skill overlap (shared by both paths)
# ---------------------------------------------------------------------------

def _skill_overlap_score(combined_text: str, user_skills: list[dict]) -> float:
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


def _apply_skill_overlap(
    score: float,
    reasons: list[str],
    combined: str,
    user_skills: list[dict] | None,
) -> float:
    if not user_skills:
        return score
    overlap = _skill_overlap_score(combined, user_skills)
    if overlap > 0.0:
        matched = [
            s["skill"]
            for s in user_skills
            if s.get("skill")
            and re.search(r"\b" + re.escape(s["skill"].lower()) + r"\b", combined.lower())
        ]
        reasons.append(f"GitHub skill overlap ({len(matched)} skill(s) matched)")
        score = min(score + overlap, 1.0)
    return score


# ---------------------------------------------------------------------------
# Compat scoring path (COMPATIBILITY_DEFAULT — unchanged behaviour)
# ---------------------------------------------------------------------------

def _score_compat(
    raw_title: str,
    raw_location: str | None,
    user_skills: list[dict] | None,
) -> tuple[float, list[str], list[str]]:
    reasons: list[str] = []
    rejections: list[str] = []

    location_text = raw_location or ""
    combined = f"{raw_title} {location_text}"

    for pattern, label in _NEGATIVE_TITLE_PATTERNS:
        if pattern.search(raw_title):
            rejections.append(label)

    title_hits: list[str] = []
    for pattern, label in _POSITIVE_TITLE_PATTERNS:
        if pattern.search(raw_title):
            title_hits.append(label)
    reasons.extend(title_hits)

    location_hits: list[str] = []
    for pattern, label in _POSITIVE_LOCATION_PATTERNS:
        if pattern.search(combined):
            location_hits.append(label)
    reasons.extend(location_hits)

    for pattern, label in _NEGATIVE_LOCATION_PATTERNS:
        if pattern.search(combined):
            rejections.append(label)

    remote_type = infer_remote_type(raw_title, location_text)
    if remote_type != "full" and location_text:
        if not _TOULOUSE_AREA_PATTERN.search(location_text):
            rejections.append("Onsite/hybrid outside Toulouse area")

    if rejections:
        score = min(0.05 * len(title_hits), 0.25)
    else:
        title_score = _WEIGHT_POSITIVE_TITLE if title_hits else 0.0
        location_score = _WEIGHT_POSITIVE_LOCATION if location_hits else 0.0
        score = min(max(_WEIGHT_NO_REJECTION + title_score + location_score, 0.0), 1.0)
        score = _apply_skill_overlap(score, reasons, combined, user_skills)

    return round(score, 4), reasons, rejections


# ---------------------------------------------------------------------------
# Profile-driven scoring path
# ---------------------------------------------------------------------------

def _score_with_profile(
    raw_title: str,
    raw_location: str | None,
    user_skills: list[dict] | None,
    profile: "TargetProfile",
) -> tuple[float, list[str], list[str]]:
    from app.profile.target_profile import is_location_acceptable

    reasons: list[str] = []
    rejections: list[str] = []

    location_text = raw_location or ""
    combined = f"{raw_title} {location_text}"
    title_lower = raw_title.lower()

    # --- negative title: excluded roles -----------------------------------
    for role in profile.excluded_roles:
        if role and role in title_lower:
            rejections.append(f"Excluded role: {role}")
            break  # one exclusion is enough

    # --- positive title: target roles -------------------------------------
    title_hits: list[str] = []
    for role in profile.target_roles:
        if role and role in title_lower:
            title_hits.append(f"Role match: {role}")
            break  # report first match; scoring uses bool not count
    reasons.extend(title_hits)

    # --- universal "no remote" signal -------------------------------------
    if _NO_REMOTE_RE.search(combined):
        rejections.append("No remote")

    # --- positive location: full remote or target city --------------------
    location_hits: list[str] = []
    remote_type = infer_remote_type(raw_title, location_text)

    if remote_type == "full" or _FULL_REMOTE_RE.search(combined):
        location_hits.append("Full remote")
    elif profile.target_locations:
        loc_lower = location_text.lower()
        for city in profile.target_locations:
            if city and city in loc_lower:
                location_hits.append(f"Location match: {city}")
                break
    reasons.extend(location_hits)

    # --- geo gate: onsite/hybrid outside profile area ---------------------
    if not rejections or "No remote" not in rejections:
        acceptable, geo_reason = is_location_acceptable(
            location_text, remote_type, profile,
        )
        if not acceptable and geo_reason:
            rejections.append(geo_reason)

    # --- score calculation ------------------------------------------------
    weight_title = profile.weight_title_match if profile.weight_title_match is not None else _WEIGHT_POSITIVE_TITLE
    weight_loc = profile.weight_location_match if profile.weight_location_match is not None else _WEIGHT_POSITIVE_LOCATION

    if rejections:
        score = min(0.05 * len(title_hits), 0.25)
    else:
        title_score = weight_title if title_hits else 0.0
        location_score = weight_loc if location_hits else 0.0
        score = min(max(_WEIGHT_NO_REJECTION + title_score + location_score, 0.0), 1.0)
        score = _apply_skill_overlap(score, reasons, combined, user_skills)

    return round(score, 4), reasons, rejections


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def score_job_opening(
    raw_title: str,
    raw_location: str | None,
    user_skills: list[dict] | None = None,
    profile: "TargetProfile | None" = None,
) -> tuple[float, list[str], list[str]]:
    """Return (relevance_score, reasons, rejections) for a job opening.

    *profile* is an optional TargetProfile (INIT-0126). When None the
    function uses COMPATIBILITY_DEFAULT (Toulouse / AI / Data behaviour)
    so all existing callers are fully backward-compatible.

    *user_skills* is an optional list of dicts with ``skill`` and ``score``
    keys from ``app.github_skills.persistence.get_github_skills()``.
    """
    if profile is None or profile.is_compat_default:
        return _score_compat(raw_title, raw_location, user_skills)
    return _score_with_profile(raw_title, raw_location, user_skills, profile)
