"""Request-scoped current-user context for usage attribution.

The auth dependency sets the current user id at the start of each request;
the Ollama usage observer reads it (per async task / thread) when a model
call completes, so token usage is attributed to the right account without
threading a user id through every business function.
"""
from __future__ import annotations

from contextvars import ContextVar

_CURRENT_USER_ID: ContextVar[int | None] = ContextVar(
    "fastjobcrawler_usage_user_id", default=None
)


def set_current_user_id(user_id: int | None) -> None:
    """Attribute subsequent LLM usage in this context to ``user_id``."""
    _CURRENT_USER_ID.set(user_id)


def get_current_user_id() -> int | None:
    """Return the user id LLM usage should be attributed to, if any."""
    return _CURRENT_USER_ID.get()


def reset_current_user_id() -> None:
    _CURRENT_USER_ID.set(None)
