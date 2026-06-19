# INIT-0162 - Structured CV rendering pipeline

- Status: DONE
- Branch: dev
- Scope: Introduce a structured CV rendering pipeline, controlled design profiles, PDF inspection, bounded shrink loop, RenderCV adapter boundary, internal renderer skill documentation, and guardrails against legacy final rendering.

## Verification Notes

- `python -m unittest tests.test_cv_rendering_models tests.test_cv_design_profiles tests.test_cv_rendering_pipeline tests.test_cv_layout_inspector tests.test_cv_shrinker tests.test_cv_rendercv_adapter tests.test_cv_legacy_generator_disabled tests.test_cv_pdf tests.test_server_cv_generation -v`
- Result: `Ran 33 tests` -> `OK`.
- `python dev.py validate`
- Result: tracking and branch governance validation passed, `python dev.py install` OK, `python dev.py bootstrap` OK, full unittest discovery ran `3669 tests` -> `OK (skipped=9)`, frontend production build succeeded, validation smoke check completed.

## Follow-up Notes

- RenderCV is encapsulated behind `RenderCVAdapter`; the current production-compatible local renderer is `LocalPDFCVRenderer` so existing PDF endpoints keep working without requiring a local RenderCV/LaTeX toolchain.
- The legacy public PDF entry point now converts persisted `CVDocumentRecord` payloads into `StructuredCV` before rendering through `CVRenderingPipeline`.
- Full `python dev.py validate` passed on the current repository state.
