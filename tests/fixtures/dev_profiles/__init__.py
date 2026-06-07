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

The legacy tech/Toulouse demo fixture (``demo_tech_toulouse_profile``) is
intentionally kept OUT of ``dev_test_profiles.json`` entirely — it lives in
its own ``legacy_demo_profiles.json`` file and is reachable only through
:func:`get_explicit_legacy_demo_profile`. It can never be returned by
:func:`load_dev_test_profiles`, :func:`get_dev_test_profile`, or
:func:`list_dev_test_profile_ids`.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

_FIXTURE_PATH = Path(__file__).parent / "dev_test_profiles.json"
_LEGACY_FIXTURE_PATH = Path(__file__).parent / "legacy_demo_profiles.json"

# Populated lazily on first access and cached — the fixture files are small
# and static, no need to re-read/re-parse them on every call.
_CACHE: dict[str, Any] | None = None
_LEGACY_CACHE: dict[str, Any] | None = None


class UnknownDevTestProfileError(KeyError):
    """Raised by :func:`get_dev_test_profile` for an unknown ``profile_id``."""


class UnknownLegacyDemoProfileError(KeyError):
    """Raised by :func:`get_explicit_legacy_demo_profile` for an unknown ``profile_id``."""


def _load_raw() -> dict[str, Any]:
    global _CACHE
    if _CACHE is None:
        with _FIXTURE_PATH.open("r", encoding="utf-8") as handle:
            _CACHE = json.load(handle)
    return _CACHE


def _load_legacy_raw() -> dict[str, Any]:
    global _LEGACY_CACHE
    if _LEGACY_CACHE is None:
        with _LEGACY_FIXTURE_PATH.open("r", encoding="utf-8") as handle:
            _LEGACY_CACHE = json.load(handle)
    return _LEGACY_CACHE


def load_dev_test_profiles() -> list[dict[str, Any]]:
    """Return a deep copy of every horizontal, non-tech dev/test profile fixture.

    Returns the profiles in the order they are declared in
    ``dev_test_profiles.json`` — a horizontal-by-design dataset that
    intentionally excludes the legacy tech/Toulouse demo fixture (see
    :func:`get_explicit_legacy_demo_profile`).

    Callers get a deep copy so mutating the returned dicts in a test never
    leaks state into other tests via the module-level cache.
    """
    raw = _load_raw()
    return [copy.deepcopy(profile) for profile in raw.get("profiles", [])]


def get_dev_test_profile(profile_id: str) -> dict[str, Any]:
    """Return a deep copy of a single profile fixture by its ``profile_id``.

    Raises :class:`UnknownDevTestProfileError` for unknown ids — callers must
    always reference profiles explicitly by id. This also means the legacy
    ``demo_tech_toulouse_profile`` is unreachable here: it is not part of this
    dataset at all (use :func:`get_explicit_legacy_demo_profile` instead).
    """
    for profile in load_dev_test_profiles():
        if profile.get("profile_id") == profile_id:
            return profile
    raise UnknownDevTestProfileError(f"unknown dev/test profile_id: {profile_id!r}")


def list_dev_test_profile_ids() -> tuple[str, ...]:
    """Return the ids of every dev/test profile fixture, in declaration order."""
    return tuple(profile.get("profile_id", "") for profile in load_dev_test_profiles())


def get_explicit_legacy_demo_profile(profile_id: str) -> dict[str, Any]:
    """Return a deep copy of a legacy/demo profile fixture by explicit id only.

    Loads from the dedicated ``legacy_demo_profiles.json`` file — entirely
    separate from ``dev_test_profiles.json`` — so the legacy tech/Toulouse
    vocabulary can never leak into the horizontal dataset or any default
    iteration path. There is no "give me any legacy profile" shortcut: callers
    must always name the ``profile_id`` explicitly (e.g.
    ``get_explicit_legacy_demo_profile("demo_tech_toulouse_profile")``).

    Raises :class:`UnknownLegacyDemoProfileError` for unknown ids.
    """
    raw = _load_legacy_raw()
    for profile in raw.get("profiles", []):
        if profile.get("profile_id") == profile_id:
            return copy.deepcopy(profile)
    raise UnknownLegacyDemoProfileError(f"unknown legacy/demo profile_id: {profile_id!r}")
