"""Renderer interfaces and local PDF renderer."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path

from app.cv_rendering.models import CVDesignProfile, StructuredCV


@dataclass(frozen=True, slots=True)
class RenderOutput:
    pdf_path: Path
    source_path: Path | None
    engine: str


class BaseCVRenderer(ABC):
    engine_name = "base"

    @abstractmethod
    def render(
        self,
        structured_cv: StructuredCV,
        design_profile: CVDesignProfile,
        output_dir: Path,
    ) -> RenderOutput:
        """Render a structured CV."""


class RenderCVRenderer(BaseCVRenderer):
    engine_name = "rendercv"

    def render(
        self,
        structured_cv: StructuredCV,
        design_profile: CVDesignProfile,
        output_dir: Path,
    ) -> RenderOutput:
        from app.cv_rendering.rendercv_adapter import RenderCVAdapter

        return RenderCVAdapter().render(structured_cv, design_profile, output_dir)
