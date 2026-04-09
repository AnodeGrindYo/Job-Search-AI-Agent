# EVO-0010 - API Applications (mutations)

## Metadata
- Status: DONE
- Phase: 2
- Branch: feature/evo-0010-api-applications-mutations
- Related docs: docs/evolution/04_api_layer.md
- Depends on: EVO-0005

## Scope
- `POST /api/v1/applications` - create a bounded application record
- `PATCH /api/v1/applications/{application_id}` - partial update of status/notes/channel/date
- `PUT /api/v1/applications/{application_id}/letter` - update persisted letter metadata
- Route file: `src/app/server/routes/applications.py`
- Persistence reuse first: `create_application()`, `update_application()`, `update_application_partial()`
- Tests: `tests/test_server_applications.py`

## Acceptance criteria
- [ ] `POST /applications` accepts exactly one of `opening_id` or `company_id`
- [ ] `POST /applications` validates status and referenced company/opening ids
- [ ] `POST /applications` is idempotent on the current opening/company lookup rules
- [ ] `PATCH /applications/{id}` updates only provided mutable fields
- [ ] `PATCH /applications/{id}` returns stable API errors for empty payload, invalid payload, and missing application
- [ ] `PUT /applications/{id}/letter` updates the persisted letter metadata actually supported by the schema
- [ ] The API does not pretend to store full letter bodies when the schema only stores `message_version`
- [ ] `tests.test_server_applications` passes
- [ ] `python dev.py validate` passes on the current repository state
- [ ] Work committed and pushed before status changes to `DONE`
- [ ] GitHub Actions CI green for the final branch HEAD before status changes to `DONE`

## Prompt slices
- A: inspect current application persistence and lock the bounded API contract against the real schema
- B: implement the three mutation endpoints with stable error shapes and tests
- C: rerun validation, update tracking, commit, push, and confirm GitHub Actions for the final HEAD

## Work log
- Started `EVO-0010` on dedicated feature branch
- Confirmed the current schema stores letter metadata through `message_version`, not full cover-letter text
- Added `POST /api/v1/applications` with bounded create + idempotent upsert semantics
- Added `PATCH /api/v1/applications/{application_id}` with partial update semantics for status/date/channel/notes
- Added `PUT /api/v1/applications/{application_id}/letter` as explicit `message_version` metadata editing
- Extended `tests/test_server_applications.py` to cover create, patch, letter update, and error cases

## Verification notes
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_applications -v` -> OK
- `.\.venv\Scripts\python.exe dev.py validate` -> OK
- GitHub Actions CI run `24145635636` -> `success`

## Follow-up notes
- If later product scope needs editable full letter content, that will require explicit schema evolution instead of overloading this API silently
- This gap is tracked durably in `INIT-0067`

## Delivery
- Implementation commit: `e7319ac` (`EVO-0010: add applications mutation API`)
- GitHub Actions CI: run `24145635636` -> `success`
