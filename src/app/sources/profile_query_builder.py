"""Profile-driven search query construction for source discovery."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
import json
from typing import Any


GENERIC_DISCOVERY_QUERIES: tuple[str, ...] = (
    "awesome job boards list",
    "awesome remote job resources",
    "hiring without whiteboards company list",
    "top remote job sites list",
    "remote dev jobs aggregator",
    "remote programming jobs",
    "digital nomad jobs",
)


@dataclass(frozen=True, slots=True)
class ProfileDiscoveryInput:
    """Normalized profile signals used to build discovery queries."""

    job_titles: tuple[str, ...] = ()
    skills: tuple[str, ...] = ()
    cities: tuple[str, ...] = ()
    country: str | None = None
    remote_ok: bool = False
    sectors: tuple[str, ...] = field(default_factory=tuple)


def _get_value(source: object | Mapping[str, Any] | None, key: str) -> Any:
    if source is None:
        return None
    if isinstance(source, Mapping):
        return source.get(key)
    return getattr(source, key, None)


def _as_strings(value: Any) -> tuple[str, ...]:
    if value is None:
        return ()
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return ()
        if text.startswith("["):
            try:
                parsed = json.loads(text)
            except (TypeError, ValueError, json.JSONDecodeError):
                parsed = None
            if isinstance(parsed, list):
                return _as_strings(parsed)
        return (text,)
    if isinstance(value, (list, tuple, set)):
        items: list[str] = []
        for item in value:
            if isinstance(item, Mapping):
                for key in ("title", "role", "name", "skill", "sector"):
                    nested = item.get(key)
                    if nested:
                        items.extend(_as_strings(nested))
                        break
            else:
                items.extend(_as_strings(item))
        return tuple(items)
    return (str(value).strip(),) if str(value).strip() else ()


def _dedupe(items: tuple[str, ...], *, limit: int | None = None) -> tuple[str, ...]:
    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        normalized = " ".join(item.split()).strip()
        key = normalized.casefold()
        if not normalized or key in seen:
            continue
        seen.add(key)
        result.append(normalized)
        if limit is not None and len(result) >= limit:
            break
    return tuple(result)


def _remote_ok_from_level(value: Any) -> bool:
    level = str(value or "").strip().casefold()
    return level in {"any", "partial", "full", "worldwide", "remote", "true", "1", "yes"}


def normalize_profile_discovery_input(
    user_profile: object | Mapping[str, Any] | None = None,
    cv_profile: object | Mapping[str, Any] | None = None,
) -> ProfileDiscoveryInput:
    """Normalize DB profile records or dicts into discovery signals."""

    user_skills = (
        _as_strings(_get_value(user_profile, "skills_required"))
        + _as_strings(_get_value(user_profile, "skills_nice_to_have"))
    )
    cv_skills = _as_strings(_get_value(cv_profile, "core_skills"))
    titles = _as_strings(_get_value(cv_profile, "target_roles"))
    if not titles:
        titles = _as_strings(_get_value(user_profile, "job_titles"))

    cities = (
        _as_strings(_get_value(user_profile, "city"))
        + _as_strings(_get_value(user_profile, "onsite_zones"))
    )
    country = _get_value(user_profile, "country")
    remote_ok = bool(_get_value(user_profile, "remote_ok"))
    if not remote_ok:
        remote_ok = _remote_ok_from_level(_get_value(user_profile, "remote_level"))

    sectors = (
        _as_strings(_get_value(user_profile, "target_sectors"))
        + _as_strings(_get_value(user_profile, "preferred_sectors"))
    )

    return ProfileDiscoveryInput(
        job_titles=_dedupe(titles, limit=5),
        skills=_dedupe(user_skills + cv_skills, limit=8),
        cities=_dedupe(cities, limit=3),
        country=str(country).strip() if country else None,
        remote_ok=remote_ok,
        sectors=_dedupe(sectors, limit=5),
    )


def _looks_france(profile: ProfileDiscoveryInput) -> bool:
    country = (profile.country or "").casefold()
    if country in {"fr", "france"}:
        return True
    return any(city.casefold() in {"toulouse", "paris", "lyon", "bordeaux", "nantes", "lille"} for city in profile.cities)


def build_profile_discovery_queries(
    user_profile: object | Mapping[str, Any] | None = None,
    cv_profile: object | Mapping[str, Any] | None = None,
    *,
    max_queries: int = 30,
) -> list[str]:
    """Build DuckDuckGo-compatible source discovery queries from profile data."""

    profile = normalize_profile_discovery_input(user_profile, cv_profile)
    has_signal = any((
        profile.job_titles,
        profile.skills,
        profile.cities,
        profile.country,
        profile.remote_ok,
        profile.sectors,
    ))
    if not has_signal:
        return list(GENERIC_DISCOVERY_QUERIES[:max_queries])

    titles = profile.job_titles or ("software developer", "developer")
    cities = profile.cities
    queries: list[str] = []
    is_france = _looks_france(profile)

    for title in titles[:3]:
        if cities:
            for city in cities[:2]:
                queries.append(f"offres emploi {title} {city} site:indeed.fr OR site:apec.fr OR site:hellowork.com")
                queries.append(f"{title} {city} job board")
                if is_france:
                    queries.append(f"offres CDI {title} {city}")
        else:
            queries.append(f"{title} job board")
            queries.append(f"{title} careers job board")

        if profile.remote_ok:
            queries.append(f"remote {title} job board")
            queries.append(f"full remote {title} developer jobs")

    for skill in profile.skills[:6]:
        queries.append(f"{skill} developer jobs board")
        if is_france:
            if cities:
                queries.append(f"developpeur {skill} offre emploi {cities[0]}")
            queries.append(f"{skill} emploi tech France")

    ats_targets = profile.sectors or profile.skills[:3] or titles[:3]
    for target in ats_targets[:4]:
        queries.append(f"{target} careers greenhouse")
        queries.append(f"{target} careers lever.co")
        queries.append(f"{target} careers ashby")

    if is_france:
        queries.append("job board developpeur France")
        queries.append("recrutement tech Occitanie")

    return list(_dedupe(tuple(queries), limit=max_queries))
