# EVO-0032 - Professional CV PDF rendering

## Metadata
- Status: DONE
- Phase: 7
- Branch: feature/evo-0032-pdf-rendering
- Related docs: docs/evolution/00_vision.md, docs/evolution/02_target_architecture.md, docs/evolution/04_api_layer.md, docs/evolution/05_implementation_roadmap.md, docs/evolution/08_prompt_catalog.md
- Depends on: EVO-0030, EVO-0031

## Scope
- Render persisted `cv_documents` records into professional PDF files without regenerating CV content
- Add a bounded CV PDF renderer that consumes the structured `content`, `profile_snapshot`, `opening_snapshot`, template, language, and ATS metadata already persisted by `EVO-0031`
- Expose `GET /api/v1/cv/documents/{id}/pdf` as a download/inline PDF response
- Support the existing CV templates (`modern`, `classic`, `minimal`) and languages (`fr`, `en`, `es`) at rendering level
- Add automated `unittest` coverage for PDF bytes, missing-document behavior, template/language rendering, and API response headers

## Scope arbitration
- This item must consume stored `cv_documents`; it must not call the CV generator or mutate CV content during PDF rendering
- This item must not implement the CV Builder UI preview/gallery; that remains `EVO-0033`
- This item must not add a new LLM dependency, browser dependency, or external parser service
- The existing `fpdf2` dependency is preferred because it is already present and used by the current letter PDF path
- Parser/ATS validation must be represented by deterministic local checks in this item; do not claim certification against external commercial ATS parsers unless such checks are actually added and run

## Acceptance criteria
- [x] A reusable CV PDF rendering module exists and accepts a persisted `CVDocumentRecord`
- [x] `GET /api/v1/cv/documents/{id}/pdf` returns `application/pdf` bytes for an existing CV document
- [x] Missing CV documents return a truthful API error instead of generating fake output
- [x] The renderer supports `modern`, `classic`, and `minimal` layout choices without breaking FR/EN/ES text
- [x] Automated `unittest` coverage validates PDF generation and API behavior
- [x] `.\.venv\Scripts\python.exe dev.py validate` passes on the current repository state
- [x] Work is committed and pushed before the item is marked `DONE`

## Prompt slices
- A: inspect PDF/CV/API seams, create dedicated tracking, lock the bounded renderer/API scope, and validate the tracking-only state
- B: implement the bounded PDF renderer and `GET /api/v1/cv/documents/{id}/pdf` endpoint with targeted tests
- C: finish validation, update tracking, commit, push, and confirm CI

## Work log
### Session 2026-04-17 21:34
- Started `EVO-0032-A` on `feature/evo-0032-pdf-rendering`
- Confirmed `EVO-0032` depends on `EVO-0031` and must consume persisted `cv_documents`
- Inspected the existing `fpdf2` letter PDF path, CV generation service, CV document persistence, CV API routes, and target API docs
- Locked the scope to backend PDF rendering and `GET /api/v1/cv/documents/{id}/pdf`
- Explicitly excluded CV Builder UI preview/gallery, CV regeneration, and unverified external ATS/parser certification from this item

### Session 2026-04-17 23:22
- Implemented `app.cv_pdf` as a bounded renderer that consumes persisted `CVDocumentRecord` data only
- Added `GET /api/v1/cv/documents/{id}/pdf` with `application/pdf` bytes and a stable inline filename
- Preserved missing-document behavior as a truthful `CV_DOCUMENT_NOT_FOUND` API error
- Covered PDF bytes, header-safe filenames, FR/EN/ES language rendering, all three templates, core-font fallback, and API response headers with `unittest`
- Kept PDF runtime imports lazy so non-PDF CLI paths do not require importing `fpdf` at module import time

## Verification notes
- `.\.venv\Scripts\python.exe dev.py validate`: OK on `EVO-0032-A` tracking state
- Commit: `46981ab` (`EVO-0032: start pdf rendering item`)
- GitHub Actions CI run `24583654907`: success on `feature/evo-0032-pdf-rendering`
- `.\.venv\Scripts\python.exe -m unittest tests.test_cv_pdf tests.test_server_cv_generation tests.test_openings_list.OpeningsListCLITests.test_list_all_openings -v`: OK
- `.\.venv\Scripts\python.exe dev.py validate`: OK on `EVO-0032-B/C` final local state, including 1895 tests, UI bundle build, and validation smoke check
- Implementation commit: `82a3657` (`EVO-0032: add cv pdf rendering backend`)

## Follow-up notes
- `EVO-0033` should use the resulting PDF endpoint for UI preview/download
