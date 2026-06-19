"""RenderCV adapter behind the generic renderer interface."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from app.cv_rendering.errors import RenderCVUnavailableError, CVRenderingError
from app.cv_rendering.models import CVDesignProfile, StructuredCV
from app.cv_rendering.renderer import RenderOutput


class RenderCVAdapter:
    """Convert StructuredCV to RenderCV YAML and invoke the local RenderCV CLI."""

    engine_name = "rendercv"

    def is_available(self) -> bool:
        return shutil.which("rendercv") is not None

    def render(
        self,
        structured_cv: StructuredCV,
        design_profile: CVDesignProfile,
        output_dir: Path,
    ) -> RenderOutput:
        if not self.is_available():
            raise RenderCVUnavailableError("RenderCV CLI is not available in the current environment")
        output_dir.mkdir(parents=True, exist_ok=True)
        yaml_path = output_dir / "cv.rendercv.yaml"
        yaml_path.write_text(to_rendercv_yaml(structured_cv, design_profile), encoding="utf-8")
        try:
            completed = subprocess.run(
                ["rendercv", "render", str(yaml_path)],
                cwd=output_dir,
                check=False,
                capture_output=True,
                text=True,
                timeout=120,
            )
        except OSError as exc:
            raise RenderCVUnavailableError(str(exc)) from exc
        except subprocess.TimeoutExpired as exc:
            raise CVRenderingError("RenderCV timed out") from exc
        if completed.returncode != 0:
            message = (completed.stderr or completed.stdout or "RenderCV failed").strip()
            raise CVRenderingError(message)
        pdf_candidates = sorted(output_dir.glob("*.pdf"), key=lambda path: path.stat().st_mtime, reverse=True)
        if not pdf_candidates:
            raise CVRenderingError("RenderCV completed without producing a PDF")
        return RenderOutput(pdf_path=pdf_candidates[0], source_path=yaml_path, engine=self.engine_name)


def to_rendercv_yaml(structured_cv: StructuredCV, design_profile: CVDesignProfile) -> str:
    """Return a conservative RenderCV-like YAML document.

    The unit contract is intentionally plain YAML text so tests do not require
    RenderCV or a YAML dependency. RenderCV execution is covered separately and
    can be skipped when the local CLI is unavailable.
    """

    lines = [
        "cv:",
        f"  name: {_yaml_scalar(structured_cv.name)}",
        f"  location: {_yaml_scalar('')}",
        f"  email: {_yaml_scalar(_first_contact(structured_cv, '@'))}",
        f"  phone: {_yaml_scalar(_first_contact(structured_cv, '+'))}",
        "  sections:",
    ]
    if structured_cv.summary:
        lines.extend(["    profile:", f"      - {_yaml_scalar(structured_cv.summary)}"])
    if structured_cv.skills:
        lines.append("    skills:")
        for group in structured_cv.skills:
            lines.append(f"      - label: {_yaml_scalar(group.label)}")
            lines.append(f"        details: {_yaml_scalar(', '.join(group.skills))}")
    if structured_cv.experiences:
        lines.append("    experience:")
        for exp in structured_cv.experiences:
            lines.append(f"      - company: {_yaml_scalar(exp.company)}")
            lines.append(f"        position: {_yaml_scalar(exp.title)}")
            lines.append(f"        start_date: {_yaml_scalar(exp.period)}")
            lines.append("        highlights:")
            for bullet in exp.bullets:
                lines.append(f"          - {_yaml_scalar(bullet)}")
    lines.extend(
        [
            "design:",
            f"  theme: {_yaml_scalar(design_profile.rendercv_theme)}",
            f"  font_size: {design_profile.font_size}",
            f"  page_margins: {_yaml_scalar(design_profile.margins)}",
        ]
    )
    return "\n".join(lines) + "\n"


def _first_contact(cv: StructuredCV, marker: str) -> str:
    for item in cv.contact:
        if marker in item:
            return item
    return ""


def _yaml_scalar(value: str) -> str:
    escaped = (value or "").replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'
