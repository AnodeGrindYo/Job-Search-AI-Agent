"""Structured CV rendering pipeline."""

from __future__ import annotations

from pathlib import Path

from app.cv_rendering.design_profiles import select_design_profile
from app.cv_rendering.errors import CVLayoutError, CVRenderingError
from app.cv_rendering.layout_inspector import inspect_pdf_layout
from app.cv_rendering.models import CVLayoutReport, CVRenderOptions, CVRenderRequest, RenderedCVResult
from app.cv_rendering.professional_pdf_renderer import ProfessionalPDFCVRenderer
from app.cv_rendering.renderer import BaseCVRenderer
from app.cv_rendering.shrinker import shrink_structured_cv


class CVRenderingPipeline:
    def __init__(self, renderer: BaseCVRenderer | None = None) -> None:
        self._renderer = renderer or ProfessionalPDFCVRenderer()

    def render(self, request: CVRenderRequest) -> RenderedCVResult:
        options = request.options or CVRenderOptions(output_dir=Path(".tmp/cv-rendering"))
        design = select_design_profile(
            request.user_id,
            request.job_id,
            request.seniority,
            request.target_role,
            request.locale,
            options.ats_strictness,
            force_design_profile=options.force_design_profile,
        )
        current_cv = request.structured_cv
        output_dir = options.output_dir
        shrink_report: list[str] = []
        warnings: list[str] = []

        last_pdf = None
        last_source = None
        last_layout = CVLayoutReport(0, False, 0, False, False, ("not rendered",))
        for iteration in range(0, max(1, options.max_shrink_iterations + 1)):
            render_output = self._renderer.render(current_cv, design, output_dir)
            last_pdf = render_output.pdf_path
            last_source = render_output.source_path
            last_layout = inspect_pdf_layout(render_output.pdf_path, current_cv)
            warnings.extend(last_layout.warnings)
            if last_layout.page_count <= options.target_pages:
                status = "success_with_warnings" if warnings else "success"
                return RenderedCVResult(
                    status=status,
                    pdf_path=last_pdf,
                    source_path=last_source,
                    design_profile=design,
                    engine=render_output.engine,
                    layout_report=last_layout,
                    shrink_report=tuple(shrink_report),
                    warnings=tuple(dict.fromkeys(warnings)),
                )
            if options.allow_two_pages and last_layout.page_count <= 2:
                warnings.append("two-page CV accepted by explicit rendering option")
                return RenderedCVResult(
                    status="success_with_warnings",
                    pdf_path=last_pdf,
                    source_path=last_source,
                    design_profile=design,
                    engine=render_output.engine,
                    layout_report=last_layout,
                    shrink_report=tuple(shrink_report),
                    warnings=tuple(dict.fromkeys(warnings)),
                )
            if iteration >= options.max_shrink_iterations:
                break
            outcome = shrink_structured_cv(current_cv, design, iteration=iteration + 1)
            current_cv = outcome.structured_cv
            design = outcome.design_profile
            shrink_report.extend(outcome.report)

        if last_pdf is None:
            raise CVRenderingError("CV rendering did not produce an artifact")
        raise CVLayoutError(
            f"CV still exceeds the page target after shrink loop: {last_layout.page_count} pages"
        )
