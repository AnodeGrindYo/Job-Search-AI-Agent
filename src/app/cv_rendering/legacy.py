"""Legacy CV final-rendering guardrails."""

from __future__ import annotations

from app.cv_rendering.errors import LegacyCVGeneratorDisabledError


def render_legacy_final_cv(*_args: object, **_kwargs: object) -> None:
    """Block deprecated deterministic final CV rendering."""

    raise LegacyCVGeneratorDisabledError(
        "The legacy deterministic CV generator is disabled as a production final-rendering path. "
        "Convert inputs to StructuredCV and use CVRenderingPipeline.render()."
    )
