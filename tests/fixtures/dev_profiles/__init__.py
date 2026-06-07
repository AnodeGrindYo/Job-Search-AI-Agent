"""Dev/test-only profile fixture loader (INIT-0154-F).

DEV / TEST ONLY. Loads the fake, multi-profession profile dataset described
in ``dev_test_profiles.json`` (see ``dev_test_credentials.md`` for the
human-readable credentials index — every credential in there is fake and
clearly marked as such).

This module lives under ``tests/fixtures`` on purpose: it must never be
imported from production (``src/app``) code paths. It exists so unittest
suites and manual QA can exercise the application-materials engine — and any
other product surface — against a horizontal set of professions instead of a
single hardcoded persona.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

_FIXTURE_PATH = Path(__file__).parent / "dev_test_profiles.json"

# Populated lazily on first access and cached — the fixture file is small and
# static, no need to re-read/re-parse it on every call.
_CACHE: dict[str, Any] | None = None


class UnknownDevTestProfileError(KeyError):
    """Raised by :func:`get_dev_test_profile` for an unknown ``profile_id``."""


def _load_raw() -> dict[str, Any]:
    global _CACHE
    if _CACHE is None:
        with _FIXTURE_PATH.open("r", encoding="utf-8") as handle:
            _CACHE = json.load(handle)
    return _CACHE


def load_dev_test_profiles() -> list[dict[str, Any]]:
    """Return a deep copy of every dev/test profile fixture.

    Returns the profiles in the order they are declared in the fixture file
    (a stable, horizontal-by-design ordering — see ``dev_test_credentials.md``
    rule 4: the legacy tech/Toulouse demo fixture is listed last on purpose,
    not first).

    Callers get a deep copy so mutating the returned dicts in a test never
    leaks state into other tests via the module-level cache.
    """
    raw = _load_raw()
    return [copy.deepcopy(profile) for profile in raw.get("profiles", [])]


def get_dev_test_profile(profile_id: str) -> dict[str, Any]:
    """Return a deep copy of a single profile fixture by its ``profile_id``.

    Raises :class:`UnknownDevTestProfileError` for unknown ids — callers must
    always reference profiles explicitly by id (this is what keeps
    ``demo_tech_toulouse_profile`` an opt-in fixture rather than a hidden
    default: there is no "give me any profile" shortcut here).
    """
    for profile in load_dev_test_profiles():
        if profile.get("profile_id") == profile_id:
            return profile
    raise UnknownDevTestProfileError(f"unknown dev/test profile_id: {profile_id!r}")


def list_dev_test_profile_ids() -> tuple[str, ...]:
    """Return the ids of every dev/test profile fixture, in declaration order."""
    return tuple(profile.get("profile_id", "") for profile in load_dev_test_profiles())
