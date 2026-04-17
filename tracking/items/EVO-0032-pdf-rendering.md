# EVO-0032 - Professional CV PDF rendering

## Metadata
- Status: IN PROGRESS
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
- [ ] A reusable CV PDF rendering module exists and accepts a persisted `CVDocumentRecord`
- [ ] `GET /api/v1/cv/documents/{id}/pdf` returns `application/pdf` bytes for an existing CV document
- [ ] Missing CV documents return a truthful API error instead of generating fake output
- [ ] The renderer supports `modern`, `classic`, and `minimal` layout choices without breaking FR/EN/ES text
- [ ] Automated `unittest` coverage validates PDF generation and API behavior
- [ ] `.\.venv\Scripts\python.exe dev.py validate` passes on the current repository state
- [ ] Work is committed and pushed before the item is marked `DONE`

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

## Verification notes
- `.\.venv\Scripts\python.exe dev.py validate`: OK on `EVO-0032-A` tracking state
- Commit: `46981ab` (`EVO-0032: start pdf rendering item`)
- GitHub Actions CI run `24583654907`: success on `feature/evo-0032-pdf-rendering`

## Follow-up notes
- `EVO-0032-B` should add renderer code and tests in one bounded backend/API slice
- `EVO-0033` should use the resulting PDF endpoint for UI preview/download
