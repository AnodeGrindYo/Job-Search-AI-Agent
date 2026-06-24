"""Local prompt registry for version comparison and admin review."""

from __future__ import annotations

import sqlite3
from typing import Any

from app.llm_observability.persistence import list_prompt_versions, upsert_prompt_version
from app.llm_observability.privacy import fingerprint_text


def register_prompt_version(
    connection: sqlite3.Connection,
    *,
    name: str,
    version: str,
    prompt_text: str | None = None,
    description: str | None = None,
    active: bool = True,
    metadata: dict[str, Any] | None = None,
) -> int:
    """Register prompt metadata without storing raw private prompt content."""
    safe_metadata = dict(metadata or {})
    if prompt_text:
        safe_metadata["prompt_fingerprint"] = fingerprint_text(prompt_text)
        safe_metadata["prompt_length"] = len(prompt_text)
    return upsert_prompt_version(
        connection,
        name=name,
        version=version,
        description=description,
        active=active,
        metadata=safe_metadata,
    )


def get_prompt_versions(connection: sqlite3.Connection) -> list[dict[str, Any]]:
    return list_prompt_versions(connection)
