# EVO-0005 - API Applications (read)

## Metadata
- Status: DONE
- Phase: 1
- Branch: feature/evo-0005-api-applications-read
- Related docs: docs/evolution/04_api_layer.md
- Depends on: EVO-0001

## Scope
- `GET /api/v1/applications` - liste avec filtres (`status`, `company_id`, `opening_id`, `sort`, `order`)
- `GET /api/v1/applications/:id` - detail candidature
- Route file: `src/app/server/routes/applications.py`
- Tests: `tests/test_server_applications.py`

## Acceptance criteria
- [x] 2 endpoints fonctionnels
- [x] Filtre par `status` fonctionnel
- [x] Tests passent
- [x] `python dev.py validate` vert
- [x] Committe et pousse

## Work log
- 2026-04-08: Started branch `feature/evo-0005-api-applications-read`.
- 2026-04-08: Added `GET /api/v1/applications` with pagination, read-only filters, and sort/order validation.
- 2026-04-08: Added `GET /api/v1/applications/:id` with company and opening metadata.
- 2026-04-08: Added integration tests in `tests/test_server_applications.py`.

## Verification notes
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_applications -v`: OK
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_openings -v`: OK
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_companies -v`: OK
- `.\.venv\Scripts\python.exe dev.py validate`: OK
- Commit implementation: `db80068` (`EVO-0005: add read-only applications API`)
- GitHub Actions CI run `24117000930`: OK
