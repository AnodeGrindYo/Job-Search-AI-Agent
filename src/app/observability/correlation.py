"""Correlation ID propagation for FastJobCrawler (INIT-0135).

A correlation ID is a short random token that links a single logical
operation across API request → workflow action → WebSocket event → log line.

Usage::

    from app.observability.correlation import new_correlation_id, get_correlation_id, set_correlation_id

    # In FastAPI middleware or route:
    cid = new_correlation_id()
    set_correlation_id(cid)

    # Anywhere in the call stack:
    cid = get_correlation_id()   # same value for this request context
"""

from __future__ import annotations

import secrets
import string
from contextvars import ContextVar

_CORRELATION_ID_VAR: ContextVar[str | None] = ContextVar(
    "fastjobcrawler_correlation_id", default=None
)

_ALPHABET = string.ascii_lowercase + string.digits
_CID_LENGTH = 12


def new_correlation_id() -> str:
    """Generate a new short alphanumeric correlation ID."""
    return "".join(secrets.choice(_ALPHABET) for _ in range(_CID_LENGTH))


def set_correlation_id(cid: str) -> None:
    """Set the correlation ID for the current async context."""
    _CORRELATION_ID_VAR.set(cid)


def get_correlation_id() -> str:
    """Return the current correlation ID, or a new one if none is set."""
    cid = _CORRELATION_ID_VAR.get()
    if not cid:
        cid = new_correlation_id()
        _CORRELATION_ID_VAR.set(cid)
    return cid


def correlation_context(cid: str | None = None):
    """Context manager / decorator that scopes a correlation ID.

    Usage::
        with correlation_context("abc123"):
            ...  # get_correlation_id() returns "abc123" here
    """
    import contextlib

    @contextlib.contextmanager
    def _ctx():
        token = _CORRELATION_ID_VAR.set(cid or new_correlation_id())
        try:
            yield get_correlation_id()
        finally:
            _CORRELATION_ID_VAR.reset(token)

    return _ctx()
