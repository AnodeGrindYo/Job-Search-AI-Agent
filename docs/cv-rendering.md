# CV Rendering

FastJobCrawler no longer treats free-form LLM text or the legacy deterministic CV renderer as the final CV production path. Final artifacts must flow through structured data and a rendering pipeline:

`profile / source CV / job / matching -> StructuredCV -> CVRenderingPipeline -> renderer -> PDF inspection -> shrink loop -> final PDF`

## Why Replace The Old Flow

The old deterministic renderer produced compact PDFs but mixed data mapping, layout decisions and final rendering in one path. It was hard to inspect, hard to diversify, and easy to overfit to one profile or template.

LLM-generated free-form CV artifacts are also not acceptable as final output. The model may help with strategy, matching, ATS wording and bullet proposals, but it must not own pagination, design, file format, or the final PDF.

## Components

- `app.cv_rendering.models`: `StructuredCV`, render options, design profiles, layout reports and results.
- `app.cv_rendering.design_profiles`: deterministic, controlled design selection.
- `app.cv_rendering.renderer`: generic renderer interface.
- `app.cv_rendering.rendercv_adapter`: RenderCV YAML conversion and CLI wrapper.
- `app.cv_rendering.professional_pdf_renderer`: current local professional PDF renderer.
- `app.cv_rendering.layout_inspector`: text/page inspection for generated PDFs.
- `app.cv_rendering.shrinker`: bounded one-page compaction.
- `app.cv_rendering.pipeline`: orchestration.

## RenderCV

RenderCV is encapsulated behind `RenderCVAdapter` and `RenderCVRenderer`. Unit tests do not require RenderCV to be installed. If RenderCV is requested and unavailable, the adapter raises `RenderCVUnavailableError`; there is no fallback to the legacy deterministic renderer.

The default production-compatible renderer is currently `ProfessionalPDFCVRenderer`, exposed as engine `fastjobcrawler_cv_renderer`. It is local, textual, ATS-safe, and driven by the same controlled design profiles. It exists so FastJobCrawler can produce polished CVs without silently falling back to the removed legacy renderer or requiring an unvalidated external CLI on every machine.

## zeyadhq/job-application-assistant

`zeyadhq/job-application-assistant` may help with application strategy, matching, ATS wording, resume tailoring and cover letters. It is not the final CV rendering engine. Final CV artifacts must be produced by `fastjobcrawler-cv-renderer` through `CVRenderingPipeline`.

## Candidate Evidence Required In Final CVs

Final CV generation must not render a visually polished but unusable document. The persisted `CVDocumentRecord` content must carry, and the renderer must display:

- candidate contact channels from `user_profile` (`email`, `phone`, address/location, LinkedIn, GitHub, portfolio when space allows);
- GitHub analysis evidence from `github_skills` and `github_repos`, including visible project names, stacks and repository URLs;
- education/program evidence from researched `user_skills` rows and known program mappings when official program sources are available.

The PDF adapter must clean serialized JSON/list values before rendering. Python list representations, internal source labels such as `github_repos`, and model chatter from failed extraction are not candidate-facing CV content.

## Design Profiles

The default profiles are `ats_minimal`, `compact_technical`, `modern_engineering`, `elegant_professional`, and `dense_one_page`. Selection is deterministic from user/job/role context and can be forced for tests or UI. Diversity affects header treatment, accent color, margins, density, section rhythm and spacing while remaining professional and ATS-safe.

## One-Page And Shrink Loop

Targeted CVs default to one page. If inspection reports more than one page, the pipeline switches to a denser design and compacts content in bounded iterations. Two pages require an explicit business rule or option and must be visible in the layout report.

## Deprecated Legacy Deterministic CV Generator

The legacy deterministic final renderer is deprecated because it coupled content, layout and final artifact generation, produced uneven pagination, and could silently become a fallback. Production routes must not call it as a final rendering path.

Current compatibility rule: old `CVDocumentRecord` payloads are converted into `StructuredCV`, then rendered by `CVRenderingPipeline`. The guard `app.cv_rendering.legacy.render_legacy_final_cv` raises `LegacyCVGeneratorDisabledError`. The previous private PDF rendering copy was removed from `src/app/cv_pdf.py`; that module now only adapts persisted records into `StructuredCV` and calls the pipeline.

## Verification

Run targeted tests:

```powershell
python -m unittest tests.test_cv_rendering_models tests.test_cv_design_profiles tests.test_cv_rendering_pipeline tests.test_cv_layout_inspector tests.test_cv_shrinker tests.test_cv_rendercv_adapter tests.test_cv_legacy_generator_disabled tests.test_cv_professional_pdf_renderer tests.test_cv_pdf tests.test_cv_documents tests.test_diploma_researcher
```

Run repository validation before claiming readiness:

```powershell
python dev.py validate
```
