# EVO-0006 - API Sources + Candidates (read)

## Meta
- ID: EVO-0006
- Phase: 1
- Status: DONE
- Branch: feature/evo-0006-api-sources-candidates-read
- Prompt source: `docs/evolution/08_prompt_catalog.md`

## Scope
- Add read-only API routes for `sources` and `candidates`
- Keep the API layer thin over the existing SQLite persistence layer
- Add bounded integration tests with `unittest`

## Endpoints
- `GET /api/v1/sources`
- `GET /api/v1/sources/{source_id}`
- `GET /api/v1/candidates`
- `GET /api/v1/candidates/{candidate_id}`

## Acceptance criteria
- `sources` list supports bounded filtering, sorting, and pagination
- `sources/{id}` returns stable JSON detail with planning override data when present
- `candidates` list supports bounded filtering, sorting, and pagination
- `candidates/{id}` returns stable JSON detail including promoted-source metadata
- API errors use stable JSON error codes for not found and invalid sort/order
- Integration tests cover happy paths and bounded error cases
- `python dev.py validate` passes on the current repository state
- Work is committed and pushed before status changes to `DONE`
- GitHub Actions CI is green for the final branch HEAD before status changes to `DONE`

## Implementation notes
- Added `src/app/server/routes/sources.py`
- Registered `sources_router` and `candidates_router` in the FastAPI route assembly
- Reused existing persistence tables and helper functions instead of adding a new service layer
- Added `tests/test_server_sources_candidates.py`

## Verification notes
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_sources_candidates -v` -> OK
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_applications -v` -> OK
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_openings -v` -> OK
- `.\.venv\Scripts\python.exe dev.py validate` -> OK
- `.\.venv\Scripts\python.exe dev.py validate` rerun after tracking update -> OK
- `gh run watch 24119064783 --interval 15` -> OK

## Delivery
- Implementation commit: `c89d952`
- GitHub Actions CI run: `24119064783`
- Final status: DONE

## Follow-up
- Next item after completion: `EVO-0007-A`
