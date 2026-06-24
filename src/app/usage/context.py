"""Request-scoped current-user context for usage attribution.

The auth dependency sets the current user id at the start of each request;
the Ollama usage observer reads it (per async task / thread) when a model
call completes, so token usage is attributed to the right account without
threading a user id through every business function.
"""
from __future__ import annotations

from contextvars import ContextVar
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Iterator

_CURRENT_USER_ID: ContextVar[int | None] = ContextVar(
    "fastjobcrawler_usage_user_id", default=None
)
_CURRENT_ATTRIBUTION: ContextVar[LLMUsageAttribution | None] = ContextVar(
    "fastjobcrawler_llm_usage_attribution",
    default=None,
)


@dataclass(frozen=True)
class LLMUsageAttribution:
    workflow_run_id: int | None = None
    workflow_step_id: int | None = None
    workflow_step_name: str | None = None
    feature_name: str | None = None
    operation: str | None = None
    prompt_name: str | None = None
    prompt_version: str | None = None


def set_current_user_id(user_id: int | None) -> None:
    """Attribute subsequent LLM usage in this context to ``user_id``."""
    _CURRENT_USER_ID.set(user_id)


def get_current_user_id() -> int | None:
    """Return the user id LLM usage should be attributed to, if any."""
    return _CURRENT_USER_ID.get()


def reset_current_user_id() -> None:
    _CURRENT_USER_ID.set(None)


def set_current_llm_attribution(attribution: LLMUsageAttribution | None) -> None:
    """Attribute subsequent LLM usage in this context to workflow/business metadata."""
    _CURRENT_ATTRIBUTION.set(attribution)


def get_current_llm_attribution() -> LLMUsageAttribution | None:
    """Return workflow/business metadata for LLM usage attribution, if any."""
    return _CURRENT_ATTRIBUTION.get()


def reset_current_llm_attribution() -> None:
    _CURRENT_ATTRIBUTION.set(None)


@contextmanager
def llm_usage_attribution(
    *,
    workflow_run_id: int | None = None,
    workflow_step_id: int | None = None,
    workflow_step_name: str | None = None,
    feature_name: str | None = None,
    operation: str | None = None,
    prompt_name: str | None = None,
    prompt_version: str | None = None,
) -> Iterator[None]:
    """Temporarily attach business/workflow metadata to LLM usage rows."""
    token = _CURRENT_ATTRIBUTION.set(
        LLMUsageAttribution(
            workflow_run_id=workflow_run_id,
            workflow_step_id=workflow_step_id,
            workflow_step_name=workflow_step_name,
            feature_name=feature_name,
            operation=operation,
            prompt_name=prompt_name,
            prompt_version=prompt_version,
        )
    )
    try:
        yield
    finally:
        _CURRENT_ATTRIBUTION.reset(token)
