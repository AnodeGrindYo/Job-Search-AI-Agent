"""CV rendering exceptions."""

from __future__ import annotations


class CVRenderingError(RuntimeError):
    """Base exception for controlled CV rendering failures."""


class RenderCVUnavailableError(CVRenderingError):
    """Raised when RenderCV is requested but unavailable."""


class CVLayoutError(CVRenderingError):
    """Raised when a rendered CV fails layout inspection."""


class CVShrinkError(CVRenderingError):
    """Raised when shrink processing cannot produce an acceptable result."""


class CVTemplateError(CVRenderingError):
    """Raised when a requested design profile or template is invalid."""


class LegacyCVGeneratorDisabledError(CVRenderingError):
    """Raised when a deprecated legacy final-render path is invoked."""
