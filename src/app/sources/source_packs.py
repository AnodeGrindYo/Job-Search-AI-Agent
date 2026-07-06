"""Profile-driven source pack selection (INIT-0129).

A source pack groups source seeds by geography, language, industry and role
family. Pack selection is driven by TargetProfile so each user only activates
sources relevant to their actual job search.

The existing seed.py entries are not deleted — they are classified into packs
here. Packs with no match for a profile are simply not activated.

Usage::

    from app.sources.source_packs import select_packs_for_profile, SelectedPack
    from app.profile.target_profile import normalize_profile

    profile = normalize_profile(raw_dict)
    selected = select_packs_for_profile(profile)
    for s in selected:
        print(s.pack.pack_id, "->", s.reason)
        # activate s.pack.source_names in the source registry
"""

from __future__ import annotations

from dataclasses import dataclass, field


# ---------------------------------------------------------------------------
# SourcePackMetadata
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class SourcePackMetadata:
    """Describes a curated group of sources with shared targeting constraints.

    Attributes:
        pack_id:          Stable machine-readable identifier.
        name:             Human-readable display name.
        countries:        ISO 3166-1 alpha-2 country codes this pack targets.
                          Empty means country-neutral (e.g. global remote).
        languages:        ISO 639-1 language codes for content in this pack.
        industries:       Industry/sector keywords relevant to this pack.
        roles:            Role family keywords this pack covers.
        remote_policies:  Remote policies for which this pack is useful.
                          Empty means suitable for all policies.
        source_names:     Source names as they appear in seed.py.
        priority:         Lower = higher priority when selecting packs.
        notes:            Free-text description for explainability.
    """
    pack_id: str
    name: str
    countries: tuple[str, ...] = ()
    languages: tuple[str, ...] = ()
    industries: tuple[str, ...] = ()
    roles: tuple[str, ...] = ()
    remote_policies: tuple[str, ...] = ()
    source_names: tuple[str, ...] = ()
    priority: int = 50
    notes: str = ""


# ---------------------------------------------------------------------------
# Pack definitions
# ---------------------------------------------------------------------------

# France – general (any role, any city)
PACK_FR_GENERAL = SourcePackMetadata(
    pack_id="fr_general",
    name="France – General Job Boards",
    countries=("fr",),
    languages=("fr",),
    industries=(),
    roles=(),
    remote_policies=("no_remote", "hybrid", "remote_ok", "remote_preferred", "any"),
    source_names=(
        "France Travail",
        "APEC",
        "HelloWork",
        "Cadremploi",
        "LesJeudis",
        "Jobijoba",
        "Free-Work",
        "Talent.io",
        "ChooseYourBoss",
        "Indeed France",
        "Glassdoor France",
        "Monster France",
        "Talent.com France",
        "SimplyHired France",
        "Jooble France",
    ),
    priority=10,
    notes="Core French market boards covering all roles and locations.",
)

# France – tech/software specialist boards
PACK_FR_TECH = SourcePackMetadata(
    pack_id="fr_tech",
    name="France – Tech & Software Specialist",
    countries=("fr",),
    languages=("fr", "en"),
    industries=("tech", "software", "data", "ai", "cloud", "devops"),
    roles=(
        "developer", "engineer", "data", "devops", "backend", "fullstack",
        "architecte", "développeur",
    ),
    remote_policies=(),
    source_names=(
        "Welcome to the Jungle",
        "AIJobs.tech",
        "LinkedIn France",
    ),
    priority=20,
    notes="French tech-specialist boards, best for developer/data roles.",
)

# Toulouse local ecosystem
PACK_TOULOUSE_LOCAL = SourcePackMetadata(
    pack_id="toulouse_local",
    name="Toulouse – Local Tech Ecosystem",
    countries=("fr",),
    languages=("fr",),
    industries=("tech", "software", "aerospace", "defense"),
    roles=("developer", "engineer", "architect", "data"),
    remote_policies=("no_remote", "hybrid", "any"),
    source_names=(
        "French Tech Toulouse",
        "Airbus Careers",
        "Thales Careers",
        "Continental Careers",
        "CGI France",
        "Capgemini France",
        "Sopra Steria",
        "Atos/Eviden",
        "Alten",
    ),
    priority=30,
    notes="Toulouse-area employers and local French Tech ecosystem. Legacy compat pack.",
)

# Global AI / Data / ML boards (worldwide, English-first)
PACK_AI_DATA_GLOBAL = SourcePackMetadata(
    pack_id="ai_data_global",
    name="Global – AI / Data / ML Boards",
    countries=(),
    languages=("en",),
    industries=("ai", "data", "ml", "llm", "nlp"),
    roles=(
        "data engineer", "data scientist", "ml engineer", "machine learning",
        "ai engineer", "nlp", "llm",
    ),
    remote_policies=(),
    source_names=(
        "AIJobs.com",
        "AIJobs.net",
        "AI-Jobs.net",
        "Hugging Face Jobs",
        "ML Jobs List",
        "DataJobs.com",
    ),
    priority=15,
    notes="Global boards for AI/ML/Data roles. English-first.",
)

# Remote-first boards (worldwide, any role)
PACK_REMOTE_GLOBAL = SourcePackMetadata(
    pack_id="remote_global",
    name="Global – Remote-First Boards",
    countries=(),
    languages=("en",),
    industries=(),
    roles=(),
    remote_policies=("remote_ok", "remote_preferred", "remote_only"),
    source_names=(
        "We Work Remotely",
        "Remote Rocketship",
        "Jobgether",
        "EuroRemote",
    ),
    priority=25,
    notes="Remote-first boards suitable for any role that allows full remote.",
)

# Global ATS / company career portals
PACK_GLOBAL_ATS = SourcePackMetadata(
    pack_id="global_ats",
    name="Global – ATS & Company Career Portals",
    countries=(),
    languages=(),
    industries=(),
    roles=(),
    remote_policies=(),
    source_names=(
        "Greenhouse",
        "Lever",
        "Workable",
        "SmartRecruiters",
        "Ashby",
    ),
    priority=40,
    notes="Direct ATS portals used by companies worldwide. Sector-neutral.",
)


# Ordered registry — priority determines selection order
ALL_PACKS: tuple[SourcePackMetadata, ...] = (
    PACK_FR_GENERAL,
    PACK_FR_TECH,
    PACK_AI_DATA_GLOBAL,
    PACK_REMOTE_GLOBAL,
    PACK_TOULOUSE_LOCAL,
    PACK_GLOBAL_ATS,
)


# ---------------------------------------------------------------------------
# Pack selection
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class SelectedPack:
    """A pack chosen for a profile, with an explanation."""
    pack: SourcePackMetadata
    reason: str
    score: float  # 0.0–1.0, higher = more relevant


def select_packs_for_profile(
    profile: "TargetProfile",
    *,
    min_score: float = 0.1,
) -> list[SelectedPack]:
    """Return packs relevant to *profile*, sorted by score descending.

    Each pack is scored by how well its targeting constraints overlap with
    the profile. Packs below *min_score* are excluded.
    """
    results: list[SelectedPack] = []

    for pack in ALL_PACKS:
        score, reason = _score_pack(pack, profile)
        if score >= min_score:
            results.append(SelectedPack(pack=pack, reason=reason, score=score))

    results.sort(key=lambda s: (-s.score, s.pack.priority))
    return results


def _score_pack(
    pack: SourcePackMetadata,
    profile: "TargetProfile",
) -> tuple[float, str]:
    """Return (score, reason) for a single pack against a profile."""
    reasons: list[str] = []
    score = 0.0

    if pack.pack_id == "toulouse_local" and not _profile_targets_toulouse_area(profile):
        return 0.0, "local Toulouse pack requires explicit Toulouse-area profile geography"

    # Country match
    if pack.countries:
        profile_countries = set(profile.target_countries)
        pack_countries = set(pack.countries)

        if not profile_countries:
            # Pack requires a specific country but profile has none configured.
            # Country-specific packs are noise for a no-country profile.
            return 0.0, "pack requires country but profile has none configured"

        if profile_countries & pack_countries:
            matched = profile_countries & pack_countries
            reasons.append(f"country match ({', '.join(sorted(matched))})")
            score += 0.4
        else:
            # Profile has countries but none match this pack
            return 0.0, "country mismatch"
    else:
        # Pack is country-neutral → potentially relevant
        score += 0.1
        reasons.append("country-neutral pack")

    # Role match
    has_role_match = False
    if pack.roles and profile.target_roles:
        profile_roles_lower = {r.lower() for r in profile.target_roles}
        matched_roles = [
            r for r in pack.roles
            if any(r in pr or pr in r for pr in profile_roles_lower)
        ]
        if matched_roles:
            has_role_match = True
            score += 0.25
            reasons.append(f"role overlap ({', '.join(matched_roles[:3])})")

    # Industry match
    has_industry_match = False
    if pack.industries and profile.target_industries:
        profile_ind_lower = {i.lower() for i in profile.target_industries}
        pack_ind_lower = set(pack.industries)
        matched_ind = profile_ind_lower & pack_ind_lower
        if matched_ind:
            has_industry_match = True
            score += 0.2
            reasons.append(f"industry overlap ({', '.join(sorted(matched_ind)[:3])})")

    # Specialized packs (those with explicit role constraints) require at least
    # one content match to be useful. Skip remote/policy bonus for no-match packs.
    pack_is_specialized = bool(pack.roles) or bool(pack.industries)
    has_content_match = has_role_match or has_industry_match
    if pack_is_specialized and not has_content_match:
        # Return only the country base score — not enough to activate
        return round(min(score, 1.0), 3), "; ".join(reasons) or "no content match"

    # Remote policy match (only after content validation)
    if pack.remote_policies:
        if profile.remote_policy in pack.remote_policies or "any" in pack.remote_policies:
            score += 0.15
            reasons.append(f"remote policy match ({profile.remote_policy})")

    # Remote-only profile: boost remote packs
    if profile.remote_policy in ("remote_only", "remote_preferred") and not pack.countries:
        score += 0.2
        reasons.append("remote profile favors country-neutral packs")

    reason_str = "; ".join(reasons) if reasons else "generic relevance"
    return round(min(score, 1.0), 3), reason_str


def _profile_targets_toulouse_area(profile: "TargetProfile") -> bool:
    markers = {
        "toulouse",
        "occitanie",
        "haute-garonne",
        "haute garonne",
        "31",
        "blagnac",
        "colomiers",
        "balma",
        "labège",
        "labege",
    }
    values = (
        tuple(profile.target_locations)
        + tuple(profile.location_area_patterns)
        + tuple(profile.target_countries)
    )
    return any(any(marker in str(value).lower() for marker in markers) for value in values)


# ---------------------------------------------------------------------------
# Profile-driven query generation
# ---------------------------------------------------------------------------

def build_queries_from_target_profile(
    profile: "TargetProfile",
    *,
    max_queries: int = 30,
) -> list[tuple[str, str]]:
    """Generate (query, reason) pairs for source discovery from a TargetProfile.

    Replaces hardcoded role/city query strings with profile-driven ones.
    Returns a list of (query_string, explanation) tuples so callers can
    log why each query was generated.

    Uses only explicit profile roles, skills, industries and geography. It must
    never invent a developer/tech/Toulouse persona when profile data is sparse.
    """
    queries: list[tuple[str, str]] = []

    roles = list(profile.target_roles[:4])
    cities = list(profile.target_locations[:3])
    countries = list(profile.target_countries[:2])
    skills = list(profile.required_skills[:4])
    industries = list(profile.target_industries[:2])
    is_remote = profile.remote_policy in ("remote_ok", "remote_preferred", "remote_only")
    is_fr = "fr" in countries

    # Role + geography queries. If the user has not supplied a role, keep the
    # query generic rather than inventing a developer/software title.
    if roles:
        for role in roles[:3]:
            if cities:
                for city in cities[:2]:
                    if is_fr:
                        queries.append((
                            f"offres emploi {role} {city}",
                            f"role={role} city={city} lang=fr",
                        ))
                        queries.append((
                            f"{role} {city} job board recrutement",
                            f"role={role} city={city} board=fr",
                        ))
                    else:
                        queries.append((
                            f"{role} jobs {city}",
                            f"role={role} city={city}",
                        ))
                        queries.append((
                            f"{role} {city} job board",
                            f"role={role} city={city} board",
                        ))
            else:
                # No city → use country or go global
                if countries:
                    country_label = countries[0].upper()
                    queries.append((
                        f"{role} jobs {country_label}",
                        f"role={role} country={country_label}",
                    ))
                else:
                    queries.append((
                        f"{role} job board",
                        f"role={role} global",
                    ))

            if is_remote:
                queries.append((
                    f"remote {role} jobs",
                    f"role={role} remote=true",
                ))
                queries.append((
                    f"full remote {role} job board",
                    f"role={role} remote=full",
                ))
    else:
        for city in cities[:2]:
            if is_fr:
                queries.append((f"offres emploi {city}", f"city={city} lang=fr"))
                queries.append((f"site recrutement {city}", f"city={city} board=fr"))
            else:
                queries.append((f"jobs {city}", f"city={city}"))
                queries.append((f"job board {city}", f"city={city} board"))
        for country in countries[:2]:
            country_label = country.upper()
            queries.append((f"jobs {country_label}", f"country={country_label}"))
            queries.append((f"job boards {country_label}", f"country={country_label} board"))
        if is_remote:
            queries.append(("remote jobs", "remote=true"))
            queries.append(("full remote job boards", "remote=full"))

    # Skill + ATS queries
    for skill in skills[:3]:
        queries.append((
            f"{skill} careers greenhouse OR lever OR ashby",
            f"skill={skill} ats=all",
        ))
        if is_fr:
            queries.append((
                f"{skill} emploi France recrutement",
                f"skill={skill} country=fr",
            ))

    # Industry queries
    for industry in industries[:2]:
        queries.append((
            f"{industry} job board",
            f"industry={industry}",
        ))
        if cities:
            queries.append((
                f"{industry} jobs {cities[0]}",
                f"industry={industry} city={cities[0]}",
            ))

    # Generic fallback if too few queries
    if len(queries) < 5:
        queries += [
            ("general job boards list", "generic fallback"),
            ("remote job boards", "generic fallback remote"),
            ("top job aggregators worldwide", "generic fallback global"),
        ]

    # Deduplicate and truncate
    seen: set[str] = set()
    result: list[tuple[str, str]] = []
    for q, r in queries:
        key = q.lower().strip()
        if key not in seen:
            seen.add(key)
            result.append((q, r))
        if len(result) >= max_queries:
            break

    return result
