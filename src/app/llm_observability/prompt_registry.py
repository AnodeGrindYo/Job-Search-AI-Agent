"""Local prompt registry for version comparison and admin review."""

from __future__ import annotations

import sqlite3
from typing import Any

from app.llm_observability.persistence import list_prompt_versions, upsert_prompt_version
from app.llm_observability.privacy import fingerprint_text


def _builtin_prompt_specs() -> list[tuple[str, str, str, str, str]]:
    """Return source-controlled prompt templates used by the application."""
    from app.enrichment.careers_discovery import (  # noqa: PLC0415
        _DISCOVERY_PROMPT as careers_discovery_prompt,
        _SYSTEM_PROMPT as careers_system_prompt,
    )
    from app.followup.generator import _SYSTEM_PROMPT as followup_system_prompt  # noqa: PLC0415
    from app.parsers.llm_job_extractor import (  # noqa: PLC0415
        _CLASSIFY_PROMPT as job_classify_prompt,
        _EXTRACT_HUB_PROMPT as job_extract_hub_prompt,
        _EXTRACT_LISTING_PROMPT as job_extract_listing_prompt,
        _EXTRACT_SINGLE_PROMPT as job_extract_single_prompt,
    )
    from app.profile.cv_importer import CV_EXTRACTION_SYSTEM_PROMPT  # noqa: PLC0415
    from app.profile.diploma_researcher import _EXTRACT_PROMPT_TEMPLATE as diploma_extract_prompt  # noqa: PLC0415
    from app.profile.skills_dialogue import (  # noqa: PLC0415
        _PARSE_SYSTEM_PROMPT as skills_parse_system_prompt,
        _QUESTION_PROMPT_TEMPLATE as skills_question_prompt,
        _QUESTION_SYSTEM_PROMPT as skills_question_system_prompt,
        _SKILLS_PROMPT_TEMPLATE as skills_parse_prompt,
    )
    from app.sources.llm_classifier import _CLASSIFICATION_PROMPT as source_classifier_prompt  # noqa: PLC0415

    return [
        (
            "careers_discovery_system",
            "source",
            "System prompt for careers page discovery.",
            careers_system_prompt,
            "app.enrichment.careers_discovery._SYSTEM_PROMPT",
        ),
        (
            "careers_discovery",
            "source",
            "Prompt template for finding useful careers URLs.",
            careers_discovery_prompt,
            "app.enrichment.careers_discovery._DISCOVERY_PROMPT",
        ),
        (
            "followup_system",
            "source",
            "System prompt for follow-up message generation.",
            followup_system_prompt,
            "app.followup.generator._SYSTEM_PROMPT",
        ),
        (
            "job_page_classifier",
            "source",
            "Prompt template for classifying crawled job pages.",
            job_classify_prompt,
            "app.parsers.llm_job_extractor._CLASSIFY_PROMPT",
        ),
        (
            "job_listing_extractor",
            "source",
            "Prompt template for extracting multiple jobs from a listing page.",
            job_extract_listing_prompt,
            "app.parsers.llm_job_extractor._EXTRACT_LISTING_PROMPT",
        ),
        (
            "single_job_extractor",
            "source",
            "Prompt template for extracting one job posting.",
            job_extract_single_prompt,
            "app.parsers.llm_job_extractor._EXTRACT_SINGLE_PROMPT",
        ),
        (
            "careers_hub_extractor",
            "source",
            "Prompt template for extracting metadata from careers hubs.",
            job_extract_hub_prompt,
            "app.parsers.llm_job_extractor._EXTRACT_HUB_PROMPT",
        ),
        (
            "cv_import_system",
            "source",
            "System prompt for structured CV extraction.",
            CV_EXTRACTION_SYSTEM_PROMPT,
            "app.profile.cv_importer.CV_EXTRACTION_SYSTEM_PROMPT",
        ),
        (
            "diploma_extractor",
            "source",
            "Prompt template for extracting diploma information.",
            diploma_extract_prompt,
            "app.profile.diploma_researcher._EXTRACT_PROMPT_TEMPLATE",
        ),
        (
            "skills_question_system",
            "source",
            "System prompt for asking skills clarification questions.",
            skills_question_system_prompt,
            "app.profile.skills_dialogue._QUESTION_SYSTEM_PROMPT",
        ),
        (
            "skills_question",
            "source",
            "Prompt template for building the next skills question.",
            skills_question_prompt,
            "app.profile.skills_dialogue._QUESTION_PROMPT_TEMPLATE",
        ),
        (
            "skills_parse_system",
            "source",
            "System prompt for parsing a skills answer.",
            skills_parse_system_prompt,
            "app.profile.skills_dialogue._PARSE_SYSTEM_PROMPT",
        ),
        (
            "skills_parse",
            "source",
            "Prompt template for parsing skills from an answer.",
            skills_parse_prompt,
            "app.profile.skills_dialogue._SKILLS_PROMPT_TEMPLATE",
        ),
        (
            "source_classifier",
            "source",
            "Prompt template for classifying source relevance.",
            source_classifier_prompt,
            "app.sources.llm_classifier._CLASSIFICATION_PROMPT",
        ),
    ]


def get_builtin_prompt_versions() -> list[dict[str, Any]]:
    """Expose source-controlled prompt templates for admin review."""
    prompts: list[dict[str, Any]] = []
    for name, version, description, prompt_text, source in _builtin_prompt_specs():
        prompts.append(
            {
                "id": None,
                "name": name,
                "version": version,
                "description": description,
                "active": True,
                "metadata": {
                    "source_type": "builtin",
                    "source": source,
                    "prompt_fingerprint": fingerprint_text(prompt_text),
                    "prompt_length": len(prompt_text),
                },
                "prompt_text": prompt_text,
                "editable": False,
                "created_at": None,
                "updated_at": None,
            }
        )
    return prompts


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
    stored = list_prompt_versions(connection)
    for row in stored:
        row.setdefault("metadata", {})
        row["metadata"].setdefault("source_type", "registered")
        row["prompt_text"] = None
        row["editable"] = True
    return [*get_builtin_prompt_versions(), *stored]
