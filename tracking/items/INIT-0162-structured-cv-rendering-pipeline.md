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

## Corrective Follow-up: Professional Final Renderer

- Status: DONE in current corrective patch.
- Scope: remove the remaining `LocalPDFCVRenderer`/`fastjob_pdf` final-rendering path, delete the private legacy PDF rendering copy from `src/app/cv_pdf.py`, and make `CVRenderingPipeline` default to `ProfessionalPDFCVRenderer` with engine `fastjobcrawler_cv_renderer`.
- Verification notes:
  - `python -m unittest tests.test_cv_rendering_models tests.test_cv_design_profiles tests.test_cv_rendering_pipeline tests.test_cv_layout_inspector tests.test_cv_shrinker tests.test_cv_rendercv_adapter tests.test_cv_legacy_generator_disabled tests.test_cv_professional_pdf_renderer tests.test_cv_pdf -v`
  - Result: `Ran 25 tests` -> `OK`.
  - `rg -n "local_pdf_renderer|LocalPDFCVRenderer|fastjob_pdf|_render_cv_pdf_bytes_legacy_disabled|_create_pdf" src tests docs .claude -S` now finds only the anti-regression assertions in `tests/test_cv_legacy_generator_disabled.py`.
- Artifact verification:
  - Regenerated the France Travail RDV session CVs into `.tmp/france_travail_rdv_20260618_210908/cv_beaux_professional_20260619`.
  - Report: `.tmp/france_travail_rdv_20260618_210908/api/20_cv_beaux_professional_regeneration.json`.
  - Result: 500 source records, 502 PDF files including the two historical duplicate filenames, all 1 page, 0 errors.

## Corrective Follow-up: Enriched Candidate Evidence

- Status: DONE in current corrective patch.
- Scope: carry candidate contact details, GitHub skills/repositories and education program evidence into generated `CVDocumentRecord` content, clean serialized project data before PDF rendering, reject noisy diploma extraction lines, and keep final CVs one-page through `CVRenderingPipeline`.
- Verification notes:
  - `python -m unittest tests.test_cv_documents tests.test_cv_pdf tests.test_cv_rendering_pipeline tests.test_cv_professional_pdf_renderer tests.test_diploma_researcher -v`
  - Result: `Ran 49 tests` -> `OK`.
  - `python -m unittest tests.test_cv_pdf tests.test_cv_documents tests.test_diploma_researcher -v`
  - Result: `Ran 45 tests` -> `OK`.
  - `python -m unittest tests.test_cv_rendering_models tests.test_cv_design_profiles tests.test_cv_rendering_pipeline tests.test_cv_layout_inspector tests.test_cv_shrinker tests.test_cv_rendercv_adapter tests.test_cv_legacy_generator_disabled tests.test_cv_professional_pdf_renderer tests.test_cv_pdf tests.test_cv_documents tests.test_diploma_researcher -v`
  - Result: `Ran 63 tests` -> `OK`.
  - `python dev.py validate`
  - Result: timed out after 15 minutes on the current repository state; no green full-validation claim is made for this corrective patch.
  - `python -c "import dev; raise SystemExit(dev.run_ui_build())"`
  - Result: UI production build succeeded.
  - `.\.venv\Scripts\python.exe scripts\validate_tracking_governance.py`
  - Result: tracking and branch governance validation passed.
- Artifact verification:
  - Regenerated the France Travail RDV session CVs into `.tmp/france_travail_rdv_20260618_210908/cv_beaux_enrichis_contact_github_formations_20260619`.
  - Report: `.tmp/france_travail_rdv_20260618_210908/api/21_cv_enriched_contact_github_education_regeneration.json`.
  - Result: 500 source records, 500 new `cv_documents`, 502 PDF files including the two historical duplicate filenames, all 1 page, 0 errors.
  - PDF text checks: 502/502 with email+phone, 502/502 with GitHub contact, 502/502 with project evidence, 502/502 with training evidence, 502/502 without Python list representations.

## Corrective Follow-up: Full GitHub Portfolio Extraction

- Status: DONE in current corrective patch.
- Scope: remove the hidden 50-repository extraction default, use a shared 200-repository default with a 500 hard limit, list GitHub repos/skills with the same default page size, and deduplicate persisted repositories by GitHub `full_name` instead of short `repo_name`.
- Root cause: the extractor, CLI and API defaulted to `max_repos=50`; after filtering this left only 49 persisted repositories for a GitHub account showing 125 repositories. A second persistence issue could also overwrite repositories that shared the same short name across different owners.
- Verification notes:
  - `python -m unittest tests.test_cli_github_skills tests.test_server_github_skills -v`
  - Result: `Ran 25 tests` -> `OK`.
  - `python dev.py bootstrap`
  - Result: local database migrated to unique index `idx_github_repos_user_full_name`.
- Artifact verification:
  - Re-ran real GitHub extraction for user 3 with `max_repos=200`.
  - Result: 138 repositories persisted and 77 GitHub skills persisted.
  - Regenerated the France Travail RDV session CVs into `.tmp/france_travail_rdv_20260618_210908/cv_beaux_enrichis_github_complet_20260619`.
  - Report: `.tmp/france_travail_rdv_20260618_210908/api/22_cv_enriched_full_github_regeneration.json`.
  - Result: 500 source records, 500 new `cv_documents`, 502 PDF files including the two historical duplicate filenames, all 1 page, 0 errors.
  - PDF text checks: 502/502 with email+phone, 502/502 with GitHub contact, 502/502 with project evidence, 502/502 with training evidence, 502/502 without Python list representations.
