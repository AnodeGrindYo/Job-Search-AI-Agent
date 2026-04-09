# EVO-0011 - API Sources + Candidates (mutations)

## Metadata
- Status: DONE
- Phase: 2
- Branch: feature/evo-0011-api-sources-candidates-mutations
- Related docs: docs/evolution/04_api_layer.md
- Depends on: EVO-0006

## Scope
- `POST /api/v1/sources` - create a registered source
- `PUT /api/v1/sources/{source_id}` - partial source update by id
- `PATCH /api/v1/sources/{source_id}/status` - bounded status update
- `POST /api/v1/sources/{source_id}/crawl` - targeted source crawl
- `PUT /api/v1/sources/{source_id}/planning` - upsert crawl-planning override
- `DELETE /api/v1/sources/{source_id}/planning` - clear crawl-planning override
- `POST /api/v1/candidates/{candidate_id}/promote` - promote one candidate
- `POST /api/v1/candidates/bulk-promote` - bulk promotion with bounded filters
- Route file: `src/app/server/routes/sources.py`
- Tests: `tests/test_server_sources_candidates.py`

## Acceptance criteria
- [x] Source creation validates required fields and returns a stable JSON response
- [x] Source update preserves untouched fields and returns stable API errors
- [x] Source status patch updates only `status`
- [x] Targeted crawl reuses the existing crawl core and returns a structured summary
- [x] Planning override upsert and delete reuse the existing source registry logic
- [x] Candidate promotion endpoints reuse the existing promotion core
- [x] `tests.test_server_sources_candidates` passes
- [x] `python dev.py validate` passes on the current repository state
- [x] Work committed and pushed before status changes to `DONE`
- [x] GitHub Actions CI green for the implementation commit before status changes to `DONE`

## Prompt slices
- A: inspect current source/candidate persistence and lock the bounded API contract
- B: implement source/candidate mutations with tests
- C: rerun validation, update tracking, commit, push, and confirm GitHub Actions for the final HEAD

## Work log
- Started `EVO-0011` on dedicated feature branch
- Confirmed promotion logic already exists in `app.sources.discovery`
- Confirmed planning override validation already exists in `app.sources.registry` and `app.sources.planning`
- Added `update_source_partial()` to persistence for safe by-id source mutations
- Implemented source mutation endpoints for create, partial update, status patch, targeted crawl, and planning override management
- Implemented candidate mutation endpoints for single promotion and bounded bulk promotion
- Extended `tests.test_server_sources_candidates` to cover the new mutation surface end to end

## Verification notes
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_sources_candidates -v` -> OK
- `.\.venv\Scripts\python.exe dev.py validate` -> OK
- Implementation commit `0a2c798` pushed on `feature/evo-0011-api-sources-candidates-mutations`
- GitHub Actions CI run `24148975870` -> success
- Final tracking-close validation and final HEAD GitHub Actions confirmation pending

## Follow-up notes
- Workflow start/stop/step remains out of scope for this item and stays in `EVO-0012`
- Bulk promotion still does not honor `domain` and `promoted` as backend filters; the durable contract gap is tracked in `tracking/items/INIT-0068-candidate-bulk-promote-filter-gap.md`
