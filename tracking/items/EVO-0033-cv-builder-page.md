# EVO-0033 - CV Builder UI page

## Metadata
- Status: IN PROGRESS
- Phase: 7
- Branch: feature/evo-0033-cv-builder-page
- Related docs: docs/evolution/03_ui_specification.md, docs/evolution/04_api_layer.md, docs/evolution/05_implementation_roadmap.md, docs/evolution/08_prompt_catalog.md
- Depends on: EVO-0030, EVO-0031, EVO-0032

## Scope
- Add a bounded React CV Builder page reachable from the existing shell navigation
- Show the persisted CV base profile summary from `GET /api/v1/cv/profile`
- Show a generated CV gallery from `GET /api/v1/cv/documents`
- Allow generating a CV from an existing opening through `POST /api/v1/cv/generate`
- Show inline PDF preview and download/open actions using `GET /api/v1/cv/documents/{id}/pdf`
- Derive local UI-only stats from available document data, such as generated count, template/language distribution, and best ATS score

## Scope arbitration
- This item must stay frontend/UI-first and consume the already implemented CV APIs
- This item must not introduce new backend endpoints in the same slice unless tracking is explicitly amended first
- The current backend does not expose `GET /api/v1/cv/documents/{id}`; the UI must use the document payload returned by the list endpoint
- The current backend does not expose `PUT /api/v1/cv/documents/{id}` or regenerate endpoints; manual editing and regeneration controls must be shown as unavailable/future if mentioned
- The current backend does not expose `/cv/templates` or `/cv/stats`; template choices must use the already supported fixed values and stats must be derived locally from listed documents
- The current backend does not provide response-rate attribution per CV template; the UI must not claim real response-rate analytics

## Acceptance criteria
- [ ] A `/cv` navigation entry and lazy route exist in the React shell
- [ ] The CV Builder page loads the CV profile and CV document list through existing API contracts
- [ ] The page can request CV generation for a user-provided existing opening id with template and language selection
- [ ] The generated CV gallery shows opening id, template, language, ATS score, status, timestamps, highlights, and keyword metadata when present
- [ ] Selecting a document displays an inline PDF preview using the existing PDF endpoint and exposes a direct PDF open/download link
- [ ] Empty/error/loading states are truthful and do not invent missing backend capabilities
- [ ] Automated validation covers the route/build path that is feasible for the frontend scope
- [ ] `.\.venv\Scripts\python.exe dev.py validate` passes on the current repository state
- [ ] Work is committed and pushed before the item is marked `DONE`

## Prompt slices
- A: inspect CV/UI/API seams, create dedicated tracking, lock the bounded UI scope, and validate the tracking-only state
- B: implement the CV Builder route, API integration, generation form, gallery, derived stats, and PDF preview using existing endpoints
- C: finish validation, update tracking, commit, push, and confirm CI

## Work log
### Session 2026-04-18 00:39
- Started `EVO-0033-A` on `feature/evo-0033-cv-builder-page`
- Confirmed `EVO-0033` depends on the completed CV profile, CV generation, and PDF rendering chain
- Inspected the React shell, lazy router, shared API client, profile page patterns, CV backend routes, UI spec, API doc, roadmap, and prompt catalog
- Locked the implementation scope to a `/cv` React page backed only by existing endpoints
- Explicitly excluded unimplemented backend contracts: CV detail endpoint, manual CV edit, regeneration, template endpoint, backend CV stats, and response-rate analytics

## Verification notes
- `.\.venv\Scripts\python.exe dev.py validate`: OK on `EVO-0033-A` tracking state, including 1895 tests, UI bundle build, and validation smoke check
- Commit: `704b721` (`EVO-0033: start cv builder item`)

## Follow-up notes
- `EVO-0033-B` should implement the UI route and page without widening backend scope
- If editable CV documents or template response-rate analytics become required, open a separate backend item before claiming those capabilities in UI
