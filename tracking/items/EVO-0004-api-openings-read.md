# EVO-0004 - API Openings (read)

## Metadata
- Status: DONE
- Phase: 1
- Branch: feature/evo-0004-api-openings-read
- Related docs: docs/evolution/04_api_layer.md
- Depends on: EVO-0001

## Scope
- `GET /api/v1/openings` - liste paginee (`company_id`, `remote_type`, `contract_type`, `min_relevance`, `status`, `search`, `sort`, `order`)
- `GET /api/v1/openings/:id` - detail offre
- Route file: `src/app/server/routes/openings.py`
- Tests: `tests/test_server_openings.py`

## Acceptance criteria
- [x] 2 endpoints fonctionnels
- [x] Filtres `company_id` et `remote_type` fonctionnels
- [x] Tests passent
- [x] `python dev.py validate` vert
- [x] Committe et pousse

## Work log
- 2026-04-08: Started branch `feature/evo-0004-api-openings-read`.
- 2026-04-08: Added `GET /api/v1/openings` with pagination, read-only filters, search, and sort/order validation.
- 2026-04-08: Added `GET /api/v1/openings/:id` with company/source metadata and `applications_count`.
- 2026-04-08: Added integration tests in `tests/test_server_openings.py`.

## Verification notes
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_openings -v`: OK
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_companies -v`: OK
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_health -v`: OK
- `.\.venv\Scripts\python.exe dev.py validate`: OK
- Commit implementation: `40738e3` (`EVO-0004: add read-only openings API`)
- GitHub Actions CI run `24111056948`: OK
