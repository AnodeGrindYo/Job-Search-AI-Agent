# INIT-0116 - Demo artifact factory UX for real CVs, letters, applications and PDFs

## Metadata

- Status: PLANNED
- Phase: support / demo HTML UX and API parity backlog
- Branch: dev
- Depends on: INIT-0114, INIT-0115, EVO-0031, EVO-0032, INIT-0099
- Commits: pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `demo/index.html`
  - `src/app/server/routes/`
  - `docs/evolution/20_demo_html_api_gap_backlog.md`
  - `docs/evolution/21_demo_uiux_operational_backlog.md`

## Context

The demo currently builds CV and letter previews in frontend helper functions. That creates impressive-looking content that is not necessarily persisted, not linked to an application, not backed by `/cv/generate`, and not downloadable via the real PDF endpoint. This is the largest credibility gap between the visible demo and the backend.

From a UI/UX perspective, generated artifacts must have lifecycle states: requested, generating, generated, persisted, attached, downloadable, failed. The interface should support batch generation while allowing inspection of individual outputs.

## API surfaces to wire

- `POST /cv/generate`
- `GET /cv/documents`
- `GET /cv/documents/{cv_document_id}/pdf`
- `POST /applications`
- `GET /applications/{application_id}`
- `GET /applications/{application_id}/letter`
- `PUT /applications/{application_id}/letter`
- `POST /workflow/artifacts/generate-letters`
- `POST /workflow/artifacts/convert-letters-pdf`

## UX intent

Replace frontend-only content with a backend-backed artifact factory. The operator should see which opening produced which application, which CV and letter exist, and which files are downloadable.

## Screen model

- Artifact queue: opening, company, score, application id, CV state, letter state, PDF state, last action.
- Batch action bar: generate missing CVs, generate missing letters, convert PDFs, refresh.
- Detail drawer: selected opening/application, generated letter, CV metadata, PDF link, errors.
- State labels: `not started`, `queued`, `generating`, `persisted`, `attached`, `downloadable`, `failed`, `missing backend artifact`, `generation required`.
- Debug mode shows backend IDs and timestamps.

## Scope

- Replace frontend-only CV/letter generation with backend artifact generation.
- Create or reuse a real application record before presenting a generated letter as application output.
- Connect generated CV documents to the selected opening/application.
- Add real PDF download links from backend document routes.
- Use artifact generation endpoints for batch letters/PDF conversion where available.
- Show persistence IDs and timestamps in debug mode.

## Out of scope

- No application row creation just for display; every row must correspond to backend state.
- No browser-only generated letter treated as persisted.
- No browser-side PDF substitute that masks backend PDF errors.
- No one-application-at-a-time mandatory review loop for routine campaign flow.

## Acceptance criteria

- [ ] Selecting an offer can create or attach to a real application.
- [ ] CV generation calls `POST /cv/generate`.
- [ ] Generated documents are read back via `GET /cv/documents`.
- [ ] PDF download uses `GET /cv/documents/{id}/pdf`.
- [ ] Application letter view uses backend application letter storage.
- [ ] Batch artifact buttons can call letter generation and PDF conversion endpoints.
- [ ] UI labels distinguish draft, queued, generated, persisted, attached, downloadable, failed, missing-backend-artifact and generation-required states.
- [ ] The interface supports batch artifact generation without forcing manual review of every application.

## Verification notes

- UI/UX refinement pass created from the static `demo/index.html` versus API route audit.
- No product code modified in this tracking patch.
- This item must be implemented incrementally, behind the existing demo surface, without changing the active execution authority in `EVO-MASTER.md`.
- After applying this patch, run `python scripts/validate_tracking_governance.py`.
- When implementation starts, run targeted tests plus `python dev.py validate` before claiming ready.


## Prompt executable

```markdown
ITEM: INIT-0116-A - replace demo frontend-only CV and letter previews with a backend-backed artifact factory
BRANCH: dev
Update `demo/index.html` so the offers/documents section creates or reuses application records, calls `/cv/generate`, reads `/cv/documents`, opens `/cv/documents/{id}/pdf`, and uses `/applications/{id}/letter` rather than frontend-only generated text. Present artifacts as a batch-oriented factory with explicit lifecycle states. Remove browser-generated substitute previews: when a backend artifact does not exist, show `missing backend artifact` or `generation required`, then offer the real backend action.
```
